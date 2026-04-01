"""Execucao real dos robos cadastrados no manifesto."""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Dict, Iterator, List, Optional

from .logger import get_logger

if TYPE_CHECKING:
    from .progress_store import ProgressStore

logger = get_logger()

PREVIEW_LIMIT = 800
HEARTBEAT_INTERVAL_SECONDS = 10
STALE_EVENT_SECONDS = 30


def _utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def _truncate_preview(value: str, limit: int = PREVIEW_LIMIT) -> str:
    if not value:
        return ""
    value = value.strip()
    if len(value) <= limit:
        return value
    return value[:limit] + "...(truncated)"


def _format_elapsed_hms(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _now_hms() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _extract_stage_and_message(text: str) -> tuple[Optional[str], str]:
    clean = (text or "").strip()
    if not clean:
        return None, ""
    match = re.match(r"^\[([^\]]+)\]\s*(.*)$", clean)
    if not match:
        return None, clean
    return match.group(1).strip().lower(), match.group(2).strip()


class _ExecutionHeartbeat:
    """Heartbeat para evitar sensacao de travamento durante execucao de robo."""

    def __init__(
        self,
        robot_id: str,
        progress_store: Optional["ProgressStore"] = None,
        interval_seconds: int = HEARTBEAT_INTERVAL_SECONDS,
    ):
        self.robot_id = robot_id
        self.progress_store = progress_store
        self.interval_seconds = max(3, int(interval_seconds))
        self.started_at = time.perf_counter()
        self.last_event_at = self.started_at
        self.last_stage = "inicio"
        self.last_message = "iniciando"
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name=f"hb-{self.robot_id}")
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.5)
            self._thread = None

    def note_event(self, stage: Optional[str] = None, message: str = "") -> None:
        with self._lock:
            self.last_event_at = time.perf_counter()
            if stage:
                self.last_stage = stage
            if message:
                self.last_message = message

    def note_log_line(self, line: str) -> None:
        stage, msg = _extract_stage_and_message(line)
        self.note_event(stage=stage, message=msg or line)

    def snapshot(self) -> tuple[str, str]:
        with self._lock:
            return self.last_stage, self.last_message

    def _poll_progress_stage(self) -> None:
        if self.progress_store is None:
            return
        try:
            progress = self.progress_store.get_progress()
            robot_data = progress.get("robots", {}).get(self.robot_id, {})
            phase = str(robot_data.get("phase") or "").strip()
            message = str(robot_data.get("message") or "").strip()
            if phase or message:
                self.note_event(stage=phase or None, message=message)
        except Exception:
            pass

    def _loop(self) -> None:
        while not self._stop_event.wait(timeout=self.interval_seconds):
            self._poll_progress_stage()
            now = time.perf_counter()
            elapsed = _format_elapsed_hms(now - self.started_at)
            stage, _ = self.snapshot()
            idle_for = int(now - self.last_event_at)
            if idle_for >= STALE_EVENT_SECONDS:
                tail = f"sem novos eventos nos ultimos {idle_for}s"
            else:
                tail = "ainda em execucao..."
            logger.info(
                "[%s] [RUNNING] %s | %s | etapa=%s | %s",
                _now_hms(),
                self.robot_id,
                elapsed,
                stage or "running",
                tail,
            )


