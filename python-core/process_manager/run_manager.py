"""
Gerenciador de processos locais do robô.
Gerencia início, parada e monitoramento de processos Python.
"""
import subprocess
import os
import signal
import psutil
from pathlib import Path
from typing import Optional, Dict
from datetime import datetime
from utils.file_utils import read_json_file, write_json_file
from .flags import FlagManager


class RunManager:
    """
    Gerencia a execução local de processos do robô.
    """
    
    def __init__(self, robot_path: str):
        """
        Inicializa o gerenciador de processos.
        
        Args:
            robot_path: Caminho base do robô (ex: robots/nb-reports)
        """
        self.robot_path = Path(robot_path)
        self.pid_file = self.robot_path / 'process.pid'
        self.status_file = self.robot_path / 'status.json'
        self.flags = FlagManager(robot_path)
    
    def start(self, main_script: str = 'main.py', python_exec: str = 'python') -> tuple[bool, Optional[int]]:
        """
        Inicia o processo do robô.
        
        Args:
            main_script: Nome do script principal (padrão: main.py)
            python_exec: Executável Python (padrão: python)
            
        Returns:
            Tupla (success, pid)
        """
        # Verificar se já está rodando
        if self.is_running():
            return False, None
        
        try:
            main_path = self.robot_path / main_script
            if not main_path.exists():
                return False, None
            
            # Limpar flags antigas
            self.flags.clear_all()
            
            # Iniciar processo
            process = subprocess.Popen(
                [python_exec, str(main_path)],
                cwd=str(self.robot_path),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )
            
            pid = process.pid
            
            # Salvar PID
            with open(self.pid_file, 'w') as f:
                f.write(str(pid))
            
            # Atualizar status
            self._update_status(running=True, pid=pid)
            
            return True, pid
        except (OSError, subprocess.SubprocessError):
            return False, None
    
    def stop(self, force: bool = False) -> bool:
        """
        Para o processo do robô.
        
        Args:
            force: Se True, força a parada (kill)
            
        Returns:
            True se bem-sucedido
        """
        pid = self.get_pid()
        
        # Se não há PID, verificar se status indica que está rodando
        if not pid:
            # Se não há PID mas status diz que está rodando, limpar status
            status = self.get_status()
            if status.get('running', False):
                self._cleanup()
                self._update_status(running=False, pid=None)
                return True
            return False
        
        try:
            # Verificar se processo realmente está rodando
            if not self.is_running():
                self._cleanup()
                self._update_status(running=False, pid=None)
                return True
            
            process = psutil.Process(pid)
            
            # Tentar parar o processo
            if force:
                process.kill()
            else:
                process.terminate()
            
            # Aguardar processo terminar
            try:
                process.wait(timeout=5)
            except psutil.TimeoutExpired:
                # Se timeout e não estava forçado, tentar kill
                if not force:
                    try:
                        process.kill()
                        process.wait(timeout=2)
                    except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                        pass
                else:
                    # Já tentou kill, mas ainda não parou - pode ser zombie
                    pass
            
            # Verificar se realmente parou
            try:
                if process.is_running():
                    # Ainda está rodando, tentar kill novamente
                    if not force:
                        process.kill()
                        process.wait(timeout=2)
            except psutil.NoSuchProcess:
                # Processo já não existe - sucesso
                pass
            
            self._cleanup()
            self._update_status(running=False, pid=None)
            
            return True
        except psutil.NoSuchProcess:
            # Processo não existe mais - limpar e considerar sucesso
            self._cleanup()
            self._update_status(running=False, pid=None)
            return True
        except (psutil.AccessDenied, OSError) as e:
            # Erro de permissão ou sistema - tentar limpar mesmo assim
            self._cleanup()
            self._update_status(running=False, pid=None)
            # Retornar False apenas se realmente não conseguiu parar
            return False
    
    def restart(self) -> tuple[bool, Optional[int]]:
        """
        Reinicia o processo do robô.
        
        Returns:
            Tupla (success, pid)
        """
        self.stop()
        return self.start()
    
    def get_pid(self) -> Optional[int]:
        """
        Obtém o PID do processo em execução.
        
        Returns:
            PID ou None
        """
        if not self.pid_file.exists():
            return None
        
        try:
            with open(self.pid_file, 'r') as f:
                pid_str = f.read().strip()
                return int(pid_str) if pid_str else None
        except (ValueError, IOError):
            return None
    
    def is_running(self) -> bool:
        """
        Verifica se o processo está rodando.
        
        Returns:
            True se o processo está ativo
        """
        pid = self.get_pid()
        if not pid:
            return False
        
        try:
            process = psutil.Process(pid)
            return process.is_running()
        except psutil.NoSuchProcess:
            return False
    
    def _cleanup(self):
        """Limpa arquivos de controle (PID, flags)."""
        if self.pid_file.exists():
            try:
                self.pid_file.unlink()
            except OSError:
                pass
    
    def _update_status(self, running: bool, pid: Optional[int] = None, last_error: Optional[str] = None):
        """
        Atualiza o arquivo status.json.
        
        Args:
            running: Se o processo está rodando
            pid: PID do processo
            last_error: Última mensagem de erro
        """
        status = read_json_file(str(self.status_file), {})
        status['running'] = running
        status['pid'] = pid
        status['updated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if last_error:
            status['last_error'] = last_error
        
        if running and pid:
            status['last_execution'] = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        write_json_file(str(self.status_file), status)
    
    def get_status(self) -> Dict:
        """
        Retorna o status completo do robô.
        
        Returns:
            Dicionário com status
        """
        status = read_json_file(str(self.status_file), {
            'running': False,
            'pid': None,
            'last_execution': None,
            'last_error': None,
            'updated_at': None
        })
        
        # Atualizar status real
        status['running'] = self.is_running()
        status['pid'] = self.get_pid() if status['running'] else None
        
        return status
