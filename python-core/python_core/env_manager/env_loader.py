"""
Compatibilidade: python_core.env_manager.env_loader
Re-exporta EnvLoader e cria função load_env() para compatibilidade
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent.parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from env_manager.env_loader import EnvLoader

# Função de compatibilidade load_env()
_loaded_envs = {}

def load_env(robot_path=None):
    """
    Função de compatibilidade para carregar .env.
    Se robot_path for fornecido, carrega e retorna o loader.
    Se não, usa o diretório atual como robot_path.
    """
    import os
    if robot_path is None:
        robot_path = os.getcwd()
    
    if robot_path not in _loaded_envs:
        _loaded_envs[robot_path] = EnvLoader(robot_path)
    
    # Carregar variáveis no ambiente do sistema
    loader = _loaded_envs[robot_path]
    for key, value in loader.get_all().items():
        os.environ[key] = value
    
    return loader

# Re-exportar classe
__all__ = ['EnvLoader', 'load_env']
