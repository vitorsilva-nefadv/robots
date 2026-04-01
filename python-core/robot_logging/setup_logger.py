"""
Sistema de logging padronizado para todos os robos.
"""

import logging as std_logging
import sys
from pathlib import Path

EMOJI_REPLACEMENTS = {
    "💾": "[CHECKPOINT]",
    "🆕": "[NOVO]",
    "🔐": "[LOGIN]",
    "🔒": "[SESSAO]",
    "✅": "[OK]",
    "🔁": "[RETOMADA]",
    "🧾": "[RELATORIO]",
    "🆔": "[ID]",
    "⬇️": "[DOWNLOAD]",
    "⬇": "[DOWNLOAD]",
    "⚠️": "[ALERTA]",
    "⚠": "[ALERTA]",
    "🔄": "[REINICIO]",
    "📦": "[DOWNLOAD]",
    "❌": "[ERRO]",
    "↩️": "[LOGOUT]",
    "↩": "[LOGOUT]",
}


def _configure_console_stream(stream) -> None:
    if stream is None:
        return
    try:
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        # fallback silencioso quando stdout nao permite reconfigure
        pass


def _sanitize_console_text(value: str, stream) -> str:
    sanitized = value
    for src, dst in EMOJI_REPLACEMENTS.items():
        sanitized = sanitized.replace(src, dst)

    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        sanitized.encode(encoding, errors="strict")
        return sanitized
    except Exception:
        return sanitized.encode(encoding, errors="replace").decode(encoding, errors="replace")


class SafeConsoleFormatter(std_logging.Formatter):
    def __init__(self, fmt: str, datefmt: str, stream) -> None:
        super().__init__(fmt=fmt, datefmt=datefmt)
        self._stream = stream

    def format(self, record: std_logging.LogRecord) -> str:
        message = super().format(record)
        return _sanitize_console_text(message, self._stream)


class RobotLogger:
    """
    Logger padronizado para robos.
    Formato: YYYY-MM-DD HH:MM:SS [LEVEL] Mensagem
    """

    def __init__(self, robot_path: str, log_name: str = "runtime"):
        """
        Inicializa o logger para um robo.

        Args:
            robot_path: Caminho base do robo (ex: robots/nb-reports)
            log_name: Nome do log (runtime ou error)
        """
        self.robot_path = Path(robot_path)
        self.log_name = log_name
        self.log_dir = self.robot_path / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.logger = std_logging.getLogger(f"robot_{self.robot_path.name}_{log_name}")
        self.logger.setLevel(std_logging.DEBUG)

        # Evitar duplicacao de handlers
        if self.logger.handlers:
            return

        # Handler para arquivo
        log_file = self.log_dir / f"{log_name}.log"
        file_handler = std_logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(std_logging.DEBUG)

        # Handler para console (apenas ERROR e acima)
        console_stream = sys.stdout
        _configure_console_stream(console_stream)
        console_handler = std_logging.StreamHandler(console_stream)
        console_handler.setLevel(std_logging.ERROR)

        # Formato padronizado
        file_formatter = std_logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        console_formatter = SafeConsoleFormatter(
            "%(asctime)s [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            stream=console_stream,
        )

        file_handler.setFormatter(file_formatter)
        console_handler.setFormatter(console_formatter)

        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def debug(self, message: str):
        """Log de debug."""
        self.logger.debug(message)

    def info(self, message: str):
        """Log de informacao."""
        self.logger.info(message)

    def warning(self, message: str):
        """Log de aviso."""
        self.logger.warning(message)

    def error(self, message: str, exc_info: bool = False):
        """Log de erro."""
        self.logger.error(message, exc_info=exc_info)

    def exception(self, message: str):
        """Log de excecao (atalho para error com exc_info=True)."""
        self.logger.error(message, exc_info=True)

    def critical(self, message: str, exc_info: bool = False):
        """Log critico."""
        self.logger.critical(message, exc_info=exc_info)


def get_logger(robot_path: str, log_name: str = "runtime") -> RobotLogger:
    """
    Factory function para obter um logger padronizado.

    Args:
        robot_path: Caminho base do robo
        log_name: Nome do log (runtime ou error)

    Returns:
        Instancia de RobotLogger
    """
    return RobotLogger(robot_path, log_name)
