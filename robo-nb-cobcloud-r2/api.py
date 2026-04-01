"""
API FastAPI padrão para o robô CobCloud R2.
"""
import logging as _ensure_std_logging
import os
import sys
from pathlib import Path

_std_logging_module = _ensure_std_logging
_std_logging_file = _ensure_std_logging.__file__

_current_file = Path(__file__).resolve()
_robots_dir = _current_file.parent.parent
_project_root = _robots_dir.parent

core_path = _robots_dir / "python-core"
core_path_abs = core_path.resolve()

if str(core_path_abs) not in sys.path:
    sys.path.insert(0, str(core_path_abs))

import logging as _check_logging

if _check_logging.__file__ != _std_logging_file:
    if "logging" in sys.modules:
        del sys.modules["logging"]
    sys.modules["logging"] = _std_logging_module

robot_path = _current_file.parent.resolve()
if str(robot_path) not in sys.path:
    sys.path.insert(0, str(robot_path))

os.chdir(str(robot_path))

from http_api.base_api import BaseRobotAPI
from main import run_once


def create_app():
    """
    Cria e retorna a aplicação FastAPI para o robô.
    """
    api = BaseRobotAPI(
        robot_path=str(robot_path),
        robot_name="CobCloud R2 - Colaboradores Ativos",
        port=8005,
    )

    @api.app.post("/run-once")
    def api_run_once():
        run_once()
        return {"ok": True}

    return api.get_app()


app = create_app()


if __name__ == "__main__":
    api = BaseRobotAPI(
        robot_path=str(robot_path),
        robot_name="CobCloud R2 - Colaboradores Ativos",
        port=8005,
    )

    @api.app.post("/run-once")
    def api_run_once():
        run_once()
        return {"ok": True}

    api.run(host="0.0.0.0", port=8005)
