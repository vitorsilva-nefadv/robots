# services/baixar_relatorio.py

import os
import time
import shutil
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, ElementClickInterceptedException
from services.utils import esperar_download
from config import INTERVALO_BAIXAR, OUTPUT_NAME, DOWNLOADS_TEMP, MAX_TENTATIVAS_DOWNLOAD
import logging

# Obter caminho do robô para configurar logger
_current_file = Path(__file__).resolve()
robot_path = str(_current_file.parent.parent.resolve())

# Usar logger com o mesmo nome que o main.py usa
logger = logging.getLogger(f'robot_{Path(robot_path).name}_runtime')


class RelatorioNaoEncontradoException(Exception):
    """Exceção específica quando o relatório não é encontrado na lista."""
    def __init__(self, relatorio_id, ids_disponiveis=None):
        self.relatorio_id = relatorio_id
        self.ids_disponiveis = ids_disponiveis or []
        message = f"❌ Relatório com ID {relatorio_id} não encontrado na lista."
        super().__init__(message)


def baixar_relatorio(driver, relatorio_id, pasta_final, nome_arquivo=None, intervalo_baixar=None):
    """
    Acessa 'Meus relatórios', pesquisa e baixa o relatório pelo ID fornecido.
    Caso o arquivo ainda não esteja pronto, refaz TODO o processo a cada X minutos.
    O arquivo é baixado localmente e movido para o diretório final (sobrescrevendo se existir).

    Parâmetros:
        driver            -> instância ativa do WebDriver
        relatorio_id      -> ID do relatório a baixar
        pasta_final       -> diretório destino do arquivo (Path ou str)
        nome_arquivo      -> nome final opcional (default = OUTPUT_NAME do config)
        intervalo_baixar  -> tempo em minutos entre tentativas (default = INTERVALO_BAIXAR do config)
    """
    wait = WebDriverWait(driver, 30)

    # Defaults vindos do config, se não forem passados
    nome_arquivo = nome_arquivo or OUTPUT_NAME
    intervalo_baixar = intervalo_baixar or INTERVALO_BAIXAR

    # Garantir que pasta_final seja Path
    pasta_final = Path(pasta_final) if not isinstance(pasta_final, Path) else pasta_final
    pasta_final.mkdir(parents=True, exist_ok=True)

    # Cria pasta temporária para download local
    pasta_temp = Path(DOWNLOADS_TEMP)
    pasta_temp.mkdir(parents=True, exist_ok=True)
    logger.info(f"Pasta de download temporária: {pasta_temp}")

    tentativas = 0
    max_tentativas = MAX_TENTATIVAS_DOWNLOAD  # Configurável via variável de ambiente MAX_TENTATIVAS_DOWNLOAD

    while tentativas < max_tentativas:
        try:
            tentativas += 1
            logger.info(f"Tentativa {tentativas}/{max_tentativas} de download do relatório {relatorio_id}")

            # 1️⃣ Vai para a página inicial após login
            logger.info("Acessando página inicial...")
            driver.get("https://sicredi.elaw.com.br/processoView.elaw")
            time.sleep(3)

            # 2️⃣ Abre o menu da maleta (ícone pi-briefcase)
            logger.info("Procurando menu da maleta...")
            try:
                menu_btn = wait.until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//li[@class='notifications-item']//i[contains(@class,'pi-briefcase')]/..")
                    )
                )
                menu_btn.click()
                logger.info("Menu da maleta clicado.")
                time.sleep(2)
            except TimeoutException as e:
                logger.error(f"Timeout ao encontrar menu da maleta: {e}")
                logger.debug("Tentando seletores alternativos...")
                # Tentar seletores alternativos
                try:
                    menu_btn = driver.find_element(By.CSS_SELECTOR, "li.notifications-item i.pi-briefcase")
                    menu_btn.click()
                    logger.info("Menu da maleta encontrado com seletor alternativo.")
                    time.sleep(2)
                except Exception as e2:
                    logger.error(f"Erro ao tentar seletor alternativo: {e2}")
                    raise
            except Exception as e:
                logger.error(f"Erro ao clicar no menu da maleta: {e}")
                raise

            # 3️⃣ Clica em "Meus relatórios"
            logger.info("Procurando link 'Meus relatórios'...")
            try:
                # Aumentar timeout para este elemento específico (pode demorar mais)
                wait_extended = WebDriverWait(driver, 45)
                meus_relatorios = wait_extended.until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//a[starts-with(@href,'userElawReportRequestList.elaw?faces-redirect=true&etoken=')]")
                    )
                )
                driver.execute_script("arguments[0].click();", meus_relatorios)
                logger.info("📂 Acessando 'Meus relatórios'...")
                time.sleep(2)
            except TimeoutException as e:
                logger.error(f"Timeout ao encontrar link 'Meus relatórios': {e}")
                # Tentar seletor alternativo
                try:
                    meus_relatorios = driver.find_element(By.PARTIAL_LINK_TEXT, "Meus relatórios")
                    driver.execute_script("arguments[0].click();", meus_relatorios)
                    logger.info("Link 'Meus relatórios' encontrado com seletor alternativo.")
                    time.sleep(2)
                except Exception as e2:
                    logger.error(f"Erro ao tentar seletor alternativo para 'Meus relatórios': {e2}")
                    # Log do HTML para debug
                    try:
                        html_snippet = driver.page_source[:1000]
                        logger.debug(f"HTML snippet: {html_snippet}")
                    except:
                        pass
                    raise
            except Exception as e:
                logger.error(f"Erro ao clicar em 'Meus relatórios': {e}")
                raise

            # 4️⃣ Clica em "Pesquisar"
            logger.info("Procurando botão 'Pesquisar'...")
            try:
                btn_pesquisar = wait.until(EC.element_to_be_clickable((By.ID, "btnPesquisar")))
                driver.execute_script("arguments[0].click();", btn_pesquisar)
                logger.info("🔎 Pesquisa disparada.")
                time.sleep(3)
            except TimeoutException as e:
                logger.error(f"Timeout ao encontrar botão 'Pesquisar': {e}")
                raise
            except Exception as e:
                logger.error(f"Erro ao clicar em 'Pesquisar': {e}")
                raise

            # 5️⃣ Procura o relatório na tabela
            logger.info("Procurando relatório na tabela...")
            try:
                tabela = wait.until(EC.presence_of_element_located((By.ID, "tableElawReportRequest_data")))
                linhas = tabela.find_elements(By.TAG_NAME, "tr")

                alvo = None
                for linha in linhas:
                    colunas = linha.find_elements(By.TAG_NAME, "td")
                    if len(colunas) > 3 and colunas[3].text.strip() == relatorio_id:
                        alvo = linha
                        break

                if not alvo:
                    # Log IDs disponíveis para debug
                    ids_disponiveis = []
                    for linha in linhas:
                        colunas = linha.find_elements(By.TAG_NAME, "td")
                        if len(colunas) > 3:
                            ids_disponiveis.append(colunas[3].text.strip())
                    logger.error(f"Relatório com ID {relatorio_id} não encontrado na lista.")
                    if ids_disponiveis:
                        logger.info(f"IDs disponíveis na tabela (primeiros 10): {ids_disponiveis[:10]}")
                    else:
                        logger.warning("Nenhum ID encontrado na tabela. A tabela pode estar vazia ou a estrutura mudou.")
                    raise RelatorioNaoEncontradoException(relatorio_id, ids_disponiveis)
            except TimeoutException as e:
                logger.error(f"Timeout ao encontrar tabela de relatórios: {e}")
                raise
            except Exception as e:
                logger.error(f"Erro ao procurar relatório na tabela: {e}")
                raise

            # 6️⃣ Verifica se o link de download está disponível
            try:
                link_download = alvo.find_element(By.CSS_SELECTOR, "td:nth-child(3) a")
                driver.execute_script("arguments[0].click();", link_download)
                logger.info(f"📥 Download iniciado para relatório ID {relatorio_id}")

                # 7️⃣ Espera o download terminar e verifica se o arquivo foi realmente salvo
                arquivo_baixado = esperar_download(pasta_temp, nome_arquivo)

                if not arquivo_baixado or not os.path.exists(arquivo_baixado):
                    raise FileNotFoundError(f"Arquivo {nome_arquivo} não foi encontrado após o download.")

                # 8️⃣ Move para o diretório final (sobrescreve se existir)
                destino_final = pasta_final / nome_arquivo
                if destino_final.exists():
                    destino_final.unlink()
                    logger.info(f"Arquivo existente removido: {destino_final}")

                shutil.move(str(arquivo_baixado), str(destino_final))
                logger.info(f"✅ Arquivo movido e sobrescrito em: {destino_final}")
                break  # 🔹 Download concluído, encerra o loop

            except NoSuchElementException:
                logger.warning(f"⏳ Relatório {relatorio_id} ainda não está pronto. "
                    f"Tentando novamente em {intervalo_baixar} minutos...")
                if tentativas >= max_tentativas:
                    logger.error(f"Limite de tentativas ({max_tentativas}) atingido.")
                    raise
                time.sleep(intervalo_baixar * 60)
                continue

            except ElementClickInterceptedException:
                logger.warning(f"⚠️ O botão de download está visível, mas não clicável ainda. "
                    f"Nova tentativa em {intervalo_baixar} minutos...")
                if tentativas >= max_tentativas:
                    logger.error(f"Limite de tentativas ({max_tentativas}) atingido.")
                    raise
                time.sleep(intervalo_baixar * 60)
                continue

            except Exception as e:
                logger.warning(f"⚠️ Erro inesperado ao baixar relatório {relatorio_id}: {type(e).__name__} → {e}")
                if tentativas >= max_tentativas:
                    logger.error(f"Limite de tentativas ({max_tentativas}) atingido.")
                    raise
                time.sleep(intervalo_baixar * 60)
                continue

        except TimeoutException as e:
            logger.error(f"Timeout durante tentativa de download: {e}")
            if tentativas >= max_tentativas:
                logger.error(f"Limite de tentativas ({max_tentativas}) atingido.")
                raise
            logger.info(f"🔁 Repetindo processo em {intervalo_baixar} minutos...")
            time.sleep(intervalo_baixar * 60)
            continue

        except RelatorioNaoEncontradoException as e:
            logger.error(f"⚠️ Relatório não encontrado (tentativa {tentativas}/{max_tentativas}): {e}")
            # Se o relatório não foi encontrado após várias tentativas, pode ter sido removido/expirado
            if tentativas >= max_tentativas:
                logger.error(f"Limite de tentativas ({max_tentativas}) atingido.")
                logger.error(f"O relatório ID {e.relatorio_id} não foi encontrado após {max_tentativas} tentativas.")
                logger.error("Isso pode indicar que o relatório foi removido ou expirou do sistema.")
                logger.error("Recomenda-se limpar o checkpoint e gerar um novo relatório.")
                raise
            logger.info(f"🔁 Tentando novamente em {intervalo_baixar} minutos...")
            time.sleep(intervalo_baixar * 60)
            continue
        except Exception as e:
            logger.error(f"⚠️ Erro durante tentativa de download: {e}")
            if tentativas >= max_tentativas:
                logger.error(f"Limite de tentativas ({max_tentativas}) atingido.")
                raise
            logger.info(f"🔁 Repetindo processo em {intervalo_baixar} minutos...")
            time.sleep(intervalo_baixar * 60)
            continue

    logger.info("✅ Download solicitado e concluído com sucesso.")
