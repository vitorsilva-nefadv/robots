# Robô CobCloud R2 — Consulta de Colaboradores

## Descrição
Este robô executa a consulta SQL informada para recuperar todos os colaboradores ativos da equipe `ACORDO JUR` diretamente da view `public.vi_202_tb_colaborador`.

## Configuração
1. Copie o `.env` (ou use as variáveis de ambiente do sistema) e atualize as credenciais do PostgreSQL se necessário.
2. Instale as dependências em um ambiente virtual:

```bash
pip install -r requirements.txt
```

## Execução

```bash
python main.py
```

Ao final, o robô gera um arquivo Parquet (ou XLSX) com os resultados e registra
no log o caminho do arquivo salvo.

## Estrutura
- `main.py`: Orquestra a execução, carrega variáveis de ambiente, atualiza status, dispara a consulta e gera o arquivo de saída.
- `services/database.py`: Conecta ao PostgreSQL e executa a query.
- `services/file_generator.py`: Converte o DataFrame para Parquet/XLSX.
- `api.py`: Expõe o endpoint FastAPI (`/run-once`) para acionamento via Laravel.
