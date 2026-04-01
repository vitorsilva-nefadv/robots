"""
Router para endpoints de configuração do robô.
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Dict, Optional, Callable
from env_manager.env_writer import EnvWriter
from env_manager.env_loader import EnvLoader


def create_router(get_robot_path: Callable[[], str]) -> APIRouter:
    """
    Cria o router de configuração.
    
    Args:
        get_robot_path: Função que retorna o caminho do robô
        
    Returns:
        Router configurado
    """
    router = APIRouter(prefix="/config", tags=["config"])
    
    class ConfigUpdate(BaseModel):
        key: str
        value: str
    
    class ConfigUpdateResponse(BaseModel):
        success: bool
        message: str
    
    @router.post("/update")
    async def update_config(
        config: ConfigUpdate,
        robot_path: str = Depends(get_robot_path)
    ) -> ConfigUpdateResponse:
        """
        Atualiza uma variável de configuração do robô.
        
        Args:
            robot_path: Caminho base do robô (passado via dependência)
            config: Dados da configuração a atualizar
            
        Returns:
            Resposta com status da atualização
        """
        try:
            writer = EnvWriter(robot_path)
            success = writer.set(config.key, config.value)
            
            if success:
                return ConfigUpdateResponse(
                    success=True,
                    message=f"Configuração {config.key} atualizada com sucesso"
                )
            else:
                raise HTTPException(status_code=400, detail="Falha ao atualizar configuração")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.get("")
    async def get_config(
        robot_path: str = Depends(get_robot_path),
        key: Optional[str] = None
    ) -> Dict:
        """
        Retorna as configurações do robô.
        
        Args:
            robot_path: Caminho base do robô
            key: Chave específica a retornar (None para todas)
            
        Returns:
            Dicionário com configurações
        """
        try:
            loader = EnvLoader(robot_path)
            
            if key:
                value = loader.get(key)
                return {key: value}
            else:
                return loader.get_all()
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    return router
