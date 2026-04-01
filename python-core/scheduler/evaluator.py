"""
Avaliador de regras de agendamento.
Decide se um robô deve ser executado baseado nas regras do Laravel.
"""
from datetime import datetime, time, timedelta
from typing import Optional, Tuple, List
from .rules import ScheduleRules
from utils.time_utils import get_current_datetime, get_current_day_name, time_in_range, parse_time


class ScheduleEvaluator:
    """
    Avalia se um robô deve ser executado baseado nas regras de agendamento.
    """
    
    def __init__(self, schedule_rules: ScheduleRules):
        """
        Inicializa o avaliador.
        
        Args:
            schedule_rules: Regras de agendamento
        """
        self.rules = schedule_rules
    
    def should_execute(self, current_time: Optional[datetime] = None) -> Tuple[bool, Optional[str]]:
        """
        Avalia se o robô deve ser executado no momento atual.
        
        Args:
            current_time: Data/hora a avaliar (padrão: agora)
            
        Returns:
            Tupla (should_execute, reason)
        """
        if not self.rules.is_active():
            return False, "Agendamento inativo"
        
        # Validar regras
        is_valid, error = self.rules.validate()
        if not is_valid:
            return False, f"Regras inválidas: {error}"
        
        if current_time is None:
            current_time = get_current_datetime()
        
        current_day = get_current_day_name()
        current_time_obj = current_time.time()
        
        # Verificar se o dia está habilitado
        if not self.rules.is_day_enabled(current_day):
            return False, f"Dia {current_day} não está habilitado"
        
        # Verificar se está dentro da janela de tempo
        if not time_in_range(self.rules.start_time, self.rules.end_time, current_time_obj):
            return False, "Fora da janela de tempo"
        
        # Avaliar baseado no modo de execução
        if self.rules.execution_mode == 'single':
            return self._evaluate_single(current_time_obj)
        elif self.rules.execution_mode == 'multiple':
            return self._evaluate_multiple(current_time_obj)
        elif self.rules.execution_mode == 'continuous':
            return self._evaluate_continuous(current_time_obj)
        
        return False, "Modo de execução desconhecido"
    
    def _evaluate_single(self, current_time: time) -> Tuple[bool, Optional[str]]:
        """
        Avalia execução única.
        
        Args:
            current_time: Horário atual
            
        Returns:
            Tupla (should_execute, reason)
        """
        if self.rules.execution_time is None:
            return False, "execution_time não definido"
        
        # Tolerância de 1 minuto
        tolerance = timedelta(minutes=1)
        exec_time = datetime.combine(datetime.today(), self.rules.execution_time)
        current_dt = datetime.combine(datetime.today(), current_time)
        
        diff = abs((current_dt - exec_time).total_seconds())
        
        if diff <= tolerance.total_seconds():
            return True, "Horário de execução única atingido"
        
        return False, f"Horário de execução ({self.rules.execution_time.strftime('%H:%M')}) não atingido"
    
    def _evaluate_multiple(self, current_time: time) -> Tuple[bool, Optional[str]]:
        """
        Avalia execuções múltiplas.
        Por enquanto, retorna True se estiver na janela (implementação completa na Fase 3).
        
        Args:
            current_time: Horário atual
            
        Returns:
            Tupla (should_execute, reason)
        """
        # TODO: Implementar lógica completa de múltiplas execuções na Fase 3
        # Por enquanto, apenas verifica se está na janela
        return True, "Modo múltiplo: dentro da janela de tempo"
    
    def _evaluate_continuous(self, current_time: time) -> Tuple[bool, Optional[str]]:
        """
        Avalia execução contínua.
        Por enquanto, retorna True se estiver na janela (implementação completa na Fase 3).
        
        Args:
            current_time: Horário atual
            
        Returns:
            Tupla (should_execute, reason)
        """
        # TODO: Implementar lógica completa de execução contínua na Fase 3
        # Por enquanto, apenas verifica se está na janela
        return True, "Modo contínuo: dentro da janela de tempo"
    
    def get_next_execution_time(self) -> Optional[datetime]:
        """
        Calcula o próximo horário de execução.
        
        Returns:
            Próximo datetime de execução ou None
        """
        if not self.rules.is_active():
            return None
        
        now = get_current_datetime()
        current_day = get_current_day_name()
        
        # Se modo single, retornar horário de hoje (se ainda não passou) ou amanhã
        if self.rules.execution_mode == 'single' and self.rules.execution_time:
            exec_dt = datetime.combine(now.date(), self.rules.execution_time)
            if exec_dt > now:
                return exec_dt
            # Próximo dia habilitado
            return self._get_next_enabled_day(now, self.rules.execution_time)
        
        # Para outros modos, retornar início da janela de hoje ou próximo dia
        if self.rules.start_time:
            start_dt = datetime.combine(now.date(), self.rules.start_time)
            if start_dt > now:
                return start_dt
            return self._get_next_enabled_day(now, self.rules.start_time)
        
        return None
    
    def _get_next_enabled_day(self, from_date: datetime, at_time: time) -> Optional[datetime]:
        """
        Encontra o próximo dia habilitado a partir de uma data.
        
        Args:
            from_date: Data de partida
            at_time: Horário desejado
            
        Returns:
            Próximo datetime ou None
        """
        enabled_days = self.rules.get_enabled_days()
        if not enabled_days:
            return None
        
        # Mapear nomes de dias para números
        day_map = {
            'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
            'friday': 4, 'saturday': 5, 'sunday': 6
        }
        
        enabled_numbers = [day_map[day] for day in enabled_days if day in day_map]
        if not enabled_numbers:
            return None
        
        # Procurar nos próximos 7 dias
        for i in range(1, 8):
            next_date = from_date + timedelta(days=i)
            if next_date.weekday() in enabled_numbers:
                return datetime.combine(next_date.date(), at_time)
        
        return None
