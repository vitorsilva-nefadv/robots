"""
Utilitários para manipulação de arquivos.
"""
import os
import json
from pathlib import Path
from typing import Optional, Dict, Any


def ensure_directory(path: str) -> Path:
    """
    Garante que um diretório existe, criando-o se necessário.
    
    Args:
        path: Caminho do diretório
        
    Returns:
        Path do diretório
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def read_json_file(file_path: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Lê um arquivo JSON, retornando um valor padrão se o arquivo não existir.
    
    Args:
        file_path: Caminho do arquivo JSON
        default: Valor padrão se o arquivo não existir
        
    Returns:
        Dicionário com os dados do JSON
    """
    if default is None:
        default = {}
    
    path = Path(file_path)
    if not path.exists():
        return default
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return default


def write_json_file(file_path: str, data: Dict[str, Any]) -> bool:
    """
    Escreve dados em um arquivo JSON.
    
    Args:
        file_path: Caminho do arquivo JSON
        data: Dados a serem escritos
        
    Returns:
        True se bem-sucedido, False caso contrário
    """
    try:
        path = Path(file_path)
        ensure_directory(path.parent)
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except (IOError, TypeError):
        return False


def file_exists(file_path: str) -> bool:
    """
    Verifica se um arquivo existe.
    
    Args:
        file_path: Caminho do arquivo
        
    Returns:
        True se o arquivo existe, False caso contrário
    """
    return Path(file_path).exists()


def delete_file(file_path: str) -> bool:
    """
    Remove um arquivo se ele existir.
    
    Args:
        file_path: Caminho do arquivo
        
    Returns:
        True se bem-sucedido, False caso contrário
    """
    try:
        path = Path(file_path)
        if path.exists():
            path.unlink()
            return True
        return False
    except IOError:
        return False
