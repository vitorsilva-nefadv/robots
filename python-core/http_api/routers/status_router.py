"""
Router para endpoints de status do robô.
"""
from fastapi import APIRouter, Depends
from typing import Dict, Callable
from pathlib import Path
from utils.file_utils import read_json_file


def create_router(get_robot_path: Callable[[], str]) -> APIRouter:
    """
    Cria o router de status.
    
    Args:
        get_robot_path: Função que retorna o caminho do robô
        
    Returns:
        Router configurado
    """
    router = APIRouter(prefix="/status", tags=["status"])
    
    @router.get("")
    async def get_status(robot_path: str = Depends(get_robot_path)) -> Dict:
        """
        Retorna o status atual do robô.
        
        Args:
            robot_path: Caminho base do robô (injetado via dependência)
            
        Returns:
            Dicionário com status do robô
        """
        status_file = Path(robot_path) / 'status.json'
        status = read_json_file(str(status_file), {
            'running': False,
            'pid': None,
            'last_execution': None,
            'last_error': None,
            'updated_at': None,
            'progress': None
        })
        
        return status
    
    return router
