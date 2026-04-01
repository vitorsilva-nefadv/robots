import sys
from pathlib import Path

# CRÍTICO: carregar logging padrão antes de manipular o sys.path
import logging as _ensure_std_logging

_std_logging_module = _ensure_std_logging
_std_logging_file = _ensure_std_logging.__file__

_current_file = Path(__file__).resolve()
_robots_dir = _current_file.parent.parent  # robots/
core_path = _robots_dir / "python-core"
core_path_abs = core_path.resolve()

if str(core_path_abs) not in sys.path:
    sys.path.insert(0, str(core_path_abs))

import logging as _check_logging

if _check_logging.__file__ != _std_logging_file:
    if "logging" in sys.modules:
        del sys.modules["logging"]
    sys.modules["logging"] = _std_logging_module

from config import ROBOT_NAME
from python_core.env_manager.env_loader import load_env
from python_core.process_manager.flags import check_stop_flag
from python_core.robot_logging.setup_logger import get_logger
from python_core.status_manager import StatusManager, update_status

from services.database import execute_query
from services.file_generator import generate_file

robot_path = str(_current_file.parent.resolve())
logger = get_logger(robot_path)
status_manager = StatusManager(robot_path)

TOTAL_STEPS = 4

# Helper de progresso para o executor central.
# Silencioso quando executado fora do executor (variaveis de ambiente ausentes).
try:
    from executor.progress import RobotProgressReporter as _RPR
    _reporter = _RPR.from_env()
except ImportError:
    class _FallbackReporter:  # type: ignore[no-redef]
        active = False
        def update(self, **kw): pass
        def done(self, msg=""): pass
        def fail(self, error=""): pass
    _reporter = _FallbackReporter()


def run_once():
    """
    Executa uma vez a consulta demandada pelo robô CobCloud R2.
    """
    try:
        status_manager.update_progress(1, TOTAL_STEPS, "Carregando variáveis de ambiente...")
        _reporter.update(percent=10, phase="init", message="Carregando variaveis de ambiente...")
        logger.info("Carregando variáveis de ambiente...")
        load_env(robot_path)
        logger.info("Variáveis de ambiente carregadas.")

        from config import FINAL_DIR, OUTPUT_FORMAT, OUTPUT_NAME

        FINAL_DIR.mkdir(parents=True, exist_ok=True)
    except Exception as error:
        logger.exception(f"Erro ao carregar o .env: {error}")
        status_manager.clear_progress()
        _reporter.fail(str(error))
        raise

    logger.info(f"Iniciando execução do robô: {ROBOT_NAME}")

    try:
        logger.debug("Verificando flag de STOP antes de executar a consulta...")
        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Encerrando antes de iniciar.")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            return

        status_manager.update_progress(2, TOTAL_STEPS, "Executando consulta SQL...")
        _reporter.update(percent=35, phase="sql", message="Executando consulta SQL no banco...")
        logger.info("Executando a consulta de colaboradores ativos...")
        df = execute_query()
        logger.info(f"Consulta concluída. {len(df)} colaboradores ativos retornados.")

        if check_stop_flag(robot_path):
            logger.info("STOP solicitado durante execução. Encerrando após flag.")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            return

        status_manager.update_progress(3, TOTAL_STEPS, f"Gerando arquivo {OUTPUT_FORMAT.upper()}...")
        _reporter.update(percent=70, phase="file-gen", message=f"Gerando arquivo {OUTPUT_FORMAT.upper()}...")
        logger.info("Gerando arquivo de saída...")
        output_path = generate_file(df, OUTPUT_FORMAT, FINAL_DIR, OUTPUT_NAME)
        logger.info(f"Arquivo gerado com sucesso: {output_path}")

        status_manager.update_progress(4, TOTAL_STEPS, "Finalizando execução...")
        _reporter.update(percent=95, phase="finalizando", message="Finalizando execucao...")
        logger.info("Robô CobCloud R2 finalizado com sucesso.")
        status_manager.clear_progress()
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=True)
        _reporter.done("Concluido com sucesso.")

    except KeyboardInterrupt:
        logger.warning("Execução interrompida manualmente (Ctrl+C).")
        status_manager.clear_progress()
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error="Interrompido pelo usuário (KeyboardInterrupt)")
        return

    except Exception as error:
        logger.exception(f"Erro durante a execução do robô: {error}")
        status_manager.clear_progress()
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error=str(error))
        _reporter.fail(str(error))
        raise


if __name__ == "__main__":
    import logging

    # Configurar logging para também mostrar INFO no console quando executado diretamente
    if hasattr(logger, "logger"):
        console_handler_exists = False
        for handler in logger.logger.handlers:
            if isinstance(handler, logging.StreamHandler):
                if hasattr(handler, "stream") and handler.stream in (sys.stdout, sys.stderr):
                    handler.setLevel(logging.INFO)
                    console_handler_exists = True

        if not console_handler_exists:
            try:
                import io

                console_stream = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
                console_handler = logging.StreamHandler(console_stream)
            except (AttributeError, TypeError):
                console_handler = logging.StreamHandler(sys.stdout)
                try:
                    if hasattr(console_handler.stream, "reconfigure"):
                        console_handler.stream.reconfigure(encoding="utf-8", errors="replace")
                except Exception:
                    pass

            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter(
                "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
            )
            console_handler.setFormatter(console_formatter)
            logger.logger.addHandler(console_handler)

    print("=" * 60)
    print("Executando Robô CobCloud R2")
    print("=" * 60)
    print(f"Diretório: {robot_path}")
    print("=" * 60)
    print()

    try:
        if check_stop_flag(robot_path):
            logger.info("STOP solicitado antes da execução. Encerrando.")
            print("\nExecução cancelada: flag de STOP ativa.")
            exit(0)

        run_once()
        print("\n" + "=" * 60)
        print("Execução concluída!")
        print("=" * 60)

    except KeyboardInterrupt:
        logger.warning("Execução interrompida manualmente (Ctrl+C).")
        print("\n\nExecução interrompida pelo usuário.")
        sys.exit(1)
    except Exception as error:
        logger.error(f"Erro fatal durante execução: {error}", exc_info=True)
        print(f"\n\nERRO: {type(error).__name__}: {str(error)}")
        print("Verifique os logs para mais detalhes.")
        sys.exit(1)
