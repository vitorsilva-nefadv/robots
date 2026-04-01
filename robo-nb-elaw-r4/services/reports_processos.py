from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from datetime import datetime
import time
import logging
from pathlib import Path

# Obter caminho do robô para configurar logger
_current_file = Path(__file__).resolve()
robot_path = str(_current_file.parent.parent.resolve())

# Usar logger com o mesmo nome que o main.py usa
# O nome será: robot_robo-nb-elaw-r1_runtime
logger = logging.getLogger(f'robot_{Path(robot_path).name}_runtime')


def _abrir_dialog_excel(driver, wait):
    """Abre o diálogo do Excel e muda para o iframe."""
    max_retries = 3
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            # Aguardar página estabilizar e o botão estar presente e estável
            logger.info("Aguardando página estabilizar após pesquisa...")
            time.sleep(2)  # Dar tempo para a página processar
            
            # Aguardar o botão estar presente no DOM (não apenas clicável)
            logger.info("Procurando botão Excel...")
            btn_excel = wait.until(EC.presence_of_element_located((By.ID, "btnExcel")))
            
            # Aguardar o botão estar clicável (usando nova localização)
            btn_excel = wait.until(EC.element_to_be_clickable((By.ID, "btnExcel")))
            
            # Usar JavaScript click para evitar problemas com elementos sobrepostos ou stale
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn_excel)
            time.sleep(0.5)
            driver.execute_script("arguments[0].click();", btn_excel)
            logger.info("📥 Botão Excel clicado.")

            wait.until(EC.visibility_of_element_located((By.ID, "btnExcel_dlg")))
            iframe = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#btnExcel_dlg iframe")))
            driver.switch_to.frame(iframe)
            logger.info("🔄 Mudamos para o iframe do relatório.")
            return  # Sucesso, sair do loop
            
        except StaleElementReferenceException as e:
            retry_count += 1
            logger.warning(f"StaleElementReferenceException ao tentar abrir diálogo Excel (tentativa {retry_count}/{max_retries}). Tentando novamente...")
            if retry_count >= max_retries:
                logger.error(f"Falha após {max_retries} tentativas devido a StaleElementReferenceException")
                raise
            time.sleep(2)  # Aguardar antes de tentar novamente
            continue
            
        except TimeoutException as e:
            logger.error(f"Timeout ao abrir diálogo Excel: {e}")
            raise
        except Exception as e:
            logger.error(f"Erro ao abrir diálogo Excel: {e}")
            raise


def _configurar_modelo(driver, wait: WebDriverWait):
    """Seleciona Meus modelos de relatório e relatório 'Recebimentos'."""
    try:
        # Modelo pré-configurado
        # Meus modelos de relatório
        # lbl = wait.until(EC.element_to_be_clickable(
        #     (By.XPATH, "//label[@for='elawReportForm:elawReportOption:2']"))
        # )
        lbl = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//label[@for='elawReportForm:elawReportOption:2']"))
            # (By.ID, "#elawReportForm:elawReportOption:2"))
        )
        lbl.click()
        logger.info("☑️ Selecionado: Meus modelos de relatório")

        btn_continuar = wait.until(EC.element_to_be_clickable((By.ID, "elawReportForm:continuarBtn")))
        btn_continuar.click()
        logger.info("➡️ Continuar clicado.")

        # Dropdown Recebimentos
        # dd = wait.until(EC.element_to_be_clickable((By.ID, "elawReportForm:selectElawReport_label")))
        # dd.click()
        # logger.info("Aguardando opções do dropdown...")
        # opcoes = WebDriverWait(driver, 20).until(
        #     EC.presence_of_all_elements_located((By.CSS_SELECTOR,
        #         "ul[id$='selectElawReport_items'] li.ui-selectonemenu-item"))
        # )
        # time.sleep(1)

        # logger.info(f"Encontradas {len(opcoes)} opções no dropdown")
        # alvo = next((o for o in opcoes if o.text.strip() == "Recebimentos"), None)
        # if not alvo:
        #     opcoes_texto = [o.text.strip() for o in opcoes]
        #     logger.error(f"Opções disponíveis: {opcoes_texto}")
        #     raise Exception(f"❌ Opção 'Recebimentos' não encontrada! Opções disponíveis: {opcoes_texto}")

        # wait.until(EC.element_to_be_clickable(alvo)).click()
        # logger.info("✔️ Relatório selecionado: Recebimentos")

        logger.info("Clicar no botão para ir para a pagina de gerar o relatório")
        pagina_relatorio_btn = wait.until(EC.element_to_be_clickable((By.ID, "elawReportFieldsForm:elawReportUserReportDt:1:userReportGerarBtn")))
        pagina_relatorio_btn.click()

        # Botão gerar
        # btn_gerar = wait.until(EC.element_to_be_clickable((By.ID, "elawReportForm:elawReportGerarBtn")))
        # btn_gerar.click()
        # logger.info("📊 Gerar relatório clicado.")
    except TimeoutException as e:
        logger.error(f"Timeout ao configurar modelo: {e}")
        raise
    except Exception as e:
        logger.error(f"Erro ao configurar modelo: {e}")
        raise


