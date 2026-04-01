"""Servico para conexao com PostgreSQL e execucao de consultas."""

import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, SQL_QUERY

# Obter caminho do robo
_current_file = Path(__file__).resolve()
robot_path = str(_current_file.parent.parent.resolve())

# Usar logger com o mesmo nome que o main.py usa
logger = logging.getLogger("robot_robo-nb-cobcloud-r1_runtime")


def execute_query():
    """
    Conecta ao banco de dados PostgreSQL e executa a consulta SQL.

    Returns:
        pandas.DataFrame: DataFrame com os resultados da consulta

    Raises:
        Exception: Se houver erro na conexao ou execucao da query
    """
    engine = None

    try:
        logger.info(f"Conectando ao banco de dados: {DB_HOST}:{DB_PORT}/{DB_NAME}")

        connection_url = URL.create(
            "postgresql+psycopg2",
            username=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
        )
        engine = create_engine(connection_url)

        logger.info("Conexao estabelecida com sucesso.")

        # Executar query e carregar resultados em DataFrame
        logger.info("Executando consulta SQL...")
        with engine.connect() as conn:
            df = pd.read_sql_query(SQL_QUERY, conn)

        logger.info(f"Consulta executada. {len(df)} registros retornados.")

        return df

    except Exception as e:
        logger.error(f"Erro inesperado ao executar query: {e}")
        raise

    finally:
        if engine:
            try:
                engine.dispose()
                logger.debug("Conexao com banco de dados fechada.")
            except Exception as e:
                logger.debug(f"Erro ao fechar conexao (pode ser normal): {e}")
