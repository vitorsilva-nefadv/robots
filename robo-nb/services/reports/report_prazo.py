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
PASTA_RELATORIOS = os.getenv("DIR_PRAZOS")
if PASTA_RELATORIOS:
    # Remove aspas duplas do início e fim do caminho, se existirem
    PASTA_RELATORIOS = PASTA_RELATORIOS.strip('"').strip("'")
    os.makedirs(PASTA_RELATORIOS, exist_ok=True)
else:
    raise ValueError("Variável de ambiente DIR_PRAZOS não está definida")

# URLs do Relatório
FILTRO_URL = "https://reports.elawio.com.br/Relatorio/Filtros?idRelatorio=52519"
GERAR_URL = "https://reports.elawio.com.br/Relatorio/Filtrar"
DOWNLOAD_URL = "https://reports.elawio.com.br/Relatorio/Exportar?tipo=excel"

def gerar_relatorio_prazo(session):
    session.get(FILTRO_URL)

    payload_filtro = {
        "Id": "52519",
        # campos de data solicitados (usar mesmo intervalo nos dois)
        "datahoracompromisso": gerar_intervalo_datas(),  # id=130718
        "dataHoraCadastro": gerar_intervalo_datas(),  # id=133197

        "isExcel": "true",
        # Todas as checkboxes que estavam marcadas no form (enviamos como "on")
        "CheckCol_idProcesso": "on",
        "CheckCol_protocoloAtual": "on",
        "CheckCol_NPC": "on",
        "CheckCol_dataDistribuicaoEscritorio": "on",
        "CheckCol_ParteCliente": "on",
        "CheckCol_ParteAdversa": "on",
        "CheckCol_cpfCnpjAdverso": "on",
        "CheckCol_AdvAdverso": "on",
        "CheckCol_nomeEstado": "on",
        "CheckCol_nomeCidade": "on",
        "CheckCol_assunto": "on",
        "CheckCol_NumeroJurisdicao": "on",
        "CheckCol_nomeJuizado": "on",
        "CheckCol_ProcessoVirtual": "on",
        "CheckCol_nomeFase": "on",
        "CheckCol_nomeadvresponsavel": "on",
        "CheckCol_observacaoProcesso": "on",
        "CheckCol_nomeEstrategia": "on",
        "CheckCol_idCompromisso": "on",
        "CheckCol_nomeTipoCompromisso": "on",
        "CheckCol_nomeSubTipoCompromisso": "on",
        "CheckCol_StatusCompromisso": "on",
        "CheckCol_nomeStatus": "on",
        "CheckCol_local": "on",
        "CheckCol_nomesTipoAcao": "on",
        "CheckCol_datacompromisso": "on",
        "CheckCol_horacompromisso": "on",
        "CheckCol_observacaoPrazo": "on",
        "CheckCol_inicioContagemPrazo": "on",
        "CheckCol_prazoAutomatico": "on",
        "CheckCol_revisor": "on",
        "CheckCol_observacaoReenvioRevisao": "on",
        "CheckCol_ObservacaoReprovacao": "on",
        "CheckCol_responsavelCompromisso": "on",
        "CheckCol_DataHoraConclusaoPr": "on",
        "CheckCol_usuarioConclusao": "on",
        "CheckCol_observacaoConclusao": "on",
        "CheckCol_dataProtocolo": "on",
        "CheckCol_usuarioProtocolo": "on",
        "CheckCol_observacaoProtocolo": "on",
        "CheckCol_statusSugestao": "on",
        "CheckCol_tipoSugestao": "on",
        "CheckCol_observacaoCancelamento": "on",
        "CheckCol_DataCadastro": "on",
        "CheckCol_usuarioCadastro": "on",
        "CheckCol_dataHoraCancelamento": "on",
        "CheckCol_isProcessoEstrategico": "on",
        "CheckCol_valorCausa": "on",
    }

    response = session.post(GERAR_URL, data=payload_filtro)
    if response.status_code != 200:
        raise Exception("Falha ao gerar relatório 'Controladoria - Prazo'")
    logger.info("Relatório 'Controladoria - Prazo' solicitado, aguardando processamento...")
    
def baixar_relatorio_prazo(session):
    while True:
        if check_stop_flag():
            logger.info("STOP solicitado. Interrompendo download do relatório de prazo.")
            return
            
        response = session.get(DOWNLOAD_URL)
        if response.status_code == 200 and len(response.content) > 1000:
            break
        logger.info("Arquivo ainda não pronto, tentando novamente...")
        time.sleep(ESPERA_POLLING)

    caminho_arquivo = os.path.join(PASTA_RELATORIOS, "relatorio_prazo.xlsx")
    with open(caminho_arquivo, "wb") as f:
        f.write(response.content)

    logger.info(f"Excel baixado com sucesso: {caminho_arquivo}")
    total_linhas = contar_linhas_excel(caminho_arquivo)
    logger.info(f"Relatório 'Controladoria - Prazo' contém {total_linhas} linhas.")

