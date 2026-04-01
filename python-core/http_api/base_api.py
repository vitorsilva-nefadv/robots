"""
Classe base para APIs FastAPI de todos os robôs.
"""
from fastapi import FastAPI, Depends
from pathlib import Path
from typing import Optional
from .routers import status_router, logs_router, actions_router, config_router


class BaseRobotAPI:
    """
    Classe base para APIs de robôs.
    Todos os robôs herdam desta classe para ter endpoints padronizados.
    """
    
    def __init__(self, robot_path: str, robot_name: str = "Robot", port: int = 8000):
        """
        Inicializa a API do robô.
        
        Args:
            robot_path: Caminho base do robô (ex: robots/nb-reports)
            robot_name: Nome do robô para exibição
            port: Porta da API (padrão: 8000)
        """
        self.robot_path = Path(robot_path)
        self.robot_name = robot_name
        self.port = port
        self.app = FastAPI(title=f"{robot_name} API", version="1.0.0")
        
        # Criar dependência para injetar robot_path nos routers
        def get_robot_path() -> str:
            return str(self.robot_path)
        
        # Armazenar dependência para uso nos routers
        self._robot_path_dep = get_robot_path
        
        # Registrar routers passando a dependência
        self.app.include_router(
            status_router.create_router(get_robot_path)
        )
        self.app.include_router(
            logs_router.create_router(get_robot_path)
        )
        self.app.include_router(
            actions_router.create_router(get_robot_path)
        )
        self.app.include_router(
            config_router.create_router(get_robot_path)
        )
        
        # Endpoint raiz
        @self.app.get("/")
        async def root():
            return {
                "robot": self.robot_name,
                "path": str(self.robot_path),
                "status": "running"
            }
    
    def get_app(self) -> FastAPI:
        """
        Retorna a instância FastAPI.
        
        Returns:
            Aplicação FastAPI
        """
        return self.app
    
    def run(self, host: str = "0.0.0.0", port: Optional[int] = None, **kwargs):
        """
        Executa a API usando uvicorn.
        
        Args:
            host: Host para bind
            port: Porta (usa self.port se não especificado)
            **kwargs: Argumentos adicionais para uvicorn.run
        """
        import uvicorn
        uvicorn.run(
            self.app,
            host=host,
            port=port or self.port,
            **kwargs
        )
