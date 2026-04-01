import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

# Configurações do banco de dados PostgreSQL
DB_HOST = os.getenv("DB_HOST", "db-read.cobcloudapp.com")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "bdcobcloud")
DB_USER = os.getenv("DB_USER", "nefadv")
DB_PASSWORD = os.getenv("DB_PASSWORD", "6wsT@pVpF@ucU58c")
DATA_INICIO_RELATORIO = os.getenv("DATA_INICIO_RELATORIO", "01/10/2025")

# Query SQL
SQL_QUERY = f"""
SELECT
    o.processo AS "PROCESSO",

    /* CARTEIRA / CREDOR (CODIGO + RAZAO SOCIAL) */
    LPAD(cr.codigo::text, 5, '0') || ' | ' || cr.razaosocial
        AS "CARTEIRA/CREDOR",

    d.cnpj AS "CNPJ/CPF",
    COALESCE(d.fantasia, d.razaosocial) AS "DEVEDOR",
    d.end_cidade AS "CIDADE",
    d.end_uf AS "UF",

    o.datacad::date AS "DATA OCORRÊNCIA",
    o.horainicial AS "HORA INICIAL",
    o.horafinal AS "HORA FINAL",

    o.segundostotal AS "SEGUNDOS TOTAL",
    o.tempototal AS "TEMPO TOTAL",

    o.anotaint AS "HISTÓRICO INTERNO",
    o.anotaext AS "HISTÓRICO EXTERNO",

    o.operador AS "CADASTRADO POR",
    o.operadortipo AS "TIPO DE USUÁRIO",

    o.codstatus || ' - ' || o.descstatus AS "STATUS",

    COALESCE(
        MAX(CASE WHEN f.whatsapp IS TRUE THEN f.fone END),
        MAX(CASE WHEN f.hot_number = 1 THEN f.fone END),
        MAX(f.fone)
    ) AS "TELEFONE",

    cd.credor_nome,
	cd.processo,
	cd.status_cod, 
	cd.status_desc,
	cd.cobrador,
	cd.iddevedor,
	cd.data_distribuicao,
    col.codigo           AS codigo_funcionario,
    col.nome             AS nome_funcionario,
	col.status,
	col.perfil,
    col.equipe

FROM public.vi_202_tb_ocorrencias o

JOIN public.vi_202_control_desk cd
  ON cd.processo  = o.processo
 AND cd.idcredor  = o.idcredor
 AND cd.iddevedor = o.iddevedor

INNER JOIN public.vi_202_tb_credor cr
        ON cr.id = o.idcredor
       AND cr.grupo = 'ACORDO JUDICIAL'

INNER JOIN public.vi_202_tb_devedor d
        ON d.id = o.iddevedor

LEFT JOIN public.vi_202_tb_devedor_fones f
       ON f.iddevedor = d.id
      AND f.status = 'ATIVO'

LEFT JOIN public.vi_202_tb_colaborador col
       ON col.ac_login = o.operador
      AND col.idempresa = o.idempresa

WHERE o.datacad::date BETWEEN
      to_date('{DATA_INICIO_RELATORIO}', 'DD/MM/YYYY')
  AND current_date

GROUP BY
    o.processo,
    LPAD(cr.codigo::text, 5, '0'),
    cr.razaosocial,
    d.cnpj,
    d.fantasia,
    d.razaosocial,
    d.end_cidade,
    d.end_uf,
    o.datacad,
    o.horainicial,
    o.horafinal,
    o.segundostotal,
    o.tempototal,
    o.anotaint,
    o.anotaext,
    o.operador,
    o.operadortipo,
    o.codstatus,
    o.descstatus,
    cd.credor_nome,
	cd.processo,
	cd.status_cod, 
	cd.status_desc,
	cd.cobrador,
	cd.iddevedor,
	cd.data_distribuicao,
    col.codigo,
    col.nome,
    col.status,
	col.perfil,
    col.equipe

ORDER BY o.datacad DESC, o.horainicial DESC;
"""

# Arquivo/pastas
OUTPUT_NAME = os.getenv("OUTPUT_NAME", "relatorio_ocorrencias")
OUTPUT_FORMAT = os.getenv("OUTPUT_FORMAT", "parquet").lower()  # parquet ou xlsx
FINAL_DIR = Path(os.getenv("FINAL_DIR", ".")).expanduser()

# Validações
if not DB_HOST or not DB_NAME or not DB_USER or not DB_PASSWORD:
    raise RuntimeError("Configurações do banco de dados não definidas no .env")

if OUTPUT_FORMAT not in ["parquet", "xlsx"]:
    raise RuntimeError(f"Formato de saída inválido: {OUTPUT_FORMAT}. Use 'parquet' ou 'xlsx'")

FINAL_DIR.mkdir(parents=True, exist_ok=True)
