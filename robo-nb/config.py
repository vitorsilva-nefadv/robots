import os
import sys
from pathlib import Path

# Obter caminhos absolutos baseados no arquivo atual
_current_file = Path(__file__).resolve()
_robots_dir = _current_file.parent.parent  # robots/
core_path = _robots_dir / 'python-core'
core_path_abs = core_path.resolve()

# Adicionar python-core ao path (usando caminho absoluto)
if str(core_path_abs) not in sys.path:
    sys.path.insert(0, str(core_path_abs))

from python_core.env_manager.env_loader import load_env

# Obter caminho absoluto do diretório do robô (onde está o .env)
robot_path = str(_current_file.parent.resolve())

# Carregar .env do diretório do robô ANTES de ler qualquer variável
# Isso garante que todas as variáveis venham do .env da pasta do robô
env_loader = load_env(robot_path)

# Agora ler as variáveis do ambiente (que foram carregadas do .env)
ESPERA_POLLING = int(os.getenv("ESPERA_POLLING", 2))

LOGIN_URL = os.getenv("LOGIN_URL")
LOGOUT_URL = os.getenv("LOGOUT_URL")

PAYLOAD_LOGIN = {
    "CodCliente": os.getenv("COD_CLIENTE"),
    "criptoId": os.getenv("CRIPTO_ID"),
    "pass": os.getenv("PASSWORD"),
    "Global_Escritorio": os.getenv("GLOBAL_ESCRITORIO"),
    "Global_UsuarioLogado": os.getenv("GLOBAL_USUARIO_LOGADO"),
}

# Configurações de conversão Parquet
# DELETE_EXCEL_AFTER_PARQUET: Se deve deletar o arquivo Excel após converter para Parquet (default: true)
DELETE_EXCEL_AFTER_PARQUET = os.getenv("DELETE_EXCEL_AFTER_PARQUET", "true").lower() == "true"