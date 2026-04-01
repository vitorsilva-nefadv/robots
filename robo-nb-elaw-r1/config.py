import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# Credenciais
USER = os.getenv("USER")
PASSWORD = os.getenv("PASSWORD")

# URLs
URL_INICIAL = "https://sicredi.elaw.com.br/processoView.elaw"
URL_LOGOUT = "https://sicredi.elaw.com.br/logout"
URL_LOGIN   = "https://sicredi.elaw.com.br/login.elaw"

# Execução
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
# Nota: WORK_START_HOUR, WORK_END_HOUR, HOUR, MINUTE, INTERVALO_EXECUCAO foram removidos
# O agendamento agora é feito pelo sistema de agendamentos do Gestor NB
# O intervalo entre execuções é controlado pelo campo "interval_between_executions" no agendamento

INTERVALO_BAIXAR   = int(os.getenv("INTERVALO_BAIXAR",   "5"))

# Tentativas de download
MAX_TENTATIVAS_DOWNLOAD = int(os.getenv("MAX_TENTATIVAS_DOWNLOAD", "10"))

# Arquivo/pastas
OUTPUT_NAME = os.getenv("OUTPUT_NAME", "relatorio_recebimentos.xlsx")
FINAL_DIR   = Path(os.getenv("FINAL_DIR", ".")).expanduser()

# Downloads temporários (relativo ao projeto)
DOWNLOADS_TEMP = Path.cwd() / "downloads_temp"

# Configurações de conversão Parquet
# DELETE_EXCEL_AFTER_PARQUET: Se deve deletar o arquivo Excel após converter para Parquet (default: true)
DELETE_EXCEL_AFTER_PARQUET = os.getenv("DELETE_EXCEL_AFTER_PARQUET", "true").lower() == "true"

# Validações leves
if not USER or not PASSWORD:
    raise RuntimeError("USER/PASSWORD não definidos no .env")

FINAL_DIR.mkdir(parents=True, exist_ok=True)
DOWNLOADS_TEMP.mkdir(parents=True, exist_ok=True)