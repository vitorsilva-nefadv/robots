"""
Módulo de compatibilidade para imports antigos.
Permite usar 'python_core' em vez de imports diretos.
"""
# Re-exportar todos os módulos principais
from env_manager import env_loader, env_writer
from process_manager import flags, run_manager, supervisor_client
from robot_logging import setup_logger
from scheduler import rules, evaluator, cron_simulator
from utils import file_utils, time_utils, json_utils
import status_manager

# Criar aliases para compatibilidade
env_manager = type('env_manager', (), {
    'env_loader': env_loader,
    'env_writer': env_writer,
})()

process_manager = type('process_manager', (), {
    'flags': flags,
    'run_manager': run_manager,
    'supervisor_client': supervisor_client,
})()

robot_logging = type('robot_logging', (), {
    'setup_logger': setup_logger,
})()

# Funções de conveniência
def load_env(robot_path=None):
    """Alias para EnvLoader.load()"""
    if robot_path:
        loader = env_loader.EnvLoader(robot_path)
        return loader
    return env_loader.EnvLoader

def update_status(robot_path=None, **kwargs):
    """Alias para StatusManager.update()"""
    if robot_path:
        status = status_manager.StatusManager(robot_path)
        if 'success' in kwargs:
            status.set_running(kwargs.get('success', False))
        if 'error' in kwargs:
            status.set_error(kwargs['error'])
        return status
    return status_manager.StatusManager

def check_stop_flag(robot_path=None):
    """Alias para FlagManager.check_stop()"""
    if robot_path:
        flag_mgr = flags.FlagManager(robot_path)
        return flag_mgr.check_stop()
    return flags.FlagManager

__all__ = [
    'env_manager', 'process_manager', 'robot_logging',
    'load_env', 'update_status', 'check_stop_flag',
    'status_manager', 'scheduler', 'utils'
]
