"""
Compatibilidade: python_core.process_manager
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from process_manager import flags, run_manager

__all__ = ['flags', 'run_manager']
