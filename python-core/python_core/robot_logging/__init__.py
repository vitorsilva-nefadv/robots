"""
Compatibilidade: python_core.robot_logging
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from robot_logging import setup_logger

__all__ = ['setup_logger']
