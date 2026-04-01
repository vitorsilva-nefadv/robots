"""
Compatibilidade: python_core.robot_logging.setup_logger
Re-exporta get_logger
"""
import sys
from pathlib import Path

_core_path = Path(__file__).parent.parent.parent
if str(_core_path) not in sys.path:
    sys.path.insert(0, str(_core_path))

from robot_logging.setup_logger import get_logger, RobotLogger

__all__ = ['get_logger', 'RobotLogger']
