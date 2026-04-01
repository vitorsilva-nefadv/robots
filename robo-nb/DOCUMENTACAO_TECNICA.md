# Documentação Técnica - Robô NB

## 📐 Arquitetura do Sistema

### Visão Geral

O Robô NB é uma aplicação Python monolítica que utiliza uma arquitetura modular baseada em serviços. O sistema é composto por módulos independentes que se comunicam através de funções bem definidas.

```
┌─────────────────────────────────────────────────────────┐
│                    main.py                              │
│  (Orquestrador Principal - Loop de Execução)           │
└──────────────────┬──────────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
┌───────▼────────┐   ┌────────▼──────────┐
│  services/     │   │  config.py        │
│  ├── auth.py   │   │  (Configurações)  │
│  ├── logger.py │   └───────────────────┘
│  ├── utils.py  │
│  └── reports/  │
│      ├── report_prazo.py
│      └── report_publicacao.py
└────────────────┘
```

## 🔍 Análise Detalhada dos Componentes

### 1. main.py

**Responsabilidade:** Orquestração principal e controle de fluxo

**Funções:**
- `executar_robo()`: Função principal que coordena todo o processo
- Loop principal: Controla execução periódica e horário comercial

**Fluxo de Execução:**
```python
1. Verifica horário atual
2. Se dentro do horário (Seg-Sex, 8h-18h):
   → Executa automaticamente
   → Aguarda INTERVALO_EXECUCAO minutos
3. Se fora do horário:
   → Pergunta ao usuário (timeout de 15s)
   → Se sim: executa
   → Se não: aguarda INTERVALO minutos
```

**Características:**
- Loop infinito (`while True`)
- Tratamento de exceções por execução
- Medição de tempo de execução
- Controle de horário comercial

### 2. config.py

**Responsabilidade:** Centralização de configurações

**Constantes:**
- `ESPERA_POLLING`: Intervalo entre tentativas de download (2 segundos)
- `INTERVALO`: Intervalo de verificação fora do horário (5 minutos)
- `INTERVALO_EXECUCAO`: Intervalo entre execuções (10 minutos)
- `LOGIN_URL`: Endpoint de autenticação
- `LOGOUT_URL`: Endpoint de logout
- `PAYLOAD_LOGIN`: Credenciais e parâmetros de login

**Segurança:**
⚠️ Credenciais em texto plano - requer refatoração

### 3. services/auth.py

**Responsabilidade:** Gerenciamento de autenticação

**Funções:**

#### `login() -> requests.Session`
- Cria uma sessão HTTP persistente
- Realiza POST para `LOGIN_URL` com `PAYLOAD_LOGIN`
- Valida status code (deve ser 200)
- Retorna sessão autenticada
- Tratamento de exceções de rede

**Fluxo:**
```
1. Criar requests.Session()
2. POST para LOGIN_URL com PAYLOAD_LOGIN
3. Verificar status_code == 200
4. Retornar sessão ou lançar exceção
```

#### `logout(session: requests.Session) -> None`
- Envia GET para `LOGOUT_URL`
- Valida status code
- Loga resultado

**Tratamento de Erros:**
- `requests.RequestException`: Erros de conexão
- Status code != 200: Falha de autenticação

### 4. services/logger.py

**Responsabilidade:** Sistema de logging unificado

**Configuração:**
- Nível: `INFO`
- Formato: `%(asctime)s [%(levelname)s] %(message)s`
- Handlers:
  - `FileHandler`: Arquivo `relatorios/Logs.log` (UTF-8)
  - `StreamHandler`: Console/stdout

**Funções:**
- `log_info(msg)`: Log de informações
- `log_error(msg)`: Log de erros
- `warning_to_log()`: Captura warnings do Python

**Características:**
- Encoding UTF-8 para suportar caracteres especiais
- Logs simultâneos em arquivo e console
- Captura automática de warnings

### 5. services/utils.py

**Responsabilidade:** Funções utilitárias compartilhadas

**Funções:**

#### `gerar_intervalo_datas() -> str`
- Gera intervalo de datas no formato "DD/MM/YYYY - DD/MM/YYYY"
- Data início: 01/01/ano_atual
- Data fim: Data atual
- Retorna: `"01/01/2025 - 15/01/2025"`

#### `contar_linhas_excel(caminho_arquivo: str) -> int`
- Lê arquivo Excel usando pandas
- Conta número de linhas (excluindo cabeçalho)
- Retorna 0 em caso de erro
- Engine: `openpyxl`

#### `perguntar_com_timeout(pergunta: str, timeout: int = 15) -> str | None`
- ⚠️ **Windows-only**: Usa `msvcrt` (não portável)
- Pergunta ao usuário com timeout
- Retorna resposta em lowercase ou `None` se timeout
- Não bloqueia indefinidamente

