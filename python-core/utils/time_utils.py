"""
Utilitários para manipulação de tempo e datas.
"""
from datetime import datetime, time, timedelta
from typing import Optional, Tuple
import pytz


def get_current_datetime(timezone: str = 'America/Sao_Paulo') -> datetime:
    """
    Retorna a data/hora atual no timezone especificado.
    
    Args:
        timezone: Nome do timezone (padrão: America/Sao_Paulo)
        
    Returns:
        datetime no timezone especificado
    """
    tz = pytz.timezone(timezone)
    return datetime.now(tz)


def parse_time(time_str: str) -> Optional[time]:
    """
    Converte uma string de tempo (HH:MM ou HH:MM:SS) em objeto time.
    
    Args:
        time_str: String no formato HH:MM ou HH:MM:SS
        
    Returns:
        Objeto time ou None se inválido
    """
    try:
        if len(time_str) == 5:  # HH:MM
            return datetime.strptime(time_str, '%H:%M').time()
        elif len(time_str) == 8:  # HH:MM:SS
            return datetime.strptime(time_str, '%H:%M:%S').time()
        return None
    except (ValueError, AttributeError):
        return None


def time_in_range(start: time, end: time, check: Optional[time] = None) -> bool:
    """
    Verifica se um horário está dentro de um intervalo.
    Lida com intervalos que cruzam a meia-noite.
    
    Args:
        start: Horário de início
        end: Horário de fim
        check: Horário a verificar (padrão: hora atual)
        
    Returns:
        True se o horário está no intervalo
    """
    if check is None:
        check = datetime.now().time()
    
    if start <= end:
        return start <= check <= end
    else:  # Intervalo cruza meia-noite
        return check >= start or check <= end


def get_day_name(day_number: int) -> str:
    """
    Retorna o nome do dia da semana em inglês (lowercase).
    
    Args:
        day_number: Número do dia (0=segunda, 6=domingo)
        
    Returns:
        Nome do dia (monday, tuesday, etc.)
    """
    days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    return days[day_number % 7]


def get_current_day_name() -> str:
    """
    Retorna o nome do dia atual da semana.
    
    Returns:
        Nome do dia (monday, tuesday, etc.)
    """
    # datetime.weekday() retorna 0=segunda, 6=domingo
    return get_day_name(datetime.now().weekday())


def format_datetime(dt: datetime, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
    """
    Formata um datetime para string.
    
    Args:
        dt: Objeto datetime
        format_str: Formato desejado
        
    Returns:
        String formatada
    """
    return dt.strftime(format_str)


def parse_datetime(dt_str: str, format_str: str = '%Y-%m-%d %H:%M:%S') -> Optional[datetime]:
    """
    Converte uma string em datetime.
    
    Args:
        dt_str: String de data/hora
        format_str: Formato esperado
        
    Returns:
        Objeto datetime ou None se inválido
    """
    try:
        return datetime.strptime(dt_str, format_str)
    except (ValueError, AttributeError):
        return None