def _capturar_id(driver, wait):
    """Captura o ID do relatório gerado."""
    try:
        logger.info("Aguardando ID do relatório...")
        id_elem = wait.until(EC.presence_of_element_located((
            By.XPATH, "//span[normalize-space()='ID']/ancestor::div[contains(@class,'ui-g')]/div[last()]"
        )))
        relatorio_id = id_elem.text.strip()
        logger.info(f"🆔 Relatório solicitado com ID: {relatorio_id}")
        return relatorio_id
    except TimeoutException as e:
        logger.error(f"Timeout ao capturar ID do relatório: {e}")
        logger.error("Tentando capturar HTML da página para debug...")
        try:
            logger.error(f"HTML atual: {driver.page_source[:500]}")
        except:
            pass
        raise
    except Exception as e:
        logger.error(f"Erro ao capturar ID do relatório: {e}")
        raise


def gerar_relatorio(driver):
    """
    Fluxo completo:
    - Acessa a tela
    - Abre Excel -> Recebimentos
    - Gera relatório
    - Retorna o ID
    """
    try:
        wait = WebDriverWait(driver, 30)
        url_relatorio = "https://sicredi.elaw.com.br/processoList.elaw"
        logger.info(f"Acessando URL: {url_relatorio}")
        driver.get(url_relatorio)
        time.sleep(2)

        # Pesquisar
        logger.info("Procurando botão de pesquisa...")
        btn = wait.until(EC.element_to_be_clickable((By.ID, "btnPesquisar")))
        btn.click()
        logger.info("🔎 Pesquisa disparada.")
        
        # Aguardar a pesquisa processar e a página estabilizar
        logger.info("Aguardando pesquisa processar...")
        time.sleep(3)  # Dar tempo para a página processar a pesquisa

        try:
            # Aguardar até que haja resultados da pesquisa
            wait.until(EC.presence_of_element_located((By.ID, "dtProcessoResults_data")))
        except Exception as exc:
            logger.warning("Nenhum relatório foi encontrado, encerrando execução.")
            return 
        
        # Aguardar elementos indicativos de que a pesquisa terminou
        try:
            # Aguardar até que o botão Excel esteja presente no DOM
            def page_stable(driver):
                try:
                    elements = driver.find_elements(By.ID, "btnExcel")
                    return len(elements) > 0
                except:
                    return False
            
            wait.until(page_stable)
            logger.info("Página estabilizada após pesquisa.")
        except Exception as e:
            logger.warning(f"Não foi possível verificar estabilização da página: {e}. Continuando...")

        # Excel
        logger.info("Abrindo diálogo Excel...")
        _abrir_dialog_excel(driver, wait)
        time.sleep(2)
        
        logger.info("Configurando modelo...")
        _configurar_modelo(driver, wait)
        time.sleep(2)

        logger.info("Clica em Gerar relatório")
        gerar_relatorio_btn = wait.until(EC.element_to_be_clickable((By.ID, "elawReportForm:generateGerarBtn")))
        gerar_relatorio_btn.click()
        
        logger.info("Capturando ID do relatório...")
        relatorio_id = _capturar_id(driver, wait)

        # Volta pro principal e recarrega
        logger.info("Retornando ao conteúdo principal...")
        driver.switch_to.default_content()
        driver.refresh()
        logger.info("🔄 Página recarregada.")

        return relatorio_id
    except TimeoutException as e:
        logger.exception(f"Timeout durante geração de relatório: {e}")
        raise
    except Exception as e:
        logger.exception(f"Erro durante geração de relatório: {e}")
        raise
