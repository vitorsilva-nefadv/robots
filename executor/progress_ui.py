"""Renderizacao visual de progresso no terminal.

Usa apenas ASCII para compatibilidade com terminais Windows (cp1252/cp850).
Escreve direto para stdout via print(). Sem dependencias externas.

Inclui LiveProgressPoller: thread de background que imprime atualizacoes
granulares do robo em execucao sempre que o robo reportar progresso via
RobotProgressReporter (escrevendo em runtime_progress.json).

Uso basico:
    # Execucao de um unico robo
    ui_single_start("robo_x")
    result = run_robot(...)
    ui_single_done("robo_x", result["success"], result["duration_seconds"])

    # Execucao em lote
    tp = TerminalProgress(total=3, label="run-all")
    tp.batch_start()
    for i, robot in enumerate(robots, 1):
        tp.robot_start(robot["id"], i)
        result = run_robot(robot, ...)
        tp.robot_done(robot["id"], i, result["success"], result["duration_seconds"])
    tp.batch_done()
"""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path
from typing import Optional

_BAR_WIDTH = 22
_LINE_WIDTH = 62


# ---------------------------------------------------------------------------
# Primitivas de renderizacao (ASCII puro)
# ---------------------------------------------------------------------------

def _bar(percent: int, width: int = _BAR_WIDTH) -> str:
    """Renderiza barra [####....] com base no percentual 0-100."""
    filled = int(width * max(0, min(100, percent)) / 100)
    empty = width - filled
    return f"[{'#' * filled}{'.' * empty}]"


def _icon(success: Optional[bool]) -> str:
    if success is None:
        return "SKIP"
    return "OK  " if success else "FAIL"


def _div(char: str = "-", width: int = _LINE_WIDTH) -> str:
    return char * width


def _flush() -> None:
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Execucao de robo individual
# ---------------------------------------------------------------------------

def ui_single_start(robot_id: str) -> float:
    """Imprime cabecalho para execucao de um unico robo.

    Retorna o tempo de inicio (perf_counter) para calculo de duracao.
    """
    print()
    print(_div("="))
    print(f"  Executando: {robot_id}")
    print(_div("="))
    _flush()
    return time.perf_counter()


def ui_single_done(
    robot_id: str,
    success: bool,
    duration: float,
    error: Optional[str] = None,
) -> None:
    """Imprime resultado de execucao de um unico robo."""
    icon = _icon(success)
    status = "SUCESSO" if success else "FALHOU"
    extra = ""
    if not success and error:
        short = error[:70] + "..." if len(error) > 70 else error
        extra = f"\n    {short}"
    print(_div("="))
    print(f"  [{icon}] {status}  |  {robot_id}  |  {duration:.2f}s{extra}")
    print(_div("="))
    print()
    _flush()


# ---------------------------------------------------------------------------
# Execucao em lote
# ---------------------------------------------------------------------------

class TerminalProgress:
    """Progresso visual para execucoes em lote (run-all, run-due)."""

    def __init__(self, total: int, label: str = ""):
        self.total = max(total, 1)
        self.label = label
        self.completed = 0
        self.succeeded = 0
        self.failed = 0
        self.skipped = 0
        self._batch_t0: float = 0.0

    # ---- Eventos ----

    def batch_start(self) -> None:
        """Imprime cabecalho do lote."""
        self._batch_t0 = time.perf_counter()
        total_label = f"{self.total} robo(s)"
        header = (
            f"  {self.label}  |  {total_label}" if self.label else f"  {total_label}"
        )
        print()
        print(_div("="))
        print(header)
        print(_div("="))
        print()
        _flush()

    def robot_start(self, robot_id: str, index: int) -> None:
        """Imprime linha de inicio do robo."""
        print(f"[{index}/{self.total}] >>  {robot_id}")
        _flush()

    def robot_done(
        self,
        robot_id: str,
        index: int,
        success: bool,
        duration: float,
        error: Optional[str] = None,
    ) -> None:
        """Imprime linha de resultado e atualiza contadores."""
        self.completed += 1
        if success:
            self.succeeded += 1
        else:
            self.failed += 1

        icon = _icon(success)
        pct = int(self.completed / self.total * 100)
        bar = _bar(pct)

        if success:
            detail = f"{duration:.1f}s"
        else:
            short = (
                (error[:45] + "...") if error and len(error) > 45 else (error or "sem detalhes")
            )
            detail = f"FALHOU - {short}"

        robot_col = f"{robot_id:<38}"
        detail_col = f"{detail:<28}"
        print(f"[{index}/{self.total}] [{icon}]  {robot_col}  {detail_col}  {bar} {pct:>3}%")
        print()
        _flush()

    def robot_skipped(self, robot_id: str, index: int) -> None:
        """Imprime linha de robo ignorado."""
        self.completed += 1
        self.skipped += 1
        pct = int(self.completed / self.total * 100)
        bar = _bar(pct)
        robot_col = f"{robot_id:<38}"
        print(f"[{index}/{self.total}] [SKIP]  {robot_col}  {'ignorado':<28}  {bar} {pct:>3}%")
        print()
        _flush()

    def batch_done(self) -> None:
        """Imprime resumo final do lote."""
        elapsed = time.perf_counter() - self._batch_t0
        parts = [f"OK:{self.succeeded}", f"FAIL:{self.failed}", f"SKIP:{self.skipped}"]
        summary = "  RESUMO  " + "  ".join(parts) + f"  |  {elapsed:.1f}s total"
        print(_div("="))
        print(summary)
        print(_div("="))
        print()
        _flush()