**Limitações:**
- `msvcrt` é específico do Windows
- Para portabilidade, usar `select` ou `threading`

### 6. services/reports/report_prazo.py

**Responsabilidade:** Geração e download do Relatório de Prazo

**Configuração:**
- ID do Relatório: `52519`
- Pasta de destino: `relatorios/prazo/`
- Arquivo: `relatorio_prazo.xlsx`

**URLs:**
- `FILTRO_URL`: Página de filtros do relatório
- `GERAR_URL`: Endpoint de geração
- `DOWNLOAD_URL`: Endpoint de download

**Funções:**

#### `gerar_relatorio_prazo(session: requests.Session) -> None`
1. Acessa página de filtros (`FILTRO_URL`)
2. Monta payload com:
   - ID do relatório
   - Intervalo de datas (duas vezes: `datahoracompromisso` e `dataHoraCadastro`)
   - Flag `isExcel: "true"`
   - 40+ checkboxes de colunas (`CheckCol_*`)
3. POST para `GERAR_URL`
4. Valida status code

**Payload de Filtros:**
- Campos de data: `gerar_intervalo_datas()` (duplicado)
- Checkboxes: Todas as colunas marcadas como `"on"`

#### `baixar_relatorio_prazo(session: requests.Session) -> None`
1. Loop infinito até arquivo estar pronto:
   - GET para `DOWNLOAD_URL`
   - Verifica: `status_code == 200` e `len(content) > 1000`
   - Se não pronto: aguarda `ESPERA_POLLING` segundos
2. Salva arquivo em `relatorios/prazo/relatorio_prazo.xlsx`
3. Conta linhas usando `contar_linhas_excel()`
4. Loga resultado

**Estratégia de Polling:**
- Verificação periódica (2 segundos)
- Validação por tamanho (> 1000 bytes)
- Loop até sucesso

### 7. services/reports/report_publicacao.py

**Responsabilidade:** Geração e download do Relatório de Publicação

**Configuração:**
- ID do Relatório: `52525`
- Pasta de destino: `relatorios/publicacao/`
- Arquivo: `relatorio_publicacao.xlsx`

**Estrutura similar a `report_prazo.py`**, mas com:
- ID diferente (`52525`)
- Payload com menos colunas (23 vs 40+)
- Campo de data único: `DataPublicacao`
- Tratamento adicional de `PermissionError` ao salvar

**Diferenças:**
- Loop de retry ao salvar arquivo (trata arquivo em uso)
- Aguarda 5 segundos entre tentativas de escrita

## 🔄 Fluxo de Dados

```
┌─────────────┐
│   main.py   │
└──────┬──────┘
       │
       ├─→ auth.login()
       │   └─→ requests.Session (autenticada)
       │
       ├─→ report_publicacao.gerar_relatorio_publicacao(session)
       │   └─→ POST /Relatorio/Filtrar
       │
       ├─→ report_publicacao.baixar_relatorio_publicacao(session)
       │   └─→ GET /Relatorio/Exportar?tipo=excel
       │   └─→ Salva: relatorios/publicacao/relatorio_publicacao.xlsx
       │
       ├─→ report_prazo.gerar_relatorio_prazo(session)
       │   └─→ POST /Relatorio/Filtrar
       │
       ├─→ report_prazo.baixar_relatorio_prazo(session)
       │   └─→ GET /Relatorio/Exportar?tipo=excel
       │   └─→ Salva: relatorios/prazo/relatorio_prazo.xlsx
       │
       └─→ auth.logout(session)
           └─→ GET /Auth/LogOut
```

## 🔐 Autenticação

### Método de Autenticação

O sistema utiliza autenticação baseada em sessão HTTP:

1. **Login:**
   - Método: POST
   - Endpoint: `/Auth/LoginClient`
   - Payload: JSON-like form data
   - Resposta: Cookie de sessão (gerenciado por `requests.Session`)

2. **Manutenção de Sessão:**
   - `requests.Session()` mantém cookies automaticamente
   - Sessão reutilizada em todas as requisições subsequentes

3. **Logout:**
   - Método: GET
   - Endpoint: `/Auth/LogOut`
   - Invalida sessão no servidor

### Payload de Login

```python
{
    "CodCliente": "198",                    # ID do cliente
    "criptoId": "...",                      # ID criptografado
    "pass": "...",                          # Senha criptografada
    "Global_Escritorio": "1,2,3,4,5,6,7,8", # Escritórios permitidos
    "Global_UsuarioLogado": "26354"         # ID do usuário
}
```

⚠️ **Segurança:** Credenciais parecem estar criptografadas, mas ainda estão em texto plano no código.

## 📊 Estrutura de Relatórios

