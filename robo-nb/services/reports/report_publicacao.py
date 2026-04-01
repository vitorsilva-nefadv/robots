import time
import os
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
import pandas as pd
from openpyxl import load_workbook
from config import ESPERA_POLLING
from services.utils import gerar_intervalo_datas, contar_linhas_excel
from services.logger import logger
from python_core.process_manager.flags import check_stop_flag

# Pasta de relatórios
PASTA_RELATORIOS = os.getenv("DIR_PUBLICACOES")
if PASTA_RELATORIOS:
    # Remove aspas duplas ou simples do início e fim do caminho
    PASTA_RELATORIOS = PASTA_RELATORIOS.strip('"').strip("'")
    os.makedirs(PASTA_RELATORIOS, exist_ok=True)
else:
    raise ValueError("Variável de ambiente DIR_PUBLICACOES não está definida")

# URLs do Relatório
FILTRO_URL = "https://reports.elawio.com.br/Relatorio/Filtros?idRelatorio=52525"
GERAR_URL = "https://reports.elawio.com.br/Relatorio/Filtrar"
DOWNLOAD_URL = "https://reports.elawio.com.br/Relatorio/Exportar?tipo=excel"

def gerar_relatorio_publicacao(session):
    session.get(FILTRO_URL)

    payload_filtro = {
        "Id": "52525",
        "DataPublicacao": gerar_intervalo_datas(),
        "isExcel": "True",
        "CheckCol_DataDiario": "on",
        "CheckCol_dataHoraRecebimento": "on",
        "CheckCol_ClassificacaoPublicacao": "on",
        "CheckCol_NumProcesso": "on",
        "CheckCol_NPC": "on",
        "CheckCol_IDPublicacao": "on",
        "CheckCol_IdProcesso": "on",
        "CheckCol_idPublicacaoDestaque": "on",
        "CheckCol_Diario": "on",
        "CheckCol_ResponsavelPublicacao": "on",
        "CheckCol_StatusPublicacao": "on",
        "CheckCol_Observacao": "on",
        "CheckCol_Conteudo": "on",
        "CheckCol_nomeEncontrado": "on",
        "CheckCol_dataHoraTratamento": "on",
        "CheckCol_usuarioTratamento": "on",
        "CheckCol_dataHoraProvidencia": "on",
        "CheckCol_DataHoraProvidenciaIntermediario": "on",
        "CheckCol_usuarioProvidencia": "on",
        "CheckCol_DetalheProvidenciaPublicacao": "on",
        "CheckCol_IsIntimacaoEletronica": "on",
        "CheckCol_ufestado": "on",
        "CheckCol_PessoaProvidencia": "on",
        "CheckCol_DataHoraPrimeiraProvidencia": "on",
        "CheckCol_valorCausa": "on",
        "CheckCol_nomeTipoAcao": "on",
        "CheckCol_nomeTipoMarcacao": "on"
    }

    response = session.post(GERAR_URL, data=payload_filtro)
    if response.status_code != 200:
        raise Exception("Falha ao gerar relatório 'Controladoria - Publicação'")
    logger.info("Relatório 'Controladoria - Publicação' solicitado, aguardando processamento...")

def baixar_relatorio_publicacao(session):
    while True:
        if check_stop_flag():
            logger.info("STOP solicitado. Interrompendo download do relatório de publicação.")
            return
            
        response = session.get(DOWNLOAD_URL)
        if response.status_code == 200 and len(response.content) > 1000:
            break
        logger.info("Arquivo ainda não pronto, tentando novamente...")
        time.sleep(ESPERA_POLLING)

    caminho_arquivo = os.path.join(PASTA_RELATORIOS, "relatorio_publicacao.xlsx")

    while True:
        if check_stop_flag():
            logger.info("STOP solicitado. Interrompendo salvamento do relatório de publicação.")
            return
            
        try:
            with open(caminho_arquivo, "wb") as f:
                f.write(response.content)
            logger.info(f"Excel baixado com sucesso: {caminho_arquivo}")
            break
        except PermissionError:
            logger.info(f"Arquivo {caminho_arquivo} está em uso. Tentando novamente em 5 segundos...")
            time.sleep(5)

    total_linhas = contar_linhas_excel(caminho_arquivo)
    logger.info(f"Relatório 'Controladoria - Publicação' contém {total_linhas} linhas.")
