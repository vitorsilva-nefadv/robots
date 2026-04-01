"""
Simulador de cron para execução de robôs.
Gerencia execução única, múltipla e contínua baseado nas regras.
"""
from datetime import datetime, timedelta
from typing import Optional, Callable
from .rules import ScheduleRules
from .evaluator import ScheduleEvaluator
from utils.time_utils import get_current_datetime


class CronSimulator:
    """
    Simula execução de cron baseado nas regras de agendamento.
    Por enquanto, apenas estrutura. Implementação completa na Fase 3.
    """
    
    def __init__(self, schedule_rules: ScheduleRules, execute_callback: Callable):
        """
        Inicializa o simulador de cron.
        
        Args:
            schedule_rules: Regras de agendamento
            execute_callback: Função a ser chamada quando executar o robô
        """
        self.rules = schedule_rules
        self.evaluator = ScheduleEvaluator(schedule_rules)
        self.execute_callback = execute_callback
        self._running = False
        self._last_execution: Optional[datetime] = None
    
    def start(self):
        """
        Inicia o simulador de cron.
        Por enquanto, apenas marca como iniciado.
        """
        # TODO: Implementar na Fase 3
        self._running = True
    
    def stop(self):
        """
        Para o simulador de cron.
        """
        self._running = False
    
    def is_running(self) -> bool:
        """
        Verifica se o simulador está rodando.
        
        Returns:
            True se está rodando
        """
        return self._running
    
    def should_execute_now(self) -> bool:
        """
        Verifica se deve executar agora.
        
        Returns:
            True se deve executar
        """
        should, _ = self.evaluator.should_execute()
        return should
    
    def get_next_execution(self) -> Optional[datetime]:
        """
        Retorna o próximo horário de execução.
        
        Returns:
            Próximo datetime de execução
        """
        return self.evaluator.get_next_execution_time()
    
    def execute_once(self) -> bool:
        """
        Executa o robô uma vez (ignorando regras de agendamento).
        
        Returns:
            True se executado com sucesso
        """
        try:
            self.execute_callback()
            self._last_execution = get_current_datetime()
            return True
        except Exception:
            return False
    
    def get_last_execution(self) -> Optional[datetime]:
        """
        Retorna a data/hora da última execução.
        
        Returns:
            Última execução ou None
        """
        return self._last_execution
