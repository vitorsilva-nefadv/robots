"""Serviço responsável por acessar o PostgreSQL e executar a consulta do robô."""
import logging

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from config import SQL_QUERY, get_db_credentials, validate_db_config

logger = logging.getLogger("robot_robo-nb-cobcloud-r2_runtime")


def execute_query() -> pd.DataFrame:
    """
    Conecta ao banco e retorna o resultado da consulta.
    """
    connection_info = get_db_credentials()
    validate_db_config(connection_info)

    logger.info(
        f"Conectando ao PostgreSQL {connection_info['host']}:{connection_info['port']}/{connection_info['dbname']}"
    )

    connection_url = URL.create(
        "postgresql+psycopg2",
        username=connection_info["user"],
        password=connection_info["password"],
        host=connection_info["host"],
        port=connection_info["port"],
        database=connection_info["dbname"],
    )

    try:
        engine = create_engine(connection_url)
        with engine.connect() as conn:
            logger.info("Conexão estabelecida com sucesso.")
            df = pd.read_sql_query(SQL_QUERY, conn)
            logger.info(f"Consulta executada. {len(df)} registros retornados.")
            return df
    except Exception as error:
        logger.exception(f"Erro ao executar consulta SQL: {error}")
        raise
    finally:
        try:
            engine.dispose()
        except Exception:
            pass