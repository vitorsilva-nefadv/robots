import sys
import time
import os
import msvcrt  # só funciona no Windows
import pandas as pd
from datetime import datetime
from services.logger import logger

def gerar_intervalo_datas():
    hoje = datetime.now()
    
    # Ler data de início do .env, se não estiver definida, usar primeiro dia do ano
    data_inicio_env = os.getenv("DATA_INICIO_RELATORIO", "").strip()
    
    if data_inicio_env:
        # Se a data estiver no formato DD/MM/YYYY ou DD/MM, usar ela
        # Se estiver no formato DD/MM, adicionar o ano atual
        partes = data_inicio_env.split("/")
        if len(partes) == 2:
            # Formato DD/MM - adicionar ano atual
            data_inicio = f"{partes[0]}/{partes[1]}/{hoje.year}"
        elif len(partes) == 3:
            # Formato DD/MM/YYYY - usar como está
            data_inicio = data_inicio_env
        else:
            # Formato inválido, usar padrão
            data_inicio = f"01/01/{hoje.year}"
    else:
        # Se não estiver definida, usar primeiro dia do ano (comportamento padrão)
        data_inicio = f"01/01/{hoje.year}"
    
    data_fim = hoje.strftime("%d/%m/%Y")
    return f"{data_inicio} - {data_fim}"

def contar_linhas_excel(caminho_arquivo):
    try:
        # Carrega apenas a primeira aba para contar as linhas
        df = pd.read_excel(caminho_arquivo, engine="openpyxl")
        total_linhas = len(df)
        return total_linhas
    except Exception as e:
        logger.error(f"Erro ao contar linhas com pandas: {e}")
        return 0
    
def perguntar_com_timeout(pergunta, timeout=15):
    """Pergunta ao usuário mas continua se não houver resposta em X segundos"""
    sys.stdout.write(pergunta)
    sys.stdout.flush()

    inicio = time.time()
    resposta = ""

    while True:
        if msvcrt.kbhit():  # se alguma tecla foi pressionada
            char = msvcrt.getche()
            if char in [b"\r", b"\n"]:  # enter
                break
            else:
                resposta += char.decode("utf-8", errors="ignore")
        if time.time() - inicio > timeout:
            print("\n⏰ Tempo esgotado, seguindo como 'N'")
            return None
        time.sleep(0.1)

    return resposta.strip().lower()    