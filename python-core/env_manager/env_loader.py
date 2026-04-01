"""
Gerenciador de variáveis de ambiente (.env).
Carrega variáveis do arquivo .env do robô.
"""
import os
from pathlib import Path
from typing import Optional, Dict
from dotenv import load_dotenv


class EnvLoader:
    """
    Carrega e gerencia variáveis de ambiente de um robô.
    """
    
    def __init__(self, robot_path: str):
        """
        Inicializa o carregador de .env.
        
        Args:
            robot_path: Caminho base do robô (ex: robots/nb-reports)
        """
        self.robot_path = Path(robot_path)
        self.env_file = self.robot_path / '.env'
        self._env_vars: Dict[str, str] = {}
        self._load()
    
    def _load(self):
        """Carrega o arquivo .env se existir."""
        if self.env_file.exists():
            load_dotenv(self.env_file, override=True)
            # Carregar todas as variáveis em um dicionário
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        self._env_vars[key.strip()] = value.strip()
    
    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Obtém uma variável de ambiente.
        
        Args:
            key: Nome da variável
            default: Valor padrão se não encontrada
            
        Returns:
            Valor da variável ou default
        """
        # Primeiro tenta do arquivo .env carregado
        if key in self._env_vars:
            return self._env_vars[key]
        # Depois tenta do ambiente do sistema
        return os.getenv(key, default)
    
    def get_int(self, key: str, default: int = 0) -> int:
        """
        Obtém uma variável de ambiente como inteiro.
        
        Args:
            key: Nome da variável
            default: Valor padrão se não encontrada ou inválida
            
        Returns:
            Valor inteiro
        """
        value = self.get(key)
        if value is None:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            return default
    
    def get_bool(self, key: str, default: bool = False) -> bool:
        """
        Obtém uma variável de ambiente como booleano.
        
        Args:
            key: Nome da variável
            default: Valor padrão se não encontrada
            
        Returns:
            Valor booleano
        """
        value = self.get(key)
        if value is None:
            return default
        return value.lower() in ('true', '1', 'yes', 'on')
    
    def get_all(self) -> Dict[str, str]:
        """
        Retorna todas as variáveis de ambiente carregadas.
        
        Returns:
            Dicionário com todas as variáveis
        """
        return self._env_vars.copy()
    
    def validate_required(self, required_keys: list) -> tuple[bool, list]:
        """
        Valida se todas as chaves obrigatórias estão presentes.
        
        Args:
            required_keys: Lista de chaves obrigatórias
            
        Returns:
            Tupla (is_valid, missing_keys)
        """
        missing = [key for key in required_keys if not self.get(key)]
        return len(missing) == 0, missing
