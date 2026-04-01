import sys
import shutil
import tempfile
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

from services.driver_factory import create_driver
from services.auth import login, logout, is_logged_in
from services.reports_iniciais import gerar_relatorio
from services.baixar_relatorio import baixar_relatorio, RelatorioNaoEncontradoException
from services.checkpoint import checkpoint_clear, checkpoint_load, checkpoint_save
from services.parquet_converter import convert_excel_to_parquet

# Obter caminho absoluto do robô (onde está o .env)
robot_path = str(_current_file.parent.resolve())
logger = get_logger(robot_path)
status_manager = StatusManager(robot_path)

# Definir etapas do processo
TOTAL_STEPS = 6


def run_once():
    """
    Executa UMA ÚNICA execução completa do robô.
    Sem loops infinitos, sem controle de horário interno.
    """
    try:
        # Etapa 1: Carregar variáveis de ambiente
        status_manager.update_progress(1, TOTAL_STEPS, "Carregando variáveis de ambiente...")
        logger.info("Carregando variáveis de ambiente...")
        load_env(robot_path)
        logger.info("Variáveis de ambiente carregadas.")
        
        # Carregar FINAL_DIR dinamicamente
        FINAL_DIR = Path(os.getenv("FINAL_DIR", ".")).expanduser()
        FINAL_DIR.mkdir(parents=True, exist_ok=True)
        
        from config import INTERVALO_BAIXAR, OUTPUT_NAME
    except Exception as e:
        logger.exception(f"Erro ao carregar variáveis de ambiente: {e}")
        status_manager.clear_progress()
        raise
    
    logger.info("Iniciando execução do Robô...")
    
    driver = None
    profile_path = None
    
    try:
        # Verificar flag de stop antes de iniciar
        logger.debug("Verificando flag de stop...")
        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Execução interrompida antes do início.")
            logger.info("Encerrando operação...")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada.")
            return

        # Carregar checkpoint
        estado = checkpoint_load()
        if estado:
            logger.info(f"[CHECKPOINT] Checkpoint encontrado: {estado.get('stage')}")
        else:
            logger.info("[NOVO] Iniciando nova execução")

        # Etapa 2: Inicializar driver e login
        status_manager.update_progress(2, TOTAL_STEPS, "Inicializando driver e realizando login...")
        logger.info("Inicializando driver...")
        profile_path = Path(tempfile.mkdtemp())
        driver = create_driver()
        logger.info("Driver criado com sucesso.")

        # Login sempre é garantido ao iniciar
        try:
            if not is_logged_in(driver):
                logger.info("[LOGIN] Sessão inexistente. Realizando login...")
                login(driver)
            else:
                logger.info("[SESSAO] Sessão já estava ativa.")
        except Exception as e:
            logger.warning(f"Erro ao verificar login, tentando login novamente: {e}")
            logger.info("[LOGIN] Realizando login inicial...")
            login(driver)

        logger.info("[OK] Login realizado com sucesso.")

        # Verificar flag de stop durante execução
        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Interrompendo no meio do processo.")
            logger.info("[CHECKPOINT] Checkpoint será preservado para retomar depois.")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada. Use START para retomar de onde parou.")
            return

        # Etapa 3: Gerar relatório
        status_manager.update_progress(3, TOTAL_STEPS, "Gerando relatório...")

        # CASO 1 -> retomando
        if estado and estado.get("stage") == "gerou_relatorio":
            relatorio_id = estado["relatorio_id"]
            logger.info(f"[RETOMADA] Retomando com relatório ID salvo: {relatorio_id}")
        # CASO 2 -> começando do zero
        else:
            logger.info("[RELATORIO] Gerando relatório de processos...")
            relatorio_id = gerar_relatorio(driver)
            logger.info(f"[ID] ID: {relatorio_id}")
            checkpoint_save("gerou_relatorio", relatorio_id)

        # Verificar flag de stop durante execução
        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Interrompendo no meio do processo.")
            logger.info("[CHECKPOINT] Checkpoint será preservado para retomar depois.")
            status_manager.clear_progress()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada. Use START para retomar de onde parou.")
            return

        # Etapa 4: Baixar relatório
        status_manager.update_progress(4, TOTAL_STEPS, "Baixando relatório...")

        # CASE 1 — Primeira execução do dia (estado == None)
        if estado is None:
            logger.info("[DOWNLOAD] Baixando relatório (primeira execução)...")
            try:
                baixar_relatorio(driver, relatorio_id, FINAL_DIR, OUTPUT_NAME, INTERVALO_BAIXAR)
                checkpoint_save("baixou_relatorio", relatorio_id)
            except RelatorioNaoEncontradoException as e:
                # Se o relatório não foi encontrado após todas as tentativas, limpar checkpoint
                logger.error("[ALERTA] Relatório não encontrado após todas as tentativas. Limpando checkpoint.")
                logger.error(f"[ALERTA] Relatório ID {e.relatorio_id} não encontrado. Pode ter sido removido ou expirado do sistema.")
                logger.info("[REINICIO] Limpando checkpoint para gerar um novo relatório na próxima execução...")
                checkpoint_clear()
                raise
        # CASE 2 — Retomando após gerar relatório (não chegou a baixar)
        elif estado.get("stage") == "gerou_relatorio":
            logger.info("[DOWNLOAD] Retomando download pendente do relatório...")
            try:
                baixar_relatorio(driver, relatorio_id, FINAL_DIR, OUTPUT_NAME, INTERVALO_BAIXAR)
                checkpoint_save("baixou_relatorio", relatorio_id)
            except RelatorioNaoEncontradoException as e:
                # Se o relatório não foi encontrado após todas as tentativas, limpar checkpoint
                logger.error("[ALERTA] Relatório não encontrado após todas as tentativas. Limpando checkpoint.")
                logger.error(f"[ALERTA] Relatório ID {e.relatorio_id} não encontrado. Pode ter sido removido ou expirado do sistema.")
                logger.info("[REINICIO] Limpando checkpoint para gerar um novo relatório na próxima execução...")
                checkpoint_clear()
                raise
        # CASE 3 — Download já estava completo
        elif estado.get("stage") == "baixou_relatorio":
            logger.info("[DOWNLOAD] Download já havia sido concluído anteriormente. Ignorando etapa.")
        
        # Etapa 5: Conversão opcional para Parquet
        from config import DELETE_EXCEL_AFTER_PARQUET
        excel_path = FINAL_DIR / OUTPUT_NAME
        convert_to_parquet = os.getenv("CONVERT_TO_PARQUET", "false").lower() == "true"
        parquet_engine = os.getenv("PARQUET_ENGINE", "pyarrow")
        
        if convert_to_parquet and excel_path.exists():
            status_manager.update_progress(5, TOTAL_STEPS, "Convertendo Excel para Parquet...")
            logger.info("Conversão para Parquet habilitada via .env")
            if DELETE_EXCEL_AFTER_PARQUET:
                logger.info("Configuração: Arquivo Excel será deletado após conversão bem-sucedida para Parquet")
            else:
                logger.info("Configuração: Arquivo Excel será mantido após conversão para Parquet")
            try:
                parquet_path = convert_excel_to_parquet(
                    excel_path=str(excel_path),
                    delete_original=DELETE_EXCEL_AFTER_PARQUET,
                    engine=parquet_engine
                )
                logger.info(f"Arquivo convertido para Parquet com sucesso: {parquet_path}")
            except Exception as e:
                logger.exception("Erro ao converter Excel para Parquet")
                raise
        elif convert_to_parquet and not excel_path.exists():
            logger.warning(f"Conversão para Parquet habilitada, mas arquivo não encontrado: {excel_path}")
        else:
            logger.info("Conversão para Parquet desabilitada")

        # Etapa 6: Finalização
        status_manager.update_progress(6, TOTAL_STEPS, "Finalizando execução...")
        logger.info("Finalizando execução do Robô...")
        
        logger.info("[OK] Execução do Robô concluída com sucesso.")
        logger.info("Encerrando operação...")

        # Limpar progresso ao finalizar com sucesso
        status_manager.clear_progress()
        # Atualizar status: execução terminou com sucesso, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=True)
        
        # Limpar checkpoint apenas ao finalizar com sucesso
        checkpoint_clear()
        
        logger.info("Execução encerrada.")

    except KeyboardInterrupt:
        logger.warning("[ALERTA] Execução interrompida manualmente pelo usuário (Ctrl+C).")
        logger.info("Encerrando operação com segurança...")
        status_manager.clear_progress()
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error="Interrompido pelo usuário (KeyboardInterrupt)")
        logger.info("Execução encerrada.")
        return

    except Exception as e:
        logger.exception(f"Erro durante execução do robô: {e}")
        logger.error("Execução do Robô interrompida devido a erro.")
        logger.info("Encerrando operação...")
        status_manager.clear_progress()
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error=str(e))
        logger.info("Execução encerrada.")
        raise

    finally:
        # Limpar recursos
        try:
            if driver:
                try:
                    # Verificar se o driver ainda está ativo antes de fazer logout
                    try:
                        _ = driver.current_url
                        logout(driver)
                    except Exception as driver_error:
                        logger.debug(f"Driver não está mais ativo para logout: {driver_error}")
                except Exception as e:
                    logger.warning(f"Erro ao fazer logout: {e}")
                
                # Tentar fechar o driver
                try:
                    driver.quit()
                    logger.info("Driver encerrado com sucesso.")
                except Exception as e:
                    logger.debug(f"Erro ao fechar driver (pode ser normal se já foi fechado): {e}")
        except Exception as e:
            logger.warning(f"Erro ao encerrar driver: {e}")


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
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)
            console_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
            console_handler.setFormatter(console_formatter)
            logger.logger.addHandler(console_handler)
    
    print("=" * 60)
    print("Executando Robô eLaw R2")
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
        logger.warning("[ALERTA] Execução interrompida manualmente pelo usuário (Ctrl+C).")
        print("\n\nExecução interrompida pelo usuário.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Erro fatal durante execução: {e}", exc_info=True)
        print(f"\n\nERRO: {type(e).__name__}: {str(e)}")
        print("Verifique os logs para mais detalhes.")
        sys.exit(1)


