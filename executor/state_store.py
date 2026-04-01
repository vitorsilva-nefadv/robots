"""Persistencia simples de estado do scheduler em JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional


class RuntimeStateStore:
    """Leitura e escrita de runtime_state.json."""

    def __init__(self, base_dir: Optional[Path] = None, filename: str = "runtime_state.json"):
        self.base_dir = (base_dir or Path.cwd()).resolve()
        self.state_path = self.base_dir / "executor" / filename
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file()

    def _empty_state(self) -> Dict:
        return {"version": 1, "robots": {}}

    def _ensure_file(self) -> None:
        if not self.state_path.exists():
            self._write_state(self._empty_state())
            return

        try:
            data = self._read_state()
            if not isinstance(data, dict) or "robots" not in data:
                self._write_state(self._empty_state())
        except Exception:
            self._write_state(self._empty_state())

    def _read_state(self) -> Dict:
        try:
            raw = self.state_path.read_text(encoding="utf-8").strip()
            if not raw:
                return self._empty_state()
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                return self._empty_state()
            if "robots" not in parsed or not isinstance(parsed["robots"], dict):
                parsed["robots"] = {}
            if "version" not in parsed:
                parsed["version"] = 1
            return parsed
        except Exception:
            return self._empty_state()

    def _write_state(self, data: Dict) -> None:
        tmp_path = self.state_path.with_suffix(".tmp")
        tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp_path.replace(self.state_path)

    def load(self) -> Dict:
        return self._read_state()

    def get_robot_state(self, robot_id: str) -> Dict:
        data = self._read_state()
        return data.get("robots", {}).get(robot_id, {})

    def set_robot_state(self, robot_id: str, robot_state: Dict) -> None:
        data = self._read_state()
        data.setdefault("robots", {})
        data["robots"][robot_id] = robot_state
        self._write_state(data)

    def update_after_execution(self, robot_id: str, result: Dict, run_key: Optional[str] = None) -> None:
        current = self.get_robot_state(robot_id)

        current["last_started_at"] = result.get("started_at")
        current["last_finished_at"] = result.get("finished_at")
        current["last_attempt_at"] = result.get("started_at")
        current["last_status"] = "success" if result.get("success") else "failure"

        if result.get("success"):
            current["last_success_at"] = result.get("finished_at")

        if run_key:
            current["last_run_key"] = run_key

        self.set_robot_state(robot_id, current)

