"""
API FastAPI padrão para o robô CobCloud - Relatórios de Ocorrências.
"""
import sys
import os
from pathlib import Path

# CRÍTICO: Importar logging padrão ANTES de adicionar python-core ao path
import logging as _ensure_std_logging
_std_logging_module = _ensure_std_logging
_std_logging_file = _ensure_std_logging.__file__

# Obter caminhos absolutos baseados no arquivo atual
_current_file = Path(__file__).resolve()
_robots_dir = _current_file.parent.parent  # robots/
_project_root = _robots_dir.parent  # raiz do projeto

# Adicionar python-core ao path (usando caminho absoluto)
core_path = _robots_dir / 'python-core'
core_path_abs = core_path.resolve()
if str(core_path_abs) not in sys.path:
    sys.path.insert(0, str(core_path_abs))

# Verificar e restaurar logging se necessário
import logging as _check_logging
if _check_logging.__file__ != _std_logging_file:
    if 'logging' in sys.modules:
        del sys.modules['logging']
    sys.modules['logging'] = _std_logging_module

# Adicionar raiz do robô ao path para importar main (usando caminho absoluto)
robot_path = _current_file.parent.resolve()
if str(robot_path) not in sys.path:
    sys.path.insert(0, str(robot_path))

# Mudar para o diretório do robô para garantir que caminhos relativos funcionem
os.chdir(str(robot_path))

from http_api.base_api import BaseRobotAPI
from main import run_once


def create_app():
    """
    Cria e retorna a aplicação FastAPI do robô.
    
    Returns:
        Aplicação FastAPI
    """
    api = BaseRobotAPI(
        robot_path=str(robot_path),
        robot_name="CobCloud - Relatórios de Ocorrências",
        port=8004
    )
    
    # Adicionar endpoint customizado /run-once
    @api.app.post("/run-once")
    def api_run_once():
        run_once()
        return {"ok": True}
    
    return api.get_app()


# Para uso com uvicorn diretamente
app = create_app()


if __name__ == "__main__":
    api = BaseRobotAPI(
        robot_path=str(robot_path),
        robot_name="CobCloud - Relatórios de Ocorrências",
        port=8004
    )
    
    # Adicionar endpoint customizado /run-once
    @api.app.post("/run-once")
    def api_run_once():
        run_once()
        return {"ok": True}
    
    api.run(host="0.0.0.0", port=8004)
