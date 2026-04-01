"""
Serviço para geração de arquivos Parquet ou XLSX a partir de DataFrames.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import logging

# Obter caminho do robô
_current_file = Path(__file__).resolve()
robot_path = str(_current_file.parent.parent.resolve())

# Usar logger com o mesmo nome que o main.py usa
logger = logging.getLogger(f'robot_robo-nb-cobcloud-r1_runtime')


def generate_file(df: pd.DataFrame, output_format: str, output_dir: Path, output_name: str) -> str:
    """
    Gera arquivo Parquet ou XLSX a partir de um DataFrame.
    
    Args:
        df (pd.DataFrame): DataFrame com os dados
        output_format (str): Formato de saída ('parquet' ou 'xlsx')
        output_dir (Path): Diretório onde salvar o arquivo
        output_name (str): Nome base do arquivo (sem extensão)
    
    Returns:
        str: Caminho completo do arquivo gerado
    
    Raises:
        ValueError: Se o formato não for suportado
        Exception: Se houver erro na geração do arquivo
    """
    if output_format not in ["parquet", "xlsx"]:
        raise ValueError(f"Formato não suportado: {output_format}. Use 'parquet' ou 'xlsx'")
    
    # Determinar extensão e caminho completo
    if output_format == "parquet":
        file_path = output_dir / f"{output_name}.parquet"
    else:
        file_path = output_dir / f"{output_name}.xlsx"
    
    logger.info(f"Gerando arquivo {output_format.upper()}: {file_path}")
    logger.info(f"Shape do DataFrame: {df.shape}")
    logger.info(f"Colunas: {list(df.columns)}")
    
    try:
        if output_format == "parquet":
            # Preparar DataFrame para Parquet
            df_processed = _prepare_dataframe_for_parquet(df)
            
            # Gerar arquivo Parquet
            df_processed.to_parquet(file_path, engine="pyarrow", index=False)
            logger.info(f"✅ Arquivo Parquet criado com sucesso: {file_path}")
            
        else:  # xlsx
            # Gerar arquivo Excel
            df.to_excel(file_path, index=False, engine='openpyxl')
            logger.info(f"✅ Arquivo Excel criado com sucesso: {file_path}")
        
        # Verificar se o arquivo foi criado
        if file_path.exists() and file_path.stat().st_size > 0:
            file_size_mb = file_path.stat().st_size / (1024 * 1024)
            logger.info(f"Arquivo criado: {file_path} ({file_size_mb:.2f} MB)")
            return str(file_path)
        else:
            raise Exception(f"Arquivo criado mas está vazio ou não existe: {file_path}")
    
    except Exception as e:
        logger.exception(f"Erro ao gerar arquivo {output_format}: {e}")
        raise


def _prepare_dataframe_for_parquet(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara DataFrame para conversão em Parquet, tratando tipos mistos.
    
    Args:
        df (pd.DataFrame): DataFrame original
    
    Returns:
        pd.DataFrame: DataFrame preparado
    """
    df_processed = df.copy()
    
    # Identificar e converter colunas object com tipos mistos
    for col in df_processed.columns:
        if df_processed[col].dtype == 'object':
            # Verificar se a coluna tem tipos mistos (int e string/bytes)
            non_null_values = df_processed[col].dropna()
            if len(non_null_values) > 0:
                # Verificar se há tipos diferentes (int, str, bytes, etc)
                types = set(type(v).__name__ for v in non_null_values.head(100))
                if len(types) > 1:
                    logger.info(f"Coluna '{col}' tem tipos mistos: {types}. Convertendo para string...")
                    # Converter para string para evitar problemas com PyArrow
                    df_processed[col] = df_processed[col].astype(str).replace('nan', np.nan)
                elif 'int' in types or 'float' in types:
                    # Se tiver apenas números, tentar converter para numérico
                    try:
                        df_processed[col] = pd.to_numeric(df_processed[col], errors='coerce')
                        logger.info(f"Coluna '{col}' convertida para numérico")
                    except:
                        df_processed[col] = df_processed[col].astype(str).replace('nan', np.nan)
                        logger.info(f"Coluna '{col}' convertida para string (não pôde ser numérico)")
    
    return df_processed
