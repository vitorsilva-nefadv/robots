"""Progresso de execucao persistido em JSON.

Gera e mantém executor/runtime_progress.json com status geral do lote
e status individual de cada robo.

Uso tipico:
    ps = ProgressStore(base_dir=Path.cwd())
    run_id = ps.init_run(command="run-all", robot_ids=["robo_a", "robo_b"])
    ps.start_robot("robo_a")
    ps.finish_robot("robo_a", success=True)
    ps.finish_run()

Robos subprocess recebem as variaveis de ambiente:
    EXECUTOR_PROGRESS_FILE  -- caminho absoluto do arquivo de progresso
    EXECUTOR_RUN_ID         -- identificador unico da execucao
    EXECUTOR_ROBOT_ID       -- id do robo em execucao
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


def _utc_now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def _make_run_id() -> str:
    ts = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    suffix = str(uuid.uuid4())[:8]
    return f"{ts}-{suffix}"


def _empty_run() -> Dict:
    return {
        "version": 1,
        "run_id": None,
        "command": None,
        "status": "idle",
        "total": 0,
        "completed": 0,
        "succeeded": 0,
        "failed": 0,
        "skipped": 0,
        "percent": 0,
        "current_robot": None,
        "started_at": None,
        "finished_at": None,
        "message": "Sem execucao em andamento.",
        "robots": {},
    }


def _empty_robot() -> Dict:
    return {
        "status": "pending",
        "percent": 0,
        "phase": "pending",
        "message": "Aguardando...",
        "started_at": None,
        "finished_at": None,
        "error": None,
    }


class ProgressStore:
    """Leitura e escrita de runtime_progress.json."""

    def __init__(
        self,
        base_dir: Optional[Path] = None,
        filename: str = "runtime_progress.json",
    ):
        self.base_dir = (base_dir or Path.cwd()).resolve()
        self.progress_path = self.base_dir / "executor" / filename
        self.progress_path.parent.mkdir(parents=True, exist_ok=True)
        # run_id da execucao atual (preenchido por init_run).
        self.current_run_id: Optional[str] = None

    # ---- I/O interno ----

    def _read(self) -> Dict:
        try:
            raw = self.progress_path.read_text(encoding="utf-8").strip()
            if not raw:
                return _empty_run()
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                return _empty_run()
            return parsed
        except Exception:
            return _empty_run()

    def _write(self, data: Dict) -> None:
        tmp = self.progress_path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        tmp.replace(self.progress_path)

    # ---- API publica ----

    def init_run(
        self,
        command: str,
        robot_ids: List[str],
        run_id: Optional[str] = None,
    ) -> str:
        """Inicializa progresso para um novo lote/execucao.

        Retorna o run_id gerado (ou o informado).
        """
        rid = run_id or _make_run_id()
        self.current_run_id = rid

        robots: Dict[str, Dict] = {rid_: _empty_robot() for rid_ in robot_ids}

        data = _empty_run()
        data.update(
            {
                "run_id": rid,
                "command": command,
                "status": "running",
                "total": len(robot_ids),
                "completed": 0,
                "succeeded": 0,
                "failed": 0,
                "skipped": 0,
                "percent": 0,
                "current_robot": None,
                "started_at": _utc_now_iso(),
                "finished_at": None,
                "message": f"Lote iniciado. Total: {len(robot_ids)} robo(s).",
                "robots": robots,
            }
        )
        self._write(data)
        return rid

    def start_robot(self, robot_id: str) -> None:
        """Marca um robo como em execucao."""
        data = self._read()
        data.setdefault("robots", {})
        data["robots"][robot_id] = {
            "status": "running",
            "percent": 0,
            "phase": "running",
            "message": "Executando...",
            "started_at": _utc_now_iso(),
            "finished_at": None,
            "error": None,
        }
        completed = data.get("completed", 0)
        total = max(data.get("total", 1), 1)
        data["current_robot"] = robot_id
        data["percent"] = int(completed / total * 100)
        data["message"] = f"Executando {completed + 1}/{total}: {robot_id}"
        self._write(data)

    def finish_robot(
        self, robot_id: str, success: bool, error: Optional[str] = None
    ) -> None:
        """Marca um robo como concluido (sucesso ou falha)."""
        data = self._read()
        data.setdefault("robots", {})

        robot_entry = data["robots"].get(robot_id, _empty_robot())
        robot_entry["status"] = "success" if success else "failure"
        robot_entry["percent"] = 100
        robot_entry["phase"] = "finished"
        robot_entry["finished_at"] = _utc_now_iso()
        if success:
            robot_entry["message"] = "Concluido com sucesso."
            robot_entry["error"] = None
        else:
            robot_entry["message"] = f"Falhou: {error or 'sem detalhes'}"
            robot_entry["error"] = error
        data["robots"][robot_id] = robot_entry

        completed = data.get("completed", 0) + 1
        succeeded = data.get("succeeded", 0) + (1 if success else 0)
        failed = data.get("failed", 0) + (0 if success else 1)
        total = max(data.get("total", 1), 1)

        data["completed"] = completed
        data["succeeded"] = succeeded
        data["failed"] = failed
        data["percent"] = int(completed / total * 100)
        data["message"] = (
            f"Concluidos {completed}/{total}. "
            f"Sucesso: {succeeded}, Falha: {failed}."
        )
        self._write(data)

    def mark_skipped(self, robot_id: str, reason: str = "desabilitado") -> None:
        """Marca um robo como ignorado."""
        data = self._read()
        data.setdefault("robots", {})
        data["robots"][robot_id] = {
            "status": "skipped",
            "percent": 100,
            "phase": "skipped",
            "message": f"Ignorado ({reason}).",
            "started_at": None,
            "finished_at": _utc_now_iso(),
            "error": None,
        }
        skipped = data.get("skipped", 0) + 1
        completed = data.get("completed", 0) + 1
        total = max(data.get("total", 1), 1)
        data["skipped"] = skipped
        data["completed"] = completed
        data["percent"] = int(completed / total * 100)
        self._write(data)

    def finish_run(self) -> None:
        """Finaliza o lote e calcula status final."""
        data = self._read()
        failed = data.get("failed", 0)
        succeeded = data.get("succeeded", 0)
        total = data.get("total", 0)

        if total == 0:
            status = "success"
        elif failed == 0:
            status = "success"
        elif succeeded == 0:
            status = "failure"
        else:
            status = "partial_failure"

        data["status"] = status
        data["finished_at"] = _utc_now_iso()
        data["percent"] = 100
        data["current_robot"] = None
        data["message"] = (
            f"Lote finalizado. Sucesso: {succeeded}/{total}."
            + (f" Falhas: {failed}." if failed else "")
        )
        self._write(data)

    def get_progress(self) -> Dict:
        """Retorna estado atual de progresso."""
        return self._read()
