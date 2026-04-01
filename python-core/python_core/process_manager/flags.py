"""
Compatibilidade: python_core.process_manager.flags
Re-exporta FlagManager e cria função check_stop_flag() para compatibilidade
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent.parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from process_manager.flags import FlagManager

# Função de compatibilidade check_stop_flag()
_flag_managers = {}

def check_stop_flag(robot_path=None):
    """
    Função de compatibilidade para verificar flag de parada.
    
    Args:
        robot_path: Caminho do robô (opcional, usa diretório atual se None)
    """
    import os
    if robot_path is None:
        robot_path = os.getcwd()
    
    if robot_path not in _flag_managers:
        _flag_managers[robot_path] = FlagManager(robot_path)
    
    return _flag_managers[robot_path].check_stop()

# Re-exportar classe
__all__ = ['FlagManager', 'check_stop_flag']
