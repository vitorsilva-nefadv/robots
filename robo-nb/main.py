import sys
import time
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
from services.auth import login, logout
from services.reports.report_prazo import gerar_relatorio_prazo, baixar_relatorio_prazo
from services.reports.report_publicacao import gerar_relatorio_publicacao, baixar_relatorio_publicacao
from services.parquet_converter import convert_excel_to_parquet

# Obter caminho absoluto do robô (onde está o .env)
robot_path = str(_current_file.parent.resolve())
logger = get_logger(robot_path)
status_manager = StatusManager(robot_path)

# Helpers
def _resolve_env_dir(var_name: str) -> str:
    raw_value = os.getenv(var_name, "").strip()
    if not raw_value:
        raise ValueError(f"Variável de ambiente {var_name} não está definida")
    return os.path.normpath(raw_value.strip('"').strip("'"))

# Definir etapas do processo
TOTAL_STEPS = 9


def run_once():
    """
    Executa UMA ÚNICA execução completa do robô NB.
    Sem loops infinitos, sem controle de horário interno.
    """
    try:
        # Etapa 1: Carregar variáveis de ambiente
        status_manager.update_progress(1, TOTAL_STEPS, "Carregando variáveis de ambiente...")
        logger.info("Carregando variáveis de ambiente...")
        load_env(robot_path)
        logger.info("Variáveis de ambiente carregadas.")
        
        # Importar configuração de Parquet após carregar .env
        from config import DELETE_EXCEL_AFTER_PARQUET
        dir_publicacoes = _resolve_env_dir("DIR_PUBLICACOES")
        dir_prazos = _resolve_env_dir("DIR_PRAZOS")
    except Exception as e:
        logger.exception(f"Erro ao carregar variáveis de ambiente: {e}")
        status_manager.clear_progress()
        raise
    
    logger.info("Iniciando execução do Robô NB...")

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

        # Etapa 2: Login
        status_manager.update_progress(2, TOTAL_STEPS, "Realizando login...")
        logger.info("Iniciando processo de login...")
        session = login()
        logger.info("Login realizado com sucesso.")

        # Etapa 3: Gerar relatório de publicação
        status_manager.update_progress(3, TOTAL_STEPS, "Gerando relatório de publicação...")
        logger.info("Gerando relatório de publicação...")
        gerar_relatorio_publicacao(session)
        
        # Etapa 4: Baixar relatório de publicação
        status_manager.update_progress(4, TOTAL_STEPS, "Baixando relatório de publicação...")
        baixar_relatorio_publicacao(session)
        
        # Etapa 5: Conversão opcional para Parquet (relatório de publicação)
        excel_path_publicacao = os.path.join(dir_publicacoes, "relatorio_publicacao.xlsx")
        convert_to_parquet = os.getenv("CONVERT_TO_PARQUET", "false").lower() == "true"
        parquet_engine = os.getenv("PARQUET_ENGINE", "pyarrow")
        
        if convert_to_parquet:
            status_manager.update_progress(5, TOTAL_STEPS, "Convertendo relatório de publicação para Parquet...")
            logger.info("Conversão para Parquet habilitada via .env")
            if DELETE_EXCEL_AFTER_PARQUET:
                logger.info("Configuração: Arquivo Excel será deletado após conversão bem-sucedida para Parquet")
            else:
                logger.info("Configuração: Arquivo Excel será mantido após conversão para Parquet")
            try:
                parquet_path = convert_excel_to_parquet(
                    excel_path=excel_path_publicacao,
                    delete_original=DELETE_EXCEL_AFTER_PARQUET,
                    engine=parquet_engine
                )
                logger.info(f"Arquivo convertido para Parquet com sucesso: {parquet_path}")
            except Exception as e:
                logger.exception("Erro ao converter Excel para Parquet")
                raise
        else:
            logger.info("Conversão para Parquet desabilitada")

        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Interrompendo no meio do processo.")
            logger.info("Realizando logout...")
            status_manager.clear_progress()
            logout(session)
            logger.info("Logout realizado.")
            logger.info("Encerrando operação...")
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada.")
            return

        # Etapa 6: Gerar relatório de prazo
        status_manager.update_progress(6, TOTAL_STEPS, "Gerando relatório de prazo...")
        logger.info("Gerando relatório de prazo...")
        gerar_relatorio_prazo(session)
        
        # Etapa 7: Baixar relatório de prazo
        status_manager.update_progress(7, TOTAL_STEPS, "Baixando relatório de prazo...")
        baixar_relatorio_prazo(session)
        
        # Etapa 8: Conversão opcional para Parquet (relatório de prazo)
        excel_path_prazo = os.path.join(dir_prazos, "relatorio_prazo.xlsx")
        
        if convert_to_parquet:
            status_manager.update_progress(8, TOTAL_STEPS, "Convertendo relatório de prazo para Parquet...")
            logger.info("Conversão para Parquet habilitada via .env")
            if DELETE_EXCEL_AFTER_PARQUET:
                logger.info("Configuração: Arquivo Excel será deletado após conversão bem-sucedida para Parquet")
            else:
                logger.info("Configuração: Arquivo Excel será mantido após conversão para Parquet")
            try:
                parquet_path = convert_excel_to_parquet(
                    excel_path=excel_path_prazo,
                    delete_original=DELETE_EXCEL_AFTER_PARQUET,
                    engine=parquet_engine
                )
                logger.info(f"Arquivo convertido para Parquet com sucesso: {parquet_path}")
            except Exception as e:
                logger.exception("Erro ao converter Excel para Parquet")
                raise
        else:
            logger.info("Conversão para Parquet desabilitada")

        # Etapa 9: Logout e finalização
        status_manager.update_progress(9, TOTAL_STEPS, "Finalizando execução...")
        logger.info("Finalizando execução do Robô NB...")
        logout(session)
        logger.info("Logout realizado com sucesso.")
        
        logger.info("Execução do Robô NB concluída com sucesso.")
        logger.info("Encerrando operação...")

        # Limpar progresso ao finalizar com sucesso
        status_manager.clear_progress()
        # Atualizar status: execução terminou com sucesso, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=True)
        
        logger.info("Execução encerrada.")

    except Exception as e:
        logger.exception(f"Erro durante execução do robô: {e}")
        logger.error("Execução do Robô NB interrompida devido a erro.")
        logger.info("Encerrando operação...")
        status_manager.clear_progress()
        # Atualizar status: execução terminou com erro, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error=str(e))
        logger.info("Execução encerrada.")


if __name__ == "__main__":
    import sys
    import logging
    
    # Configurar logging para também mostrar INFO no console quando executado diretamente
    # O RobotLogger já tem um console_handler configurado para ERROR
    # Vamos ajustar o nível do handler existente para mostrar INFO também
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
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
            console_handler.setFormatter(console_formatter)
            logger.logger.addHandler(console_handler)
    
    print("=" * 60)
    print("Executando Robô NB")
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
        logger.info("Execução interrompida pelo usuário (Ctrl+C)")
        print("\n\nExecução interrompida pelo usuário.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Erro na execução: {e}", exc_info=True)
        print(f"\n\nERRO: {type(e).__name__}: {str(e)}")
        print("Verifique os logs para mais detalhes.")
        sys.exit(1)