# ---------------------------------------------------------------------------
# Ciclo loop
# ---------------------------------------------------------------------------

def ui_loop_cycle_start(cycle: int, n_due: int, timestamp: str) -> float:
    """Imprime cabecalho de ciclo do loop. Retorna tempo de inicio."""
    t0 = time.perf_counter()
    print()
    print(_div("-"))
    print(f"  Ciclo #{cycle}  |  {timestamp}  |  {n_due} robo(s) due")
    print(_div("-"))
    _flush()
    return t0


def ui_loop_cycle_done(succeeded: int, failed: int, elapsed: float, next_sleep: int) -> None:
    """Imprime rodape de ciclo do loop."""
    status = f"OK:{succeeded}  FAIL:{failed}"
    print(_div("-"))
    print(f"  Ciclo concluido: {status}  |  proximo em {next_sleep}s")
    print(_div("-"))
    _flush()


def ui_loop_idle(sleep_seconds: int) -> None:
    """Imprime linha de ciclo ocioso (sem robos due)."""
    print(f"  [sem robos due]  proximo ciclo em {sleep_seconds}s")
    _flush()


# ---------------------------------------------------------------------------
# Poller de progresso granular em background
# ---------------------------------------------------------------------------

class LiveProgressPoller:
    """Thread de background que imprime atualizacoes granulares do robo.

    Le runtime_progress.json a cada `interval_seconds` e imprime uma linha
    de status sempre que o percentual ou a fase do robo mudar.

    Comportamento:
    - Silencioso enquanto percent == 0 (aguarda robot reportar progresso)
    - Imprime apenas quando algo muda (evita flooding)
    - Seguro para coexistir com logs no mesmo stdout
    - Para de imprimir ao chamar .stop()

    Uso:
        poller = LiveProgressPoller(progress_path, robot_id)
        poller.start()
        run_robot(...)   # bloqueante
        poller.stop()
    """

    def __init__(
        self,
        progress_path: Path,
        robot_id: str,
        interval_seconds: float = 2.0,
    ):
        self._path = progress_path
        self._robot_id = robot_id
        self._interval = interval_seconds
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._last_percent: int = -1
        self._last_phase: str = ""

    def start(self) -> None:
        """Inicia o poller em thread daemon."""
        self._stop_event.clear()
        self._last_percent = -1
        self._last_phase = ""
        self._thread = threading.Thread(target=self._loop, daemon=True, name="progress-poller")
        self._thread.start()

    def stop(self) -> None:
        """Para o poller e aguarda a thread encerrar (max 3s)."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
            self._thread = None

    def _loop(self) -> None:
        # Aguarda breve periodo inicial (0.5s) antes do primeiro poll para dar
        # tempo ao robo inicializar e escrever o primeiro update.
        if self._stop_event.wait(timeout=0.5):
            return
        while not self._stop_event.is_set():
            self._poll_once()
            self._stop_event.wait(timeout=self._interval)

    def _poll_once(self) -> None:
        try:
            raw = self._path.read_text(encoding="utf-8")
            data = json.loads(raw)
            robot_data = data.get("robots", {}).get(self._robot_id, {})
            percent = int(robot_data.get("percent", 0))
            phase = str(robot_data.get("phase", ""))
            message = str(robot_data.get("message", ""))

            # Nao imprime enquanto percent == 0 (robo ainda nao reportou nada util)
            if percent == 0:
                return

            # Imprime apenas quando algo mudou
            if percent == self._last_percent and phase == self._last_phase:
                return

            self._last_percent = percent
            self._last_phase = phase

            bar = _bar(percent, width=16)
            # Trunca mensagem para nao ultrapassar ~80 chars totais
            short_msg = (message[:45] + "...") if len(message) > 45 else message
            phase_col = f"[{phase}]" if phase else ""
            print(f"  >> {bar} {percent:>3}%  {phase_col:<16}  {short_msg}")
            _flush()
        except Exception:
            # JSON pode estar sendo escrito atomicamente — ignora leitura parcial.
            pass
