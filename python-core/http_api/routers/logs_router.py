"""
Router para endpoints de logs do robô.
"""
from fastapi import APIRouter, Depends
from pathlib import Path
from typing import List, Optional, Callable
from utils.file_utils import file_exists


def create_router(get_robot_path: Callable[[], str]) -> APIRouter:
    """
    Cria o router de logs.
    
    Args:
        get_robot_path: Função que retorna o caminho do robô
        
    Returns:
        Router configurado
    """
    router = APIRouter(prefix="/logs", tags=["logs"])
    
    @router.get("")
    async def get_logs(
        robot_path: str = Depends(get_robot_path),
        lines: int = 100,
        log_type: str = "runtime"
    ) -> dict:
        """
        Retorna as últimas linhas do log.
        
        Args:
            robot_path: Caminho base do robô
            lines: Número de linhas a retornar
            log_type: Tipo de log (runtime ou error)
            
        Returns:
            Dicionário com linhas do log
        """
        log_file = Path(robot_path) / 'logs' / f"{log_type}.log"
        
        if not file_exists(str(log_file)):
            return {
                'log_type': log_type,
                'lines': [],
                'total_lines': 0
            }
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
            
            # Retornar últimas N linhas
            last_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
            
            return {
                'log_type': log_type,
                'lines': [line.rstrip('\n') for line in last_lines],
                'total_lines': len(all_lines)
            }
        except (IOError, OSError):
            return {
                'log_type': log_type,
                'lines': [],
                'total_lines': 0,
                'error': 'Erro ao ler arquivo de log'
            }
    
    @router.get("/error")
    async def get_error_logs(
        robot_path: str = Depends(get_robot_path),
        lines: int = 100
    ) -> dict:
        """
        Retorna as últimas linhas do log de erro.
        
        Args:
            robot_path: Caminho base do robô
            lines: Número de linhas a retornar
            
        Returns:
            Dicionário com linhas do log de erro
        """
        log_file = Path(robot_path) / 'logs' / 'error.log'
        
        if not file_exists(str(log_file)):
            return {
                'log_type': 'error',
                'lines': [],
                'total_lines': 0
            }
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                all_lines = f.readlines()
            
            # Retornar últimas N linhas
            last_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
            
            return {
                'log_type': 'error',
                'lines': [line.rstrip('\n') for line in last_lines],
                'total_lines': len(all_lines)
            }
        except (IOError, OSError):
            return {
                'log_type': 'error',
                'lines': [],
                'total_lines': 0,
                'error': 'Erro ao ler arquivo de log'
            }
    
    return router
