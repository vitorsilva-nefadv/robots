"""
Compatibilidade: python_core.env_manager
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from env_manager import env_loader, env_writer

__all__ = ['env_loader', 'env_writer']
