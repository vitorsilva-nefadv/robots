import sys
import os
from pathlib import Path

# CRÍTICO: Importar logging padrão ANTES de adicionar python-core ao path
import logging as _ensure_std_logging
_std_logging_module = _ensure_std_logging
_std_logging_file = _ensure_std_logging.__file__

# Obter caminhos absolutos baseados no arquivo atual
_current_file = Path(__file__).resolve()
_robots_dir = _current_file.parent.parent  # robots/
core_path = _robots_dir / 'python-core'
core_path_abs = core_path.resolve()

# Adicionar python-core ao path (usando caminho absoluto)
if str(core_path_abs) not in sys.path:
    sys.path.insert(0, str(core_path_abs))

# Verificar e restaurar logging se necessário
import logging as _check_logging
if _check_logging.__file__ != _std_logging_file:
    if 'logging' in sys.modules:
        del sys.modules['logging']
    sys.modules['logging'] = _std_logging_module

from python_core.env_manager.env_loader import load_env
from python_core.status_manager import update_status, StatusManager
from python_core.robot_logging.setup_logger import get_logger
from python_core.process_manager.flags import check_stop_flag

from config import (
    OUTPUT_NAME, FINAL_DIR, OUTPUT_FORMAT
)
from services.database import execute_query
from services.file_generator import generate_file

# Obter caminho absoluto do robô (onde está o .env)
robot_path = str(_current_file.parent.resolve())
logger = get_logger(robot_path)
status_manager = StatusManager(robot_path)

# Definir etapas do processo
TOTAL_STEPS = 4


def run_once():
    """
    Executa UMA ÚNICA execução completa do robô CobCloud.
    Sem loops infinitos, sem controle de horário interno.
    """
    try:
        # Etapa 1: Carregar variáveis de ambiente
        status_manager.update_progress(1, TOTAL_STEPS, "Carregando variáveis de ambiente...")
        logger.info("Carregando variáveis de ambiente...")
        load_env(robot_path)
        
        # Recarregar configurações dinamicamente após carregar .env
        from config import (
            OUTPUT_NAME, FINAL_DIR, OUTPUT_FORMAT
        )
        
        FINAL_DIR.mkdir(parents=True, exist_ok=True)
        
        logger.info("Variáveis de ambiente carregadas.")
        logger.info(f"Diretório final configurado: {FINAL_DIR}")
        logger.info(f"Formato de saída: {OUTPUT_FORMAT}")
    except Exception as e:
        logger.exception(f"Erro ao carregar variáveis de ambiente: {e}")
        status_manager.clear_progress()
        raise
    
    logger.info("Iniciando execução do Robô CobCloud...")
    
    try:
        logger.debug("Verificando flag de stop...")
        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Execução interrompida antes do início.")
            logger.info("Encerrando operação...")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada.")
            return

        # Etapa 2: Conectar ao banco e executar query
        status_manager.update_progress(2, TOTAL_STEPS, "Conectando ao banco de dados e executando consulta...")
        logger.info("Conectando ao banco de dados PostgreSQL...")
        
        try:
            df = execute_query()
            logger.info(f"Consulta executada com sucesso. {len(df)} registros retornados.")
            logger.info(f"Colunas: {list(df.columns)}")
        except Exception as e:
            logger.exception(f"Erro ao executar consulta no banco de dados: {e}")
            raise

        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Interrompendo no meio do processo.")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada.")
            return

        # Etapa 3: Gerar arquivo (Parquet ou XLSX)
        status_manager.update_progress(3, TOTAL_STEPS, f"Gerando arquivo {OUTPUT_FORMAT.upper()}...")
        logger.info(f"Gerando arquivo {OUTPUT_FORMAT.upper()}...")
        
        try:
            output_path = generate_file(df, OUTPUT_FORMAT, FINAL_DIR, OUTPUT_NAME)
            logger.info(f"Arquivo gerado com sucesso: {output_path}")
        except Exception as e:
            logger.exception(f"Erro ao gerar arquivo: {e}")
            raise

        # Etapa 4: Finalização
        status_manager.update_progress(4, TOTAL_STEPS, "Finalizando execução...")
        logger.info("Finalizando execução do Robô CobCloud...")
        
        logger.info("Execução do Robô CobCloud concluída com sucesso.")
        logger.info("Encerrando operação...")

        # Limpar progresso ao finalizar com sucesso
        status_manager.clear_progress()
        # Atualizar status: execução terminou com sucesso, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=True)
        
        logger.info("Execução encerrada.")

    except KeyboardInterrupt:
        logger.warning("⚠️ Execução interrompida manualmente pelo usuário (Ctrl+C).")
        logger.info("Encerrando operação com segurança...")
        status_manager.clear_progress()
        # Atualizar status: execução interrompida pelo usuário
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error="Interrompido pelo usuário (KeyboardInterrupt)")
        logger.info("Execução encerrada.")
        # Não re-raise para permitir limpeza adequada
        return

    except Exception as e:
        logger.exception(f"Erro durante execução do robô: {e}")
        logger.error("Execução do Robô CobCloud interrompida devido a erro.")
        logger.info("Encerrando operação...")
        status_manager.clear_progress()
        # Atualizar status: execução terminou com erro, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error=str(e))
        logger.info("Execução encerrada.")
        raise


if __name__ == "__main__":
    import sys
    import logging
    
    # Configurar logging para também mostrar INFO no console quando executado diretamente
    if hasattr(logger, 'logger'):
        # Acessar o logger interno do RobotLogger
        console_handler_exists = False
        for handler in logger.logger.handlers:
            # Verificar se é um StreamHandler apontando para stdout ou stderr
            if isinstance(handler, logging.StreamHandler):
                if hasattr(handler, 'stream'):
                    if handler.stream in (sys.stdout, sys.stderr):
                        # Ajustar o nível para INFO para mostrar todas as mensagens
                        handler.setLevel(logging.INFO)
                        console_handler_exists = True
        
        # Se não encontrou um handler de console, adicionar um novo
        if not console_handler_exists:
            # Configurar encoding UTF-8 para suportar emojis quando executado via subprocess
            try:
                import io
                console_stream = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
                console_handler = logging.StreamHandler(console_stream)
            except (AttributeError, TypeError):
                # Fallback: usar sys.stdout direto
                console_handler = logging.StreamHandler(sys.stdout)
                # Tentar configurar encoding UTF-8 se possível
                try:
                    if hasattr(console_handler.stream, 'reconfigure'):
                        console_handler.stream.reconfigure(encoding='utf-8', errors='replace')
                except Exception:
                    pass
            
            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
            console_handler.setFormatter(console_formatter)
            logger.logger.addHandler(console_handler)
    
    print("=" * 60)
    print("Executando Robô CobCloud R1")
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
        logger.warning("⚠️ Execução interrompida manualmente pelo usuário (Ctrl+C).")
        print("\n\nExecução interrompida pelo usuário.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Erro fatal durante execução: {e}", exc_info=True)
        print(f"\n\nERRO: {type(e).__name__}: {str(e)}")
        print("Verifique os logs para mais detalhes.")
        sys.exit(1)
