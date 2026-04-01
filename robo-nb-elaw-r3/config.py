from pathlib import Path
import os
from dotenv import load_dotenv

# Carregar .env antes de acessar variáveis
# (Necessário porque config.py é importado antes de load_env() ser chamado no main.py)
# Usar caminho absoluto baseado no diretório do config.py para garantir que o .env seja encontrado
_current_file = Path(__file__).resolve()
_env_file = _current_file.parent / '.env'
if _env_file.exists():
    load_dotenv(_env_file, override=True)
else:
    # Fallback: tentar carregar do diretório atual (compatibilidade)
    load_dotenv()

# Nota: Variáveis de ambiente são carregadas via python-core (load_env) no main.py
# Este arquivo carrega o .env diretamente para garantir disponibilidade na importação

# Credenciais (padronizadas: USER e PASSWORD)
USER = os.getenv("USER")
PASSWORD = os.getenv("PASSWORD")

# URLs
URL_INICIAL = "https://sicredi.elaw.com.br/processoView.elaw"
URL_LOGOUT  = "https://sicredi.elaw.com.br/logout"
URL_LOGIN   = "https://sicredi.elaw.com.br/login.elaw"

# Execução
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"

# Nota: Variáveis de agendamento removidas (WORK_START_HOUR, WORK_END_HOUR, HOUR, MINUTE, INTERVALO_EXECUCAO)
# O agendamento é gerenciado pelo sistema externo

INTERVALO_BAIXAR = int(os.getenv("INTERVALO_BAIXAR", "5"))

# Tentativas de download
MAX_TENTATIVAS_DOWNLOAD = int(os.getenv("MAX_TENTATIVAS_DOWNLOAD", "10"))

# Arquivo/pastas
OUTPUT_NAME = os.getenv("OUTPUT_NAME", "relatorio_recebimentos.xlsx")
# FINAL_DIR é carregado dinamicamente no main.py via os.getenv("FINAL_DIR")

# Downloads temporários (relativo ao projeto)
DOWNLOADS_TEMP = Path.cwd() / "downloads_temp"

# Configurações de conversão Parquet
# DELETE_EXCEL_AFTER_PARQUET: Se deve deletar o arquivo Excel após converter para Parquet (default: true)
DELETE_EXCEL_AFTER_PARQUET = os.getenv("DELETE_EXCEL_AFTER_PARQUET", "true").lower() == "true"

# Validações leves
if not USER or not PASSWORD:
    raise RuntimeError("USER/PASSWORD não definidos no .env")

DOWNLOADS_TEMP.mkdir(parents=True, exist_ok=True)
