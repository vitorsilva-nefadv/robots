"""
Gerenciador de status JSON padrão para robôs.
"""
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict
from utils.file_utils import read_json_file, write_json_file


class StatusManager:
    """
    Gerencia o arquivo status.json de um robô.
    """
    
    def __init__(self, robot_path: str):
        """
        Inicializa o gerenciador de status.
        
        Args:
            robot_path: Caminho base do robô (ex: robots/nb-reports)
        """
        self.robot_path = Path(robot_path)
        self.status_file = self.robot_path / 'status.json'
        self._ensure_status_file()
    
    def _ensure_status_file(self):
        """Garante que o arquivo status.json existe com estrutura padrão."""
        if not self.status_file.exists():
            self.update(
                running=False,
                pid=None,
                last_execution=None,
                last_error=None
            )
    
    def update(
        self,
        running: Optional[bool] = None,
        pid: Optional[int] = None,
        last_execution: Optional[str] = None,
        last_error: Optional[str] = None,
        progress: Optional[Dict] = None
    ) -> bool:
        """
        Atualiza o status do robô.
        
        Args:
            running: Se o robô está rodando
            pid: PID do processo
            last_execution: Data/hora da última execução (string)
            last_error: Última mensagem de erro
            progress: Dicionário com informações de progresso (current_step, total_steps, step_name, percentage)
            
        Returns:
            True se bem-sucedido
        """
        status = self.get()
        
        if running is not None:
            status['running'] = running
        if pid is not None:
            status['pid'] = pid
        if last_execution is not None:
            status['last_execution'] = last_execution
        elif running and pid:  # Se está rodando, atualizar last_execution
            status['last_execution'] = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        if last_error is not None:
            status['last_error'] = last_error
        
        if progress is not None:
            status['progress'] = progress
        elif not running:  # Se parou, limpar progresso
            status['progress'] = None
        
        status['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return write_json_file(str(self.status_file), status)
    
    def get(self) -> Dict:
        """
        Retorna o status atual do robô.
        
        Returns:
            Dicionário com status
        """
        return read_json_file(str(self.status_file), {
            'running': False,
            'pid': None,
            'last_execution': None,
            'last_error': None,
            'updated_at': None,
            'progress': None
        })
    
    def set_running(self, running: bool, pid: Optional[int] = None) -> bool:
        """
        Define se o robô está rodando.
        
        Args:
            running: Se está rodando
            pid: PID do processo
            
        Returns:
            True se bem-sucedido
        """
        return self.update(running=running, pid=pid)
    
    def set_error(self, error_message: str) -> bool:
        """
        Define a última mensagem de erro.
        
        Args:
            error_message: Mensagem de erro
            
        Returns:
            True se bem-sucedido
        """
        return self.update(last_error=error_message)
    
    def clear_error(self) -> bool:
        """
        Limpa a última mensagem de erro.
        
        Returns:
            True se bem-sucedido
        """
        return self.update(last_error=None)
    
    def update_progress(
        self,
        current_step: int,
        total_steps: int,
        step_name: str,
        percentage: Optional[float] = None
    ) -> bool:
        """
        Atualiza o progresso da execução do robô.
        
        Args:
            current_step: Número da etapa atual (1-indexed)
            total_steps: Número total de etapas
            step_name: Nome da etapa atual
            percentage: Porcentagem de conclusão (opcional, calculado se None)
            
        Returns:
            True se bem-sucedido
        """
        if percentage is None:
            percentage = (current_step / total_steps) * 100 if total_steps > 0 else 0
        
        progress = {
            'current_step': current_step,
            'total_steps': total_steps,
            'step_name': step_name,
            'percentage': round(percentage, 2)
        }
        
        return self.update(progress=progress)
    
    def clear_progress(self) -> bool:
        """
        Limpa o progresso atual.
        
        Returns:
            True se bem-sucedido
        """
        return self.update(progress=None)
