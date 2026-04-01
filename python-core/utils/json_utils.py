"""
Utilitários para manipulação de JSON.
"""
import json
from typing import Any, Dict, List, Optional


def safe_json_loads(json_str: str, default: Any = None) -> Any:
    """
    Tenta fazer parse de uma string JSON, retornando um valor padrão em caso de erro.
    
    Args:
        json_str: String JSON
        default: Valor padrão em caso de erro
        
    Returns:
        Objeto Python ou valor padrão
    """
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default


def safe_json_dumps(obj: Any, indent: int = 2, ensure_ascii: bool = False) -> str:
    """
    Converte um objeto Python para JSON string, retornando string vazia em caso de erro.
    
    Args:
        obj: Objeto a ser serializado
        indent: Indentação do JSON
        ensure_ascii: Se True, escapa caracteres não-ASCII
        
    Returns:
        String JSON ou string vazia em caso de erro
    """
    try:
        return json.dumps(obj, indent=indent, ensure_ascii=ensure_ascii)
    except (TypeError, ValueError):
        return ""


def merge_json(default: Dict, override: Dict) -> Dict:
    """
    Mescla dois dicionários JSON, com override tendo prioridade.
    
    Args:
        default: Dicionário padrão
        override: Dicionário com valores a sobrescrever
        
    Returns:
        Dicionário mesclado
    """
    result = default.copy()
    result.update(override)
    return result


def validate_json_structure(data: Dict, required_keys: List[str]) -> Tuple[bool, Optional[str]]:
    """
    Valida se um dicionário contém todas as chaves necessárias.
    
    Args:
        data: Dicionário a validar
        required_keys: Lista de chaves obrigatórias
        
    Returns:
        Tupla (is_valid, error_message)
    """
    missing_keys = [key for key in required_keys if key not in data]
    if missing_keys:
        return False, f"Chaves faltando: {', '.join(missing_keys)}"
    return True, None
