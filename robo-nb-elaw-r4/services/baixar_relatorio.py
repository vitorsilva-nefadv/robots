import glob
import os
import time
import shutil
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from services.utils import esperar_download
from config import FINAL_DIR, INTERVALO_BAIXAR, OUTPUT_NAME, DOWNLOADS_TEMP, MAX_TENTATIVAS_DOWNLOAD
import logging

# Configurar logger
# logger = logging.getLogger(f'robot_robo-nb-elaw-r1_runtime')
_current_file = Path(__file__).resolve()
robot_path = str(_current_file.parent.parent.resolve())
logger = logging.getLogger(f'robot_{Path(robot_path).name}_runtime')

def baixar_relatorio(driver, relatorio_id, pasta_final):
    """
    Acessa 'Meus relatórios', pesquisa e baixa o relatório pelo ID fornecido.
    Caso o arquivo ainda não esteja pronto, refaz TODO o processo a cada X minutos.
    O arquivo é baixado na pasta de downloads configurada no Chrome (DOWNLOADS_TEMP)
    e depois movido para o diretório final (sobrescrevendo se existir).
    """
    wait = WebDriverWait(driver, 30)

    # Garantir que a pasta de download exista (mesma usada no driver_factory)
    pasta_download = Path(DOWNLOADS_TEMP)  # Path, não string
    pasta_download.mkdir(parents=True, exist_ok=True)
    logger.info(f"Pasta de download: {pasta_download}")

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
                
                # Verificar se o menu realmente abriu (aguardar um pouco mais se necessário)
                logger.debug("Aguardando menu abrir...")
                time.sleep(1)
            except TimeoutException as e:
                logger.error(f"Timeout ao encontrar menu da maleta: {e}")
                logger.error("Tentando seletores alternativos...")
                # Tentar seletores alternativos
                try:
                    menu_btn = driver.find_element(By.CSS_SELECTOR, "li.notifications-item i.pi-briefcase")
                    menu_btn.click()
                    logger.info("Menu da maleta encontrado com seletor alternativo.")
                    time.sleep(2)
                except:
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
                logger.error(f"Timeout ao encontrar link 'Meus relatórios' após 45 segundos: {e}")
                logger.error("Tentando seletores alternativos...")
                # Tentar seletores alternativos
                try:
                    # Tentar por texto do link
                    meus_relatorios = driver.find_element(By.XPATH, "//a[contains(text(), 'Meus relatórios')]")
                    driver.execute_script("arguments[0].click();", meus_relatorios)
                    logger.info("Link 'Meus relatórios' encontrado com seletor alternativo (texto).")
                    time.sleep(2)
                except:
                    # Tentar por href parcial
                    try:
                        meus_relatorios = driver.find_element(By.XPATH, "//a[contains(@href, 'userElawReportRequestList')]")
                        driver.execute_script("arguments[0].click();", meus_relatorios)
                        logger.info("Link 'Meus relatórios' encontrado com seletor alternativo (href parcial).")
                        time.sleep(2)
                    except Exception as e2:
                        logger.error(f"Falha ao encontrar link 'Meus relatórios' com todos os seletores: {e2}")
                        logger.error("Verificando HTML da página para debug...")
                        try:
                            page_source_snippet = driver.page_source[:1000]
                            logger.debug(f"HTML da página (primeiros 1000 chars): {page_source_snippet}")
                        except:
                            pass
                        raise
            except Exception as e:
                logger.error(f"Erro ao clicar em 'Meus relatórios': {e}")
                raise

            # 4️⃣ Clica em "Pesquisar"
            def _clica_pesquisar():
                logger.info("Procurando botão de pesquisa...")
                try:
                    btn_pesquisar = wait.until(EC.element_to_be_clickable((By.ID, "btnPesquisar")))
                    driver.execute_script("arguments[0].click();", btn_pesquisar)
                    logger.info("🔎 Pesquisa disparada.")
                    time.sleep(3)
                except TimeoutException as e:
                    logger.error(f"Timeout ao encontrar botão de pesquisa: {e}")
                    raise
                except Exception as e:
                    logger.error(f"Erro ao clicar no botão de pesquisa: {e}")
                    raise

            _clica_pesquisar()

            # 5️⃣ Procura o relatório na tabela pelo ID
            download_relatorio_anchor = None
            logger.info(f"Procurando relatório com ID {relatorio_id} na tabela...")
            try:
                tabela = wait.until(EC.presence_of_element_located((By.ID, "tableElawReportRequest_data")))
                linhas = tabela.find_elements(By.TAG_NAME, "tr")
                logger.info(f"Encontradas {len(linhas)} linhas na tabela")

                status_relatorio = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"tr[data-rk='{relatorio_id}'] > :nth-child(2) > img")))
                if not status_relatorio.get_attribute("title") == "Processado":
                    logger.info("Relatório não processado, aguardando 5 minutos")
                    time.sleep(5 * 60)
                    driver.refresh()
                    # Caso o relatório não tenha sido processado, recomece os passos novamente
                    return baixar_relatorio(driver, relatorio_id, pasta_final)

                download_relatorio_anchor = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, f"tr[data-rk='{relatorio_id}'] > :nth-child(3) > a")))
                
                """
                alvo = None
                for idx, linha in enumerate(linhas):
                    colunas = linha.find_elements(By.TAG_NAME, "td")
                    if len(colunas) > 3:
                        id_celula = colunas[3].text.strip()
                        logger.debug(f"Linha {idx}: ID encontrado = '{id_celula}'")
                        if id_celula == relatorio_id:
                            alvo = linha
                            logger.info(f"✅ Relatório encontrado na linha {idx}")
                            break

                if not alvo:
                    # Listar IDs encontrados para debug
                    ids_encontrados = []
                    for linha in linhas[:10]:  # Limitar a 10 para não poluir o log
                        colunas = linha.find_elements(By.TAG_NAME, "td")
                        if len(colunas) > 3:
                            ids_encontrados.append(colunas[3].text.strip())
                    logger.error(f"Relatório com ID {relatorio_id} não encontrado. IDs encontrados (primeiros 10): {ids_encontrados}")
                    raise Exception(f"❌ Relatório com ID {relatorio_id} não encontrado na lista.")
                """
            except TimeoutException as e:
                logger.error(f"Timeout ao encontrar tabela de relatórios: {e}")
                raise
            except Exception as e:
                logger.error(f"Erro ao procurar relatório na tabela: {e}")
                raise

            """
            # 6️⃣ Verifica se o link de download está disponível
            logger.info("Verificando se link de download está disponível...")
            try:
                links = alvo.find_elements(By.CSS_SELECTOR, "td:nth-child(3) a")
                logger.info(f"Encontrados {len(links)} link(s) de download")

                if not links:
                    # Não tem link ainda → relatório não pronto
                    logger.warning(
                        f"⏳ Relatório {relatorio_id} ainda não está pronto. "
                        f"Tentando novamente em {INTERVALO_BAIXAR} minutos..."
                    )
                    time.sleep(INTERVALO_BAIXAR * 60)
                    continue
            except Exception as e:
                logger.error(f"Erro ao verificar links de download: {e}")
                raise
            """

            # 7️⃣ Link disponível → clica para baixar
            logger.info("Clicando no link de download...")
            try:
                # link_download = links[0]
                link_download = download_relatorio_anchor
                driver.execute_script("arguments[0].click();", link_download)
                logger.info(f"📥 Download iniciado para relatório ID {relatorio_id}")
            except Exception as e:
                logger.error(f"Erro ao clicar no link de download: {e}")
                raise

            # Aguardar download
            logger.info("Aguardando o download")
            time.sleep(30)

            # Obter nome download
            files = glob.glob(os.path.join(pasta_download, '*'))
            files.sort(key=os.path.getmtime)
            newest_file = files[-1]
            output_name = ""            

            if relatorio_id in newest_file:
                logger.info(f"Relatório baixado em: {newest_file}")
                print(f"Relatório baixado em: {newest_file}")
                output_name = Path(newest_file.replace(".crdownload", "")).name
            else:
                print("Falha no download do relatorio")
                logger.error("Falha no download do relatorio")
                return
            
            arquivo_baixado = pasta_download / output_name

            # 8️⃣ Espera o download terminar na pasta configurada do Chrome
            # logger.info(f"Aguardando conclusão do download na pasta: {pasta_download}")
            # try:
            #     arquivo_baixado = esperar_download(pasta_download, Path(FINAL_DIR).joinpath(output_name))
            #     logger.info(f"✅ Download concluído: {arquivo_baixado}")
            # except TimeoutError as e:
            #     logger.error(f"Timeout aguardando download: {e}")
            #     raise
            # except Exception as e:
            #     logger.error(f"Erro ao aguardar download: {e}")
            #     raise

            # 9️⃣ Move para o diretório final (sobrescreve se existir)
            logger.info(f"Movendo arquivo para diretório final: {pasta_final}")

            try:
                # Garantir que pasta_final seja um Path
                
                pasta_final = Path(pasta_final)
                if isinstance(pasta_final, str):
                    pasta_final = Path(pasta_final)
                elif not isinstance(pasta_final, Path):
                    pasta_final = Path(str(pasta_final))
                
                # Garantir que o diretório existe
                pasta_final.mkdir(parents=True, exist_ok=True)
                
                destino_final = pasta_final / output_name
                print(f"Destino final em: {destino_final}")
                if destino_final.exists():
                    logger.info(f"Arquivo existente será sobrescrito: {destino_final}")
                    destino_final.unlink()

                shutil.move(str(arquivo_baixado), str(destino_final))
                logger.info(f"✅ Arquivo movido e sobrescrito em: {destino_final}")
                logger.info("✅ Download solicitado e concluído com sucesso.")
                return output_name  # Sucesso - sai da função
            except Exception as e:
                logger.exception(f"Erro ao mover arquivo: {e}")
                raise

        except TimeoutException as e:
            logger.exception(f"Timeout durante tentativa de download: {e}")
            if tentativas >= max_tentativas:
                logger.error(f"Limite de tentativas ({max_tentativas}) atingido. Abortando download.")
                raise
            logger.info(f"🔁 Repetindo processo em {INTERVALO_BAIXAR} minutos...")
            time.sleep(INTERVALO_BAIXAR * 60)
        except Exception as e:
            logger.exception(f"⚠️ Erro durante tentativa de download: {e}")
            if tentativas >= max_tentativas:
                logger.error(f"Limite de tentativas ({max_tentativas}) atingido. Abortando download.")
                raise
            logger.info(f"🔁 Repetindo processo em {INTERVALO_BAIXAR} minutos...")
            time.sleep(INTERVALO_BAIXAR * 60)

    # Se chegou aqui, esgotou as tentativas
    raise Exception(f"Falha ao baixar relatório após {max_tentativas} tentativas")
