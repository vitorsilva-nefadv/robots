"""
Router para endpoints de ações do robô (start, stop, restart).
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Callable
from process_manager.run_manager import RunManager
from process_manager.flags import FlagManager


def create_router(get_robot_path: Callable[[], str]) -> APIRouter:
    """
    Cria o router de ações.
    
    Args:
        get_robot_path: Função que retorna o caminho do robô
        
    Returns:
        Router configurado
    """
    router = APIRouter(prefix="/action", tags=["actions"])
    
    class ActionResponse(BaseModel):
        success: bool
        message: str
        pid: int = None
    
    @router.post("/start")
    async def start_robot(robot_path: str = Depends(get_robot_path)) -> ActionResponse:
        """
        Inicia o robô.
        
        Args:
            robot_path: Caminho base do robô (passado via dependência)
            
        Returns:
            Resposta com status da ação
        """
        try:
            manager = RunManager(robot_path)
            flags = FlagManager(robot_path)
            
            # Limpar flags
            flags.clear_all()
            
            success, pid = manager.start()
            
            if success:
                return ActionResponse(
                    success=True,
                    message="Robô iniciado com sucesso",
                    pid=pid
                )
            else:
                raise HTTPException(status_code=400, detail="Falha ao iniciar robô")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/stop")
    async def stop_robot(
        robot_path: str = Depends(get_robot_path),
        force: bool = False
    ) -> ActionResponse:
        """
        Para o robô.
        
        Args:
            robot_path: Caminho base do robô
            force: Se True, força a parada
            
        Returns:
            Resposta com status da ação
        """
        try:
            manager = RunManager(robot_path)
            flags = FlagManager(robot_path)
            
            # Criar flag de parada
            flags.set_stop()
            
            success = manager.stop(force=force)
            
            if success:
                return ActionResponse(
                    success=True,
                    message="Robô parado com sucesso"
                )
            else:
                raise HTTPException(status_code=400, detail="Falha ao parar robô")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/restart")
    async def restart_robot(robot_path: str = Depends(get_robot_path)) -> ActionResponse:
        """
        Reinicia o robô.
        
        Args:
            robot_path: Caminho base do robô
            
        Returns:
            Resposta com status da ação
        """
        try:
            manager = RunManager(robot_path)
            flags = FlagManager(robot_path)
            
            # Criar flag de reinício
            flags.set_restart()
            
            success, pid = manager.restart()
            
            if success:
                return ActionResponse(
                    success=True,
                    message="Robô reiniciado com sucesso",
                    pid=pid
                )
            else:
                raise HTTPException(status_code=400, detail="Falha ao reiniciar robô")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/run-once")
    async def run_once(robot_path: str = Depends(get_robot_path)) -> ActionResponse:
        """
        Executa o robô uma vez (ignorando agendamento).
        
        Args:
            robot_path: Caminho base do robô
            
        Returns:
            Resposta com status da ação
        """
        try:
            # TODO: Implementar execução única na Fase 3
            # Por enquanto, apenas estrutura
            return ActionResponse(
                success=False,
                message="Execução única será implementada na Fase 3"
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    return router