### Formato de Dados

- **Formato:** Excel (.xlsx)
- **Engine:** openpyxl (via pandas)
- **Encoding:** UTF-8 (implícito no Excel)

### Processamento

1. **Geração:**
   - Servidor processa filtros
   - Gera arquivo Excel
   - Disponibiliza para download

2. **Download:**
   - Polling até arquivo estar pronto
   - Validação por tamanho (> 1000 bytes)
   - Download binário

3. **Validação:**
   - Contagem de linhas com pandas
   - Log do resultado

## ⏱️ Controle de Tempo

### Intervalos Configuráveis

| Variável | Valor Padrão | Descrição |
|----------|--------------|-----------|
| `ESPERA_POLLING` | 2 segundos | Intervalo entre tentativas de download |
| `INTERVALO` | 5 minutos | Verificação fora do horário comercial |
| `INTERVALO_EXECUCAO` | 10 minutos | Intervalo entre execuções |

### Horário Comercial

- **Dias:** Segunda a Sexta (0-4 em `weekday()`)
- **Horas:** 8h às 18h (8 <= hora < 18)
- **Fora do horário:** Pergunta ao usuário (timeout 15s)

## 🛡️ Tratamento de Erros

### Níveis de Tratamento

1. **Nível de Função:**
   - Try/except em funções críticas
   - Log de erros específicos
   - Re-raise quando necessário

2. **Nível de Execução:**
   - Try/except no `executar_robo()`
   - Não interrompe loop principal
   - Log de exceções gerais

3. **Nível de Sistema:**
   - Tratamento de `PermissionError` (arquivo em uso)
   - Retry automático
   - Timeout em operações de I/O

### Tipos de Erros Tratados

- `requests.RequestException`: Erros de rede
- `PermissionError`: Arquivo em uso
- `Exception`: Erros genéricos
- Status codes HTTP != 200

## 🔧 Dependências e Versões

### Dependências Críticas

| Pacote | Versão | Uso |
|--------|--------|-----|
| requests | 2.32.5 | Requisições HTTP |
| pandas | 2.3.2 | Manipulação de Excel |
| openpyxl | 3.1.5 | Leitura/escrita Excel |
| python-dotenv | 1.1.1 | Variáveis de ambiente (instalado, não usado) |

### Dependências Instaladas mas Não Utilizadas

- `selenium`: Automação web (não usado no código atual)
- `beautifulsoup4`: Parsing HTML (não usado)
- `webdriver-manager`: Gerenciamento de drivers (não usado)

**Recomendação:** Remover dependências não utilizadas para reduzir tamanho e complexidade.

## 🚨 Limitações Conhecidas

1. **Portabilidade:**
   - `msvcrt` é Windows-only
   - Função `perguntar_com_timeout()` não funciona em Linux/Mac

2. **Segurança:**
   - Credenciais em texto plano
   - Sem criptografia de dados sensíveis

3. **Robustez:**
   - Sem retry automático em falhas de rede
   - Sem validação de integridade dos arquivos baixados
   - Sem verificação de versão do arquivo (pode sobrescrever)

4. **Monitoramento:**
   - Sem alertas externos (email, SMS)
   - Sem dashboard ou interface web
   - Logs apenas em arquivo local

## 📈 Métricas e Performance

### Tempo de Execução

- **Medição:** `time.perf_counter()` (alta precisão)
- **Log:** Tempo total em segundos e minutos
- **Inclui:** Login, geração, download, logout

### Tamanho de Arquivos

- **Validação mínima:** > 1000 bytes
- **Sem limite máximo:** Pode causar problemas com arquivos muito grandes

## 🔄 Melhorias Sugeridas

### Curto Prazo

1. **Segurança:**
   - Migrar credenciais para variáveis de ambiente
   - Usar arquivo `.env` com `python-dotenv`

2. **Portabilidade:**
   - Substituir `msvcrt` por solução cross-platform
   - Usar `select` ou `threading` para timeout

3. **Robustez:**
   - Implementar retry com backoff exponencial
   - Validação de checksum dos arquivos
   - Verificação de versão/timestamp

### Médio Prazo

4. **Monitoramento:**
   - Notificações por email em caso de erro
   - Dashboard web simples
   - Métricas de execução

5. **Funcionalidades:**
   - Comparação entre relatórios
   - Backup automático
   - Agendamento flexível (cron-like)

### Longo Prazo

6. **Arquitetura:**
   - Separação em microserviços
   - API REST para controle
   - Banco de dados para histórico

7. **Escalabilidade:**
   - Suporte a múltiplos relatórios
   - Processamento paralelo
   - Cache de sessões

---

**Documentação gerada em:** Janeiro 2025  
**Versão do sistema:** 1.0

