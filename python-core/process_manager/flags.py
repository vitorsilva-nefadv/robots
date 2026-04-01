"""
Sistema de controle por flags (stop.flag, restart.flag, run.flag).
Cada robô verifica essas flags para controlar sua execução.
"""
from pathlib import Path
from typing import Optional
from datetime import datetime
from utils.file_utils import file_exists, delete_file


class FlagManager:
    """
    Gerencia flags de controle de execução do robô.
    """
    
    def __init__(self, robot_path: str):
        """
        Inicializa o gerenciador de flags.
        
        Args:
            robot_path: Caminho base do robô (ex: robots/nb-reports)
        """
        self.robot_path = Path(robot_path)
        self.stop_flag = self.robot_path / 'stop.flag'
        self.restart_flag = self.robot_path / 'restart.flag'
        self.run_flag = self.robot_path / 'run.flag'
    
    def check_stop(self) -> bool:
        """
        Verifica se a flag de parada está ativa.
        
        Returns:
            True se stop.flag existe
        """
        return file_exists(str(self.stop_flag))
    
    def check_restart(self) -> bool:
        """
        Verifica se a flag de reinício está ativa.
        
        Returns:
            True se restart.flag existe
        """
        return file_exists(str(self.restart_flag))
    
    def check_run(self) -> bool:
        """
        Verifica se a flag de execução está ativa.
        
        Returns:
            True se run.flag existe
        """
        return file_exists(str(self.run_flag))
    
    def set_stop(self) -> bool:
        """
        Cria a flag de parada.
        
        Returns:
            True se bem-sucedido
        """
        try:
            self.stop_flag.touch()
            return True
        except (IOError, OSError):
            return False
    
    def set_restart(self) -> bool:
        """
        Cria a flag de reinício.
        
        Returns:
            True se bem-sucedido
        """
        try:
            self.restart_flag.touch()
            return True
        except (IOError, OSError):
            return False
    
    def set_run(self) -> bool:
        """
        Cria a flag de execução.
        
        Returns:
            True se bem-sucedido
        """
        try:
            self.run_flag.touch()
            return True
        except (IOError, OSError):
            return False
    
    def clear_stop(self) -> bool:
        """
        Remove a flag de parada.
        
        Returns:
            True se bem-sucedido
        """
        return delete_file(str(self.stop_flag))
    
    def clear_restart(self) -> bool:
        """
        Remove a flag de reinício.
        
        Returns:
            True se bem-sucedido
        """
        return delete_file(str(self.restart_flag))
    
    def clear_run(self) -> bool:
        """
        Remove a flag de execução.
        
        Returns:
            True se bem-sucedido
        """
        return delete_file(str(self.run_flag))
    
    def clear_all(self) -> bool:
        """
        Remove todas as flags.
        
        Returns:
            True se bem-sucedido
        """
        result = True
        result &= self.clear_stop()
        result &= self.clear_restart()
        result &= self.clear_run()
        return result
    
    def get_status(self) -> dict:
        """
        Retorna o status de todas as flags.
        
        Returns:
            Dicionário com status de cada flag
        """
        return {
            'stop': self.check_stop(),
            'restart': self.check_restart(),
            'run': self.check_run()
        }
