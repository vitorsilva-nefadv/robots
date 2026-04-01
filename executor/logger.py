"""Logger simples e reutilizavel para o executor."""

import logging
import sys


def get_logger(name: str = "executor") -> logging.Logger:
    """Retorna logger padronizado para saida no console."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    return logger

