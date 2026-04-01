"""
Compatibilidade: python_core.status_manager
Re-exporta StatusManager e cria função update_status() para compatibilidade
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from status_manager import StatusManager

# Função de compatibilidade update_status()
_status_managers = {}

def update_status(robot_path=None, success=None, error=None, progress=None, **kwargs):
    """
    Função de compatibilidade para atualizar status.
    
    Args:
        robot_path: Caminho do robô (opcional, usa diretório atual se None)
        success: Se a execução foi bem-sucedida (quando fornecido, indica que execução terminou)
        error: Mensagem de erro (opcional)
        progress: Dicionário com informações de progresso (opcional)
        **kwargs: Outros parâmetros
    """
    import os
    if robot_path is None:
        robot_path = os.getcwd()
    
    if robot_path not in _status_managers:
        _status_managers[robot_path] = StatusManager(robot_path)
    status = _status_managers[robot_path]
    
    # Se success foi fornecido, significa que a execução terminou
    # Portanto, o robô não está mais rodando (running=False)
    if success is not None:
        # A execução terminou, então o robô não está mais rodando
        status.set_running(False)
    
    if error:
        status.set_error(error)
    elif success:
        status.clear_error()
    
    if progress is not None:
        status.update(progress=progress)
    elif success is not None:  # Se a execução terminou (sucesso ou erro), limpar progresso
        status.clear_progress()
    
    return status

# Re-exportar classe
__all__ = ['StatusManager', 'update_status']
