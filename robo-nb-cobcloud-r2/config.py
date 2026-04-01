import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROBOT_NAME = "CobCloud R2 - Colaboradores Ativos"

SQL_QUERY = """
SELECT *
FROM public.vi_202_tb_colaborador
WHERE equipe = 'ACORDO JUR'
  AND status = 'ATIVO';
"""

OUTPUT_NAME = os.getenv("OUTPUT_NAME", "colaboradores_ativos_acordo_jur")
OUTPUT_FORMAT = os.getenv("OUTPUT_FORMAT", "parquet").lower()
FINAL_DIR = Path(os.getenv("FINAL_DIR", ".")).expanduser()


def get_db_credentials() -> dict:
    """
    Retorna as credenciais do PostgreSQL lendo do ambiente.
    """
    return {
        "host": os.getenv("DB_HOST", "db-read.cobcloudapp.com"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME", "bdcobcloud"),
        "user": os.getenv("DB_USER", "nefadv"),
        "password": os.getenv("DB_PASSWORD", "6wsT@pVpF@ucU58c"),
    }


def validate_db_config(credentials: dict) -> None:
    missing = [key for key, value in credentials.items() if value in (None, "")]
    if missing:
        raise RuntimeError(f"Configurações faltando no .env: {', '.join(missing)}")

    if OUTPUT_FORMAT not in ["parquet", "xlsx"]:
        raise RuntimeError(
            f"Formato de saída inválido: {OUTPUT_FORMAT}. Use 'parquet' ou 'xlsx'"
        )

    FINAL_DIR.mkdir(parents=True, exist_ok=True)
