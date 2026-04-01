"""
Validação das regras de agendamento vindas do Laravel.
"""
from typing import Dict, List, Optional, Tuple
from datetime import time
from utils.time_utils import parse_time, get_day_name


class ScheduleRules:
    """
    Representa e valida regras de agendamento de um robô.
    """
    
    def __init__(self, schedule_data: Dict):
        """
        Inicializa as regras de agendamento.
        
        Args:
            schedule_data: Dicionário com dados do schedule do Laravel
        """
        self.days = schedule_data.get('days', {})
        self.start_time = self._parse_time(schedule_data.get('start_time'))
        self.end_time = self._parse_time(schedule_data.get('end_time'))
        self.execution_mode = schedule_data.get('execution_mode', 'single')
        self.execution_time = self._parse_time(schedule_data.get('execution_time'))
        self.executions_per_window = schedule_data.get('executions_per_window')
        self.interval_between_executions = schedule_data.get('interval_between_executions')
        self.loop_delay = schedule_data.get('loop_delay')
        self.active = schedule_data.get('active', False)
    
    def _parse_time(self, time_value: Optional[str]) -> Optional[time]:
        """
        Converte string de tempo em objeto time.
        
        Args:
            time_value: String de tempo ou objeto time
            
        Returns:
            Objeto time ou None
        """
        if time_value is None:
            return None
        if isinstance(time_value, time):
            return time_value
        if isinstance(time_value, str):
            return parse_time(time_value)
        return None
    
    def is_active(self) -> bool:
        """
        Verifica se o agendamento está ativo.
        
        Returns:
            True se ativo
        """
        return self.active
    
    def is_day_enabled(self, day_name: str) -> bool:
        """
        Verifica se um dia da semana está habilitado.
        
        Args:
            day_name: Nome do dia (monday, tuesday, etc.)
            
        Returns:
            True se o dia está habilitado
        """
        return self.days.get(day_name, False)
    
    def validate(self) -> Tuple[bool, Optional[str]]:
        """
        Valida as regras de agendamento.
        
        Returns:
            Tupla (is_valid, error_message)
        """
        if not self.active:
            return True, None
        
        # Validar dias
        if not self.days or not any(self.days.values()):
            return False, "Nenhum dia da semana está habilitado"
        
        # Validar janela de tempo
        if self.start_time is None or self.end_time is None:
            return False, "start_time e end_time são obrigatórios"
        
        # Validar modo de execução
        if self.execution_mode == 'single':
            if self.execution_time is None:
                return False, "execution_time é obrigatório para modo single"
            if not (self.start_time <= self.execution_time <= self.end_time):
                return False, "execution_time deve estar dentro da janela de tempo"
        
        elif self.execution_mode == 'multiple':
            if self.executions_per_window is None or self.executions_per_window < 1:
                return False, "executions_per_window deve ser >= 1"
            if self.interval_between_executions is None or self.interval_between_executions < 1:
                return False, "interval_between_executions deve ser >= 1 (minutos)"
        
        elif self.execution_mode == 'continuous':
            if self.loop_delay is None or self.loop_delay < 1:
                return False, "loop_delay deve ser >= 1 (segundos)"
        
        else:
            return False, f"Modo de execução inválido: {self.execution_mode}"
        
        return True, None
    
    def get_enabled_days(self) -> List[str]:
        """
        Retorna lista de dias habilitados.
        
        Returns:
            Lista de nomes de dias
        """
        return [day for day, enabled in self.days.items() if enabled]
    
    def to_dict(self) -> Dict:
        """
        Converte as regras para dicionário.
        
        Returns:
            Dicionário com as regras
        """
        return {
            'days': self.days,
            'start_time': self.start_time.strftime('%H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M:%S') if self.end_time else None,
            'execution_mode': self.execution_mode,
            'execution_time': self.execution_time.strftime('%H:%M:%S') if self.execution_time else None,
            'executions_per_window': self.executions_per_window,
            'interval_between_executions': self.interval_between_executions,
            'loop_delay': self.loop_delay,
            'active': self.active
        }
