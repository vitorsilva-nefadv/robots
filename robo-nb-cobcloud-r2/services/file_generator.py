"""
Serviço para geração de arquivos Parquet ou XLSX a partir de DataFrames.
"""
import logging
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger("robot_robo-nb-cobcloud-r2_runtime")


def generate_file(df: pd.DataFrame, output_format: str, output_dir: Path, output_name: str) -> str:
    """
    Gera arquivo Parquet ou XLSX a partir de um DataFrame.
    """
    if output_format not in ["parquet", "xlsx"]:
        raise ValueError(f"Formato não suportado: {output_format}. Use 'parquet' ou 'xlsx'")

    if output_format == "parquet":
        file_path = output_dir / f"{output_name}.parquet"
    else:
        file_path = output_dir / f"{output_name}.xlsx"

    logger.info(f"Gerando arquivo {output_format.upper()}: {file_path}")
    logger.info(f"Shape do DataFrame: {df.shape}")

    try:
        if output_format == "parquet":
            df_processed = _prepare_dataframe_for_parquet(df)
            df_processed.to_parquet(file_path, engine="pyarrow", index=False)
            logger.info(f"Arquivo Parquet criado com sucesso: {file_path}")
        else:
            df.to_excel(file_path, index=False, engine="openpyxl")
            logger.info(f"Arquivo Excel criado com sucesso: {file_path}")

        if file_path.exists() and file_path.stat().st_size > 0:
            return str(file_path)
        raise RuntimeError(f"Arquivo criado mas está vazio ou não existe: {file_path}")
    except Exception as error:
        logger.exception(f"Erro ao gerar arquivo {output_format}: {error}")
        raise


def _prepare_dataframe_for_parquet(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara DataFrame para conversão em Parquet, tratando tipos mistos.
    """
    df_processed = df.copy()

    for column in df_processed.columns:
        if df_processed[column].dtype == "object":
            non_null_values = df_processed[column].dropna()
            if len(non_null_values) == 0:
                continue
            types = {type(value).__name__ for value in non_null_values.head(100)}
            if len(types) > 1:
                logger.info(f"Coluna '{column}' com tipos mistos {types}. Convertendo para string.")
                df_processed[column] = df_processed[column].astype(str).replace("nan", np.nan)
            elif "int" in types or "float" in types:
                try:
                    df_processed[column] = pd.to_numeric(df_processed[column], errors="coerce")
                    logger.info(f"Coluna '{column}' convertida para numérico")
                except Exception:
                    df_processed[column] = df_processed[column].astype(str).replace("nan", np.nan)
                    logger.info(f"Coluna '{column}' convertida para string")

    return df_processed
