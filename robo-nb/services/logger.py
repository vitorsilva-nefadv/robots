from pathlib import Path
from python_core.robot_logging.setup_logger import get_logger

# Usar o caminho absoluto do robô (onde está o .env)
robot_path = str(Path(__file__).parent.parent.absolute())
logger = get_logger(robot_path)


def log_info(msg):
    logger.info(msg)


def log_error(msg):
    logger.error(msg)


def warning_to_log():
    logger.warning("Warning capturado.")