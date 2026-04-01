"""
Gerenciador de escrita de variáveis de ambiente (.env).
Permite atualização controlada do arquivo .env.
"""
from pathlib import Path
from typing import Dict, Optional
from .env_loader import EnvLoader


class EnvWriter:
    """
    Gerencia a escrita de variáveis de ambiente em arquivo .env.
    """
    
    def __init__(self, robot_path: str):
        """
        Inicializa o escritor de .env.
        
        Args:
            robot_path: Caminho base do robô (ex: robots/nb-reports)
        """
        self.robot_path = Path(robot_path)
        self.env_file = self.robot_path / '.env'
        self.loader = EnvLoader(robot_path)
    
    def update(self, updates: Dict[str, str]) -> bool:
        """
        Atualiza variáveis de ambiente no arquivo .env.
        Preserva comentários e formatação existente.
        
        Args:
            updates: Dicionário com chave=valor a atualizar
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        try:
            # Ler arquivo existente
            lines = []
            existing_vars = {}
            
            if self.env_file.exists():
                with open(self.env_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                # Identificar variáveis existentes
                for i, line in enumerate(lines):
                    line_stripped = line.strip()
                    if line_stripped and not line_stripped.startswith('#') and '=' in line_stripped:
                        key = line_stripped.split('=', 1)[0].strip()
                        existing_vars[key] = i
            
            # Atualizar ou adicionar variáveis
            for key, value in updates.items():
                if key in existing_vars:
                    # Atualizar linha existente
                    idx = existing_vars[key]
                    lines[idx] = f"{key}={value}\n"
                else:
                    # Adicionar nova variável
                    lines.append(f"{key}={value}\n")
            
            # Escrever arquivo
            with open(self.env_file, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            
            # Recarregar
            self.loader._load()
            
            return True
        except (IOError, OSError):
            return False
    
    def set(self, key: str, value: str) -> bool:
        """
        Define uma única variável de ambiente.
        
        Args:
            key: Nome da variável
            value: Valor da variável
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        return self.update({key: value})
    
    def remove(self, key: str) -> bool:
        """
        Remove uma variável de ambiente do arquivo .env.
        
        Args:
            key: Nome da variável a remover
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        try:
            if not self.env_file.exists():
                return False
            
            lines = []
            removed = False
            
            with open(self.env_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line_stripped = line.strip()
                    if line_stripped and not line_stripped.startswith('#') and '=' in line_stripped:
                        if line_stripped.split('=', 1)[0].strip() == key:
                            removed = True
                            continue
                    lines.append(line)
            
            if removed:
                with open(self.env_file, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                self.loader._load()
            
            return removed
        except (IOError, OSError):
            return False
