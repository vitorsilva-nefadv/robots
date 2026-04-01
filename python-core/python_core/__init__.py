"""
Módulo de compatibilidade python_core (com underscore).
Cria estrutura de pacote para imports como: from python_core.env_manager.env_loader import load_env
"""
import sys
from pathlib import Path

# Obter caminho do python-core
_core_path = Path(__file__).parent.parent

# Adicionar ao path se não estiver
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

# Re-exportar módulos
from env_manager import env_loader, env_writer
from process_manager import flags, run_manager
from robot_logging import setup_logger
import status_manager

# Criar estrutura de pacote
class _EnvManager:
    env_loader = env_loader
    env_writer = env_writer

class _ProcessManager:
    flags = flags
    run_manager = run_manager

class _RobotLogging:
    setup_logger = setup_logger

# Criar módulos de compatibilidade
env_manager = _EnvManager()
process_manager = _ProcessManager()
robot_logging = _RobotLogging()

# Exportar
__all__ = ['env_manager', 'process_manager', 'robot_logging', 'status_manager']
