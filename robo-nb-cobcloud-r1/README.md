# Robô CobCloud R1 - Relatórios de Ocorrências

## Descrição

Robô que conecta ao banco de dados PostgreSQL do CobCloud, executa uma consulta SQL para obter dados de ocorrências e gera um arquivo em formato Parquet ou XLSX conforme configurado.

## Funcionalidades

- Conecta ao banco de dados PostgreSQL do CobCloud
- Executa consulta SQL para obter ocorrências do ano atual
- Gera arquivo de saída em formato Parquet ou XLSX
- Suporta configuração via variáveis de ambiente

## Configuração

### 1. Variáveis de Ambiente

Copie o arquivo `.env` e configure as seguintes variáveis:

```env
# Configurações do banco de dados PostgreSQL
DB_HOST=db-read.cobcloudapp.com
DB_PORT=5432
DB_NAME=bdcobcloud
DB_USER=nefadv
DB_PASSWORD=sua_senha_aqui

# Configurações de saída
OUTPUT_NAME=relatorio_ocorrencias
OUTPUT_FORMAT=parquet  # ou 'xlsx'
FINAL_DIR=.  # Diretório onde salvar o arquivo
```

### 2. Instalação de Dependências

```bash
cd robots/robo-nb-cobcloud-r1
pip install -r requirements.txt
```

## Execução

### Execução Direta

```bash
python main.py
```

### Via API

```bash
python api.py
```

A API estará disponível em `http://localhost:8004`

## Estrutura

```
robo-nb-cobcloud-r1/
├── main.py              # Script principal
├── api.py               # API FastAPI
├── config.py            # Configurações
├── services/            # Serviços específicos
│   ├── database.py      # Conexão e consulta ao banco
│   └── file_generator.py # Geração de arquivos
├── .env                 # Variáveis de ambiente
├── requirements.txt     # Dependências
└── README.md           # Esta documentação
```

## Consulta SQL

O robô executa uma consulta que retorna ocorrências do ano atual, incluindo:

- Processo
- Carteira/Credor
- CNPJ/CPF do devedor
- Dados do devedor (nome, cidade, UF)
- Data e hora da ocorrência
- Tempo total
- Históricos interno e externo
- Operador e tipo de usuário
- Status
- Telefone

## Formato de Saída

O formato de saída pode ser configurado via variável `OUTPUT_FORMAT`:

- `parquet`: Arquivo Parquet (recomendado para grandes volumes de dados)
- `xlsx`: Arquivo Excel (mais compatível com ferramentas de planilha)

## Logs

Os logs são salvos automaticamente em:
- `logs/runtime.log` - Log principal
- `logs/error.log` - Log de erros

## Status

O status do robô é atualizado automaticamente em `status.json` e pode ser consultado via API:

```bash
GET http://localhost:8004/status
```

## Troubleshooting

### Erro de conexão com banco de dados

Verifique se:
- As credenciais no `.env` estão corretas
- O servidor PostgreSQL está acessível
- A porta 5432 está aberta no firewall

### Erro ao gerar arquivo Parquet

- Verifique se o `pyarrow` está instalado corretamente
- Se houver colunas com tipos mistos, o robô tentará converter automaticamente

### Arquivo não é gerado

- Verifique as permissões do diretório `FINAL_DIR`
- Verifique se há espaço em disco suficiente
