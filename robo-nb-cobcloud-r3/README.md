# Robô CobCloud R3 — Control Desk

## Descrição
Este robô executa a consulta SQL da view `public.vi_202_control_desk` e gera
um arquivo Parquet (ou XLSX) com os resultados.

## Configuração
1. Ajuste o `.env` com as credenciais do PostgreSQL, se necessário.
2. Instale as dependências:

```bash
pip install -r requirements.txt
```

## Execução

```bash
python main.py
```

## Estrutura
- `main.py`: Orquestra a execução e gera o arquivo de saída.
- `services/database.py`: Conecta ao PostgreSQL e executa a query.
- `services/file_generator.py`: Converte o DataFrame para Parquet/XLSX.
- `api.py`: API FastAPI com endpoint `/run-once`.
