import os
import pandas as pd
import numpy as np
from pathlib import Path
import logging

logger = logging.getLogger('robot_robo-nb_runtime')


def convert_excel_to_parquet(
    excel_path: str,
    delete_original: bool = True,
    engine: str = "pyarrow"
) -> str:
    """
    Converte um arquivo Excel para Parquet.
    Trata tipos mistos convertendo colunas object problemáticas para string.
    
    Args:
        excel_path (str): Caminho do arquivo Excel
        delete_original (bool): Remove o Excel após conversão (apenas se Parquet for criado com sucesso)
        engine (str): Engine do parquet (default: pyarrow)
    
    Returns:
        str: Caminho do arquivo parquet gerado
    
    Raises:
        FileNotFoundError: Se o arquivo Excel não for encontrado
        Exception: Se houver erro na conversão
    """
    excel_path = Path(excel_path)

    if not excel_path.exists():
        raise FileNotFoundError(f"Arquivo Excel não encontrado: {excel_path}")

    parquet_path = excel_path.with_suffix(".parquet")

    # Leitura do Excel
    logger.info(f"Lendo arquivo Excel: {excel_path}")
    df = pd.read_excel(excel_path)
    
    logger.info(f"Shape do DataFrame: {df.shape}")
    logger.info(f"Colunas: {list(df.columns)}")

    # Identificar e converter colunas object com tipos mistos
    for col in df.columns:
        if df[col].dtype == 'object':
            # Verificar se a coluna tem tipos mistos (int e string/bytes)
            non_null_values = df[col].dropna()
            if len(non_null_values) > 0:
                # Verificar se há tipos diferentes (int, str, bytes, etc)
                types = set(type(v).__name__ for v in non_null_values.head(100))
                if len(types) > 1:
                    logger.info(f"Coluna '{col}' tem tipos mistos: {types}. Convertendo para string...")
                    # Converter para string para evitar problemas com PyArrow
                    df[col] = df[col].astype(str).replace('nan', np.nan)
                elif 'int' in types or 'float' in types:
                    # Se tiver apenas números, tentar converter para numérico
                    try:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                        logger.info(f"Coluna '{col}' convertida para numérico")
                    except:
                        df[col] = df[col].astype(str).replace('nan', np.nan)
                        logger.info(f"Coluna '{col}' convertida para string (não pôde ser numérico)")

    # Escrita Parquet
    logger.info(f"Convertendo para Parquet: {parquet_path}")
    parquet_created = False
    
    try:
        df.to_parquet(parquet_path, engine=engine, index=False)
        # Verificar se o arquivo foi criado com sucesso
        if parquet_path.exists() and parquet_path.stat().st_size > 0:
            logger.info(f"✅ Arquivo Parquet criado com sucesso: {parquet_path}")
            parquet_created = True
        else:
            raise Exception(f"Arquivo Parquet criado mas está vazio ou não existe: {parquet_path}")
    except Exception as e:
        logger.error(f"Erro ao converter para Parquet: {e}")
        # Tentar novamente convertendo todas as colunas object para string
        logger.info("Tentando novamente convertendo todas as colunas object para string...")
        try:
            for col in df.columns:
                if df[col].dtype == 'object':
                    df[col] = df[col].astype(str).replace('nan', np.nan)
            df.to_parquet(parquet_path, engine=engine, index=False)
            # Verificar se o arquivo foi criado com sucesso
            if parquet_path.exists() and parquet_path.stat().st_size > 0:
                logger.info(f"✅ Arquivo Parquet criado com sucesso (após conversão forçada): {parquet_path}")
                parquet_created = True
            else:
                raise Exception(f"Arquivo Parquet criado mas está vazio ou não existe: {parquet_path}")
        except Exception as e2:
            logger.error(f"Erro na segunda tentativa de conversão: {e2}")
            # Se ainda falhou, re-raise a exceção original
            raise e

    # Remoção do Excel original APENAS se o Parquet foi criado com sucesso
    if delete_original and parquet_created:
        if parquet_path.exists() and parquet_path.stat().st_size > 0:
            logger.info(f"✅ Parquet verificado. Removendo arquivo Excel original: {excel_path}")
            excel_path.unlink()
            logger.info(f"✅ Arquivo Excel removido com sucesso")
        else:
            logger.warning(f"⚠️ Parquet não encontrado ou vazio. Mantendo arquivo Excel: {excel_path}")
    elif delete_original and not parquet_created:
        logger.warning(f"⚠️ Conversão para Parquet falhou. Mantendo arquivo Excel: {excel_path}")

    if not parquet_created:
        raise Exception("Falha ao criar arquivo Parquet. Arquivo Excel preservado.")

    return str(parquet_path)

