import sys
import shutil
import tempfile
import time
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
    INTERVALO_BAIXAR, OUTPUT_NAME
)
from services.driver_factory import create_driver
from services.auth import login, logout, is_logged_in
from services.reports_processos import gerar_relatorio
from services.baixar_relatorio import baixar_relatorio
from services.checkpoint import checkpoint_clear, checkpoint_load, checkpoint_save
from services.parquet_converter import convert_excel_to_parquet

# Obter caminho absoluto do robô (onde está o .env)
robot_path = str(_current_file.parent.resolve())
logger = get_logger(robot_path)
status_manager = StatusManager(robot_path)

# Definir etapas do processo
TOTAL_STEPS = 6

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
    Executa UMA ÚNICA execução completa do robô eLaw.
    Sem loops infinitos, sem controle de horário interno.
    """
    try:
        # Etapa 1: Carregar variáveis de ambiente
        status_manager.update_progress(1, TOTAL_STEPS, "Carregando variáveis de ambiente...")
        _reporter.update(percent=5, phase="init", message="Carregando variaveis de ambiente...")
        logger.info("Carregando variáveis de ambiente...")
        load_env(robot_path)

        # Recarregar configurações dinamicamente após carregar .env
        import os
        from pathlib import Path
        FINAL_DIR = Path(os.getenv("FINAL_DIR", ".")).expanduser()
        FINAL_DIR.mkdir(parents=True, exist_ok=True)

        logger.info("Variáveis de ambiente carregadas.")
        logger.info(f"Diretório final configurado: {FINAL_DIR}")
    except Exception as e:
        logger.exception(f"Erro ao carregar variáveis de ambiente: {e}")
        status_manager.clear_progress()
        _reporter.fail(str(e))
        raise
    
    logger.info("Iniciando execução do Robô eLaw...")
    
    estado = checkpoint_load()   # pode ser None
    if estado:
        logger.info(f"[CHECKPOINT] Checkpoint encontrado: {estado.get('stage')} - ID: {estado.get('relatorio_id')}")
        logger.info("[REINICIO] Retomando execução de onde parou...")
    else:
        logger.info("[NOVO] Iniciando nova execução (sem checkpoint)")
    
    driver = None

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

        # Etapa 2: Criar driver e realizar login
        status_manager.update_progress(2, TOTAL_STEPS, "Criando driver e realizando login...")
        _reporter.update(percent=15, phase="driver", message="Criando driver do Selenium...")
        logger.info("Criando driver do Selenium...")
        driver = create_driver()

        # LOGIN SEMPRE É GARANTIDO AO INICIAR
        try:
            if not is_logged_in(driver):
                logger.info("[LOGIN] Sessão inexistente. Realizando login...")
                login(driver)
            else:
                logger.info("[SESSAO] Sessão já estava ativa.")
        except KeyboardInterrupt:
            logger.warning("[ALERTA] Login interrompido pelo usuário.")
            raise
        except Exception as e:
            logger.info(f"[LOGIN] Tentando realizar login inicial (erro anterior: {e})...")
            try:
                login(driver)
            except KeyboardInterrupt:
                logger.warning("[ALERTA] Login interrompido pelo usuário.")
                raise
        
        _reporter.update(percent=30, phase="login", message="Login realizado com sucesso.")
        logger.info("Login realizado com sucesso.")

        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Interrompendo no meio do processo.")
            logger.info("[CHECKPOINT] Checkpoint será preservado para retomar depois.")
            status_manager.clear_progress()
            logout(driver)
            driver.quit()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada. Use START para retomar de onde parou.")
            return

        # Etapa 3: Gerar relatório
        status_manager.update_progress(3, TOTAL_STEPS, "Gerando relatório de processos...")
        _reporter.update(percent=45, phase="relatorio", message="Gerando relatorio de processos...")
        
        try:
            # CASO 1 -> retomando
            if estado and estado.get("stage") == "gerou_relatorio":
                relatorio_id = estado["relatorio_id"]  # aqui é seguro
                logger.info(f"[RETOMADA] Retomando com relatório ID salvo: {relatorio_id}")
            # CASO 2 -> começando do zero
            else:
                logger.info("[RELATORIO] Gerando relatório de processos...")
                try:
                    relatorio_id = gerar_relatorio(driver)
                    logger.info(f"[ID] ID: {relatorio_id}")
                    checkpoint_save("gerou_relatorio", relatorio_id)
                except Exception as e:
                    logger.exception(f"[ERRO] Erro ao gerar relatório: {e}")
                    raise
        except KeyboardInterrupt:
            logger.warning("[ALERTA] Geração de relatório interrompida pelo usuário.")
            raise
        except Exception as e:
            logger.exception(f"[ERRO] Erro durante geração de relatório: {e}")
            raise

        if check_stop_flag(robot_path):
            logger.info("STOP solicitado. Interrompendo no meio do processo.")
            logger.info("[CHECKPOINT] Checkpoint será preservado para retomar depois.")
            status_manager.clear_progress()
            logout(driver)
            driver.quit()
            status_manager.update(running=False, pid=None)
            update_status(robot_path, success=False, error="STOP FLAG")
            logger.info("Execução encerrada. Use START para retomar de onde parou.")
            return

        # Etapa 4: Baixar relatório
        status_manager.update_progress(4, TOTAL_STEPS, "Baixando relatório...")
        _reporter.update(percent=60, phase="download", message="Baixando relatorio...")
        
        try:
            # CASE 1 — Primeira execução do dia (estado == None)
            if estado is None:
                logger.info("[DOWNLOAD] Baixando relatório (primeira execução)...")
                baixar_relatorio(driver, relatorio_id, FINAL_DIR)
                checkpoint_save("baixou_relatorio", relatorio_id)
            # CASE 2 — Retomando após gerar relatório (não chegou a baixar)
            elif estado.get("stage") == "gerou_relatorio":
                logger.info("[DOWNLOAD] Retomando download pendente do relatório...")
                baixar_relatorio(driver, relatorio_id, FINAL_DIR)
                checkpoint_save("baixou_relatorio", relatorio_id)
            # CASE 3 — Download já estava completo
            elif estado.get("stage") == "baixou_relatorio":
                logger.info("[DOWNLOAD] Download já havia sido concluído anteriormente. Ignorando etapa.")
        except KeyboardInterrupt:
            logger.warning("[ALERTA] Download de relatório interrompido pelo usuário.")
            raise
        except Exception as e:
            logger.exception(f"[ERRO] Erro ao baixar relatório: {e}")
            raise
        
        # Etapa 5: Conversão opcional para Parquet
        from config import OUTPUT_NAME, DELETE_EXCEL_AFTER_PARQUET
        excel_path = FINAL_DIR / OUTPUT_NAME
        convert_to_parquet = os.getenv("CONVERT_TO_PARQUET", "false").lower() == "true"
        parquet_engine = os.getenv("PARQUET_ENGINE", "pyarrow")
        
        if convert_to_parquet and excel_path.exists():
            status_manager.update_progress(5, TOTAL_STEPS, "Convertendo Excel para Parquet...")
            _reporter.update(percent=78, phase="parquet", message="Convertendo Excel para Parquet...")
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
        _reporter.update(percent=92, phase="finalizando", message="Realizando logout e finalizando...")
        logger.info("Finalizando execução do Robô eLaw...")
        logout(driver)
        logger.info("Logout realizado com sucesso.")

        logger.info("Execução do Robô eLaw concluída com sucesso.")
        logger.info("Encerrando operação...")

        # Limpar progresso ao finalizar com sucesso
        status_manager.clear_progress()
        # Atualizar status: execução terminou com sucesso, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=True)
        checkpoint_clear()
        _reporter.done("Concluido com sucesso.")
        
        logger.info("Execução encerrada.")

    except KeyboardInterrupt:
        logger.warning("[ALERTA] Execução interrompida manualmente pelo usuário (Ctrl+C).")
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
        logger.error("Execução do Robô eLaw interrompida devido a erro.")
        logger.info("Encerrando operação...")
        status_manager.clear_progress()
        # Atualizar status: execução terminou com erro, robô não está mais rodando
        status_manager.update(running=False, pid=None)
        update_status(robot_path, success=False, error=str(e))
        _reporter.fail(str(e))
        logger.info("Execução encerrada.")
        raise

    finally:
        if driver:
            try:
                logger.debug("Fechando driver do Selenium...")
                logout(driver)
            except Exception as e:
                logger.debug(f"Erro ao fazer logout (pode ser normal): {e}")
            except KeyboardInterrupt:
                logger.warning("Interrupção durante logout, forçando fechamento do driver...")
            try:
                driver.quit()
            except Exception as e:
                logger.debug(f"Erro ao fechar driver (pode ser normal): {e}")
            except KeyboardInterrupt:
                logger.warning("Interrupção durante fechamento do driver, tentando forçar...")
                try:
                    driver.service.process.kill()
                except:
                    pass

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
    print("Executando Robô eLaw R1")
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