def _normalize_subprocess_output(value: object) -> str:
    """Garante string valida para previews de stdout/stderr."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def _build_result_base(robot: Dict) -> Dict:
    return {
        "robot_id": robot["id"],
        "name": robot["name"],
        "execution_mode": robot["execution_mode"],
        "success": False,
        "duration_seconds": 0.0,
        "started_at": "",
        "finished_at": "",
        "error": None,
        "return_code": None,
        "stdout_preview": "",
        "stderr_preview": "",
        "last_stage": "",
        "last_message": "",
    }


def _get_robot_env_overrides(robot: Dict) -> Dict[str, str]:
    """Retorna overrides de ambiente do manifesto de forma normalizada."""
    overrides = robot.get("env_overrides", {})
    if not isinstance(overrides, dict):
        return {}
    return {str(k): str(v) for k, v in overrides.items()}


@contextmanager
def _temporary_env(overrides: Dict[str, str]) -> Iterator[None]:
    """Aplica overrides de ambiente somente durante um escopo."""
    if not overrides:
        yield
        return

    sentinel = object()
    previous_values: Dict[str, object] = {}
    for key, value in overrides.items():
        previous_values[key] = os.environ.get(key, sentinel)
        os.environ[key] = value

    try:
        yield
    finally:
        for key, previous in previous_values.items():
            if previous is sentinel:
                os.environ.pop(key, None)
            else:
                os.environ[key] = str(previous)


@contextmanager
def _direct_import_context(robot_dir: Path) -> Iterator[None]:
    """Isola imports sensiveis durante execucao direta.

    Robos usam imports absolutos como `from config import ...` e `from services...`.
    Para evitar vazamento entre robos diretos, removemos modulos conflitantes
    antes da carga e restauramos ao final.
    """
    old_cwd = Path.cwd()
    inserted_path = False
    saved_modules: Dict[str, object] = {}

    def is_conflicting_module(name: str) -> bool:
        return (
            name in {"config", "main", "services", "api"}
            or name.startswith("services.")
            or name.startswith("api.")
        )

    for module_name in list(sys.modules.keys()):
        if is_conflicting_module(module_name):
            saved_modules[module_name] = sys.modules.pop(module_name)

    robot_dir_str = str(robot_dir)
    if robot_dir_str not in sys.path:
        sys.path.insert(0, robot_dir_str)
        inserted_path = True

    os.chdir(robot_dir)
    try:
        yield
    finally:
        for module_name in list(sys.modules.keys()):
            if is_conflicting_module(module_name):
                sys.modules.pop(module_name, None)

        sys.modules.update(saved_modules)

        if inserted_path:
            try:
                sys.path.remove(robot_dir_str)
            except ValueError:
                pass

        os.chdir(old_cwd)


def _run_direct(robot: Dict, robot_dir: Path) -> Dict:
    module_file = robot_dir / f"{robot['entry_module']}.py"
    if not module_file.exists():
        raise FileNotFoundError(f"Arquivo de entrada nao encontrado: {module_file}")

    unique_module_name = f"executor_dynamic_{robot['id']}_{robot['entry_module']}"
    env_overrides = _get_robot_env_overrides(robot)
    if env_overrides:
        logger.info(
            "Aplicando env_overrides para robo id=%s chaves=%s",
            robot["id"],
            ",".join(sorted(env_overrides.keys())),
        )

    with _temporary_env(env_overrides):
        with _direct_import_context(robot_dir):
            spec = importlib.util.spec_from_file_location(unique_module_name, module_file)
            if spec is None or spec.loader is None:
                raise ImportError(f"Nao foi possivel carregar modulo: {module_file}")

            module = importlib.util.module_from_spec(spec)
            sys.modules[unique_module_name] = module
            spec.loader.exec_module(module)

            entry_function_name = robot["entry_function"]
            entry_function = getattr(module, entry_function_name, None)
            if entry_function is None:
                raise AttributeError(
                    f"Funcao '{entry_function_name}' nao encontrada no modulo '{robot['entry_module']}'"
                )
            if not callable(entry_function):
                raise TypeError(
                    f"Objeto '{entry_function_name}' existe, mas nao e chamavel"
                )

            entry_function()

    return {"return_code": 0}


def _build_progress_env(progress_store: "ProgressStore") -> Dict[str, str]:
    """Monta variaveis de ambiente de progresso para subprocessos."""
    extra: Dict[str, str] = {
        "EXECUTOR_PROGRESS_FILE": str(progress_store.progress_path),
    }
    if progress_store.current_run_id:
        extra["EXECUTOR_RUN_ID"] = progress_store.current_run_id
    return extra


def _run_subprocess(
    robot: Dict,
    robot_dir: Path,
    progress_store: Optional["ProgressStore"] = None,
    heartbeat: Optional[_ExecutionHeartbeat] = None,
) -> Dict:
    module_file = robot_dir / f"{robot['entry_module']}.py"
    if not module_file.exists():
        raise FileNotFoundError(f"Arquivo de entrada nao encontrado: {module_file}")

    timeout_seconds = int(robot["timeout_seconds"])
    command = [sys.executable, str(module_file)]
    env_overrides = _get_robot_env_overrides(robot)
    process_env = os.environ.copy()
    process_env.update(env_overrides)

    # Injeta variaveis de progresso para robos que queiram reportar.
    if progress_store is not None:
        process_env.update(_build_progress_env(progress_store))
        process_env["EXECUTOR_ROBOT_ID"] = robot["id"]

    if env_overrides:
        logger.info(
            "Aplicando env_overrides para subprocesso id=%s chaves=%s",
            robot["id"],
            ",".join(sorted(env_overrides.keys())),
        )

    stdout_lines: List[str] = []
    stderr_lines: List[str] = []

    process = subprocess.Popen(
        command,
        cwd=str(robot_dir),
        env=process_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    def _stream_output(pipe, stream_name: str, buffer: List[str]) -> None:
        if pipe is None:
            return
        try:
            for line in iter(pipe.readline, ""):
                clean_line = line.rstrip("\r\n")
                if clean_line:
                    buffer.append(clean_line)
                    if heartbeat is not None:
                        heartbeat.note_log_line(clean_line)
                    if stream_name == "stdout":
                        logger.info("[%s] [INFO] %s | %s", _now_hms(), robot["id"], clean_line)
                    else:
                        logger.warning("[%s] [STDERR] %s | %s", _now_hms(), robot["id"], clean_line)
        finally:
            try:
                pipe.close()
            except Exception:
                pass

    t_out = threading.Thread(
        target=_stream_output,
        args=(process.stdout, "stdout", stdout_lines),
        daemon=True,
        name=f"{robot['id']}-stdout",
    )
    t_err = threading.Thread(
        target=_stream_output,
        args=(process.stderr, "stderr", stderr_lines),
        daemon=True,
        name=f"{robot['id']}-stderr",
    )
    t_out.start()
    t_err.start()

    try:
        return_code = process.wait(timeout=timeout_seconds)
        t_out.join(timeout=2)
        t_err.join(timeout=2)

        stdout_full = "\n".join(stdout_lines)
        stderr_full = "\n".join(stderr_lines)
        success = return_code == 0
        error_summary: Optional[str] = None
        if not success and stderr_lines:
            first_meaningful = next((ln.strip() for ln in stderr_lines if ln.strip()), None)
            error_summary = first_meaningful
        elif not success:
            error_summary = f"return_code={return_code}"

        return {
            "return_code": return_code,
            "stdout_preview": _truncate_preview(_normalize_subprocess_output(stdout_full)),
            "stderr_preview": _truncate_preview(_normalize_subprocess_output(stderr_full)),
            "success": success,
            "error": error_summary,
        }
    except subprocess.TimeoutExpired:
        process.kill()
        t_out.join(timeout=2)
        t_err.join(timeout=2)
        stdout_full = "\n".join(stdout_lines)
        stderr_full = "\n".join(stderr_lines)
        return {
            "return_code": None,
            "stdout_preview": _truncate_preview(_normalize_subprocess_output(stdout_full)),
            "stderr_preview": _truncate_preview(_normalize_subprocess_output(stderr_full)),
            "success": False,
            "error": f"Timeout apos {timeout_seconds}s",
        }


def _get_progress_env(
    progress_store: Optional["ProgressStore"], robot_id: str
) -> Dict[str, str]:
    """Retorna env vars de progresso para injecao em modo direct.

    Permite que robos direct usem RobotProgressReporter.from_env() da mesma
    forma que robos subprocess.
    """
    if progress_store is None:
        return {}
    env = _build_progress_env(progress_store)
    env["EXECUTOR_ROBOT_ID"] = robot_id
    return env


def _start_live_poller(
    progress_store: Optional["ProgressStore"], robot_id: str
) -> Optional[object]:
    """Inicia LiveProgressPoller se progress_store disponivel. Retorna instancia ou None."""
    if progress_store is None:
        return None
    try:
        from .progress_ui import LiveProgressPoller

        poller = LiveProgressPoller(
            progress_path=progress_store.progress_path,
            robot_id=robot_id,
            interval_seconds=2.0,
        )
        poller.start()
        return poller
    except Exception:
        return None


def _stop_live_poller(poller: Optional[object]) -> None:
    """Para o poller silenciosamente."""
    if poller is None:
        return
    try:
        poller.stop()  # type: ignore[union-attr]
    except Exception:
        pass


def run_robot(
    robot: Dict,
    base_dir: Optional[Path] = None,
    progress_store: Optional["ProgressStore"] = None,
) -> Dict:
    """Executa um robo conforme configuracao do manifesto.

    Se progress_store for informado:
    - Atualiza progresso antes e apos a execucao
    - Para modo direct: injeta EXECUTOR_PROGRESS_FILE/RUN_ID/ROBOT_ID no env
      para que o robo possa usar RobotProgressReporter.from_env()
    - Inicia LiveProgressPoller que imprime atualizacoes granulares em tempo real
    """
    result = _build_result_base(robot)
    started = _utc_now_iso()
    start_perf = time.perf_counter()
    result["started_at"] = started

    robots_root = (base_dir or Path.cwd()).resolve()
    robot_dir = (robots_root / robot["path"]).resolve()

    logger.info(
        "Iniciando robo id=%s mode=%s path=%s",
        robot["id"],
        robot["execution_mode"],
        robot_dir,
    )

    if progress_store is not None:
        progress_store.start_robot(robot["id"])

    # Poller imprime atualizacoes granulares enquanto o robo executa.
    poller = _start_live_poller(progress_store, robot["id"])
    heartbeat = _ExecutionHeartbeat(robot_id=robot["id"], progress_store=progress_store)
    heartbeat.start()
    logger.info(
        "[%s] [START] %s | mode=%s",
        _now_hms(),
        robot["id"],
        robot["execution_mode"],
    )

    try:
        if not robot_dir.exists():
            raise FileNotFoundError(f"Pasta do robo nao encontrada: {robot_dir}")

        mode = robot["execution_mode"]
        if mode == "direct":
            # Injeta env vars de progresso para que RobotProgressReporter.from_env()
            # funcione dentro do robo direct, igual ao modo subprocess.
            progress_env = _get_progress_env(progress_store, robot["id"])
            with _temporary_env(progress_env):
                execution_data = _run_direct(robot, robot_dir)
            result["success"] = True
            result["return_code"] = execution_data.get("return_code")
        elif mode == "subprocess":
            execution_data = _run_subprocess(
                robot,
                robot_dir,
                progress_store=progress_store,
                heartbeat=heartbeat,
            )
            result["success"] = execution_data.get("success", False)
            result["return_code"] = execution_data.get("return_code")
            result["stdout_preview"] = execution_data.get("stdout_preview", "")
            result["stderr_preview"] = execution_data.get("stderr_preview", "")
            if execution_data.get("error"):
                result["error"] = execution_data["error"]
        else:
            raise ValueError(f"execution_mode nao suportado: {mode}")

    except Exception as exc:
        result["success"] = False
        result["error"] = str(exc)
        logger.error(
            "Erro durante a execucao do robo: %s", exc, exc_info=True
        )

    finally:
        last_stage, last_message = heartbeat.snapshot()
        result["last_stage"] = last_stage
        result["last_message"] = last_message
        heartbeat.stop()
        # Para o poller ANTES de chamar finish_robot para evitar imprimir estado final.
        _stop_live_poller(poller)

    finished = _utc_now_iso()
    duration = time.perf_counter() - start_perf
    result["finished_at"] = finished
    result["duration_seconds"] = round(duration, 3)

    if progress_store is not None:
        progress_store.finish_robot(
            robot["id"],
            success=result["success"],
            error=result.get("error"),
        )

    if result["success"]:
        logger.info(
            "[%s] [OK] %s | duracao=%s | ultimo_estagio=%s",
            _now_hms(),
            robot["id"],
            _format_elapsed_hms(result["duration_seconds"]),
            result.get("last_stage") or "desconhecido",
        )
    else:
        logger.error(
            "[%s] [FAIL] %s | duracao=%s | ultimo_estagio=%s | erro=%s",
            _now_hms(),
            robot["id"],
            _format_elapsed_hms(result["duration_seconds"]),
            result.get("last_stage") or "desconhecido",
            result["error"] or "sem detalhes",
        )

    return result


def run_enabled_robots(
    robots: List[Dict],
    base_dir: Optional[Path] = None,
    progress_store: Optional["ProgressStore"] = None,
) -> List[Dict]:
    """Executa robos habilitados em sequencia, sem parar o lote em falhas."""
    results: List[Dict] = []
    for robot in robots:
        if not robot.get("enabled", False):
            logger.info("Ignorando robo desabilitado id=%s", robot["id"])
            if progress_store is not None:
                progress_store.mark_skipped(robot["id"])
            continue
        results.append(
            run_robot(robot=robot, base_dir=base_dir, progress_store=progress_store)
        )
    return results
