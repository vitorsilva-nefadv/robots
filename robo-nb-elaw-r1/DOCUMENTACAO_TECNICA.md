# Documentação Técnica - Robô eLaw

## 📚 Índice

1. [Visão Geral Técnica](#visão-geral-técnica)
2. [Arquitetura do Sistema](#arquitetura-do-sistema)
3. [Fluxo de Dados](#fluxo-de-dados)
4. [Detalhamento de Componentes](#detalhamento-de-componentes)
5. [Sistema de Checkpoint](#sistema-de-checkpoint)
6. [Gerenciamento de Estado](#gerenciamento-de-estado)
7. [Tratamento de Erros](#tratamento-de-erros)
8. [Configuração do WebDriver](#configuração-do-webdriver)
9. [Estrutura de Dados](#estrutura-de-dados)
10. [APIs e Interfaces](#apis-e-interfaces)

## 🎯 Visão Geral Técnica

### Stack Tecnológico

- **Linguagem:** Python 3.7+
- **Automação Web:** Selenium WebDriver
- **Navegador:** Google Chrome (headless)
- **Gerenciamento de Driver:** webdriver-manager
- **Variáveis de Ambiente:** python-dotenv
- **Logging:** logging (biblioteca padrão Python)

### Padrões de Design Utilizados

1. **Factory Pattern:** `driver_factory.py` - criação do WebDriver
2. **Module Pattern:** Separação de responsabilidades por módulos
3. **State Pattern:** Sistema de checkpoint para gerenciamento de estado
4. **Strategy Pattern:** Diferentes estratégias de retry e espera

## 🏗️ Arquitetura do Sistema

### Diagrama de Camadas

```
┌─────────────────────────────────────────────────────────────┐
│                     CAMADA DE APLICAÇÃO                     │
│                        (main.py)                            │
│  - Loop principal                                           │
│  - Controle de execução                                     │
│  - Agendamento                                             │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────┴────────────────────────────────────┐
│                   CAMADA DE SERVIÇOS                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   auth.py    │  │ reports_*.py │  │ baixar_*.py  │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ checkpoint.py│  │   utils.py   │  │ driver_f*.py │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────┴────────────────────────────────────┐
│                 CAMADA DE INFRAESTRUTURA                    │
│  - Selenium WebDriver                                       │
│  - Sistema de arquivos                                      │
│  - Logging                                                  │
│  - Gerenciamento de ambiente                                │
└─────────────────────────────────────────────────────────────┘
```

### Fluxo de Dependências

```
main.py
  ├── config.py (carrega .env)
  ├── services/
  │   ├── driver_factory.py (cria WebDriver)
  │   ├── auth.py (usa WebDriver)
  │   ├── reports_processos.py (usa WebDriver)
  │   ├── baixar_relatorio.py (usa WebDriver)
  │   ├── checkpoint.py (I/O de arquivo)
  │   └── utils.py (funções auxiliares)
  └── logging (registra eventos)
```

## 📊 Fluxo de Dados

### Fluxo de Execução Completo

```mermaid
sequenceDiagram
    participant Main
    participant Config
    participant Driver
    participant Auth
    participant Reports
    participant Download
    participant Checkpoint
    participant FileSystem

    Main->>Config: Carrega configurações
    Main->>Checkpoint: Carrega estado anterior
    Main->>Driver: Cria WebDriver
    Main->>Auth: Verifica/Realiza login
    Main->>Reports: Gera relatório
    Reports->>Main: Retorna ID do relatório
    Main->>Checkpoint: Salva ID gerado
    Main->>Download: Baixa relatório
    Download->>FileSystem: Verifica disponibilidade
    Download->>FileSystem: Baixa arquivo
    Download->>FileSystem: Move para destino final
    Main->>Checkpoint: Atualiza estado
    Main->>Auth: Logout
    Main->>Driver: Fecha navegador
    Main->>Checkpoint: Limpa estado
```

### Fluxo de Dados do Checkpoint

```
Estado Inicial: state.json não existe
  ↓
Geração de Relatório
  ↓
Salva: { stage: "gerou_relatorio", relatorio_id: "123" }
  ↓
Download Iniciado
  ↓
Atualiza: { stage: "baixou_relatorio", relatorio_id: "123" }
  ↓
Execução Concluída
  ↓
Deleta: state.json
```

## 🔍 Detalhamento de Componentes

### 1. main.py

**Responsabilidades:**
- Orquestração do fluxo principal
- Gerenciamento do ciclo de vida da aplicação
- Controle de agendamento e horários
- Tratamento de exceções globais

**Máquina de Estados:**

```
INICIALIZAÇÃO
  ↓
VERIFICAR_HORARIO
  ↓ (horário válido)
CARREGAR_CHECKPOINT
  ↓
CRIAR_DRIVER
  ↓
AUTENTICAR
  ↓
GERAR_RELATORIO → SALVAR_CHECKPOINT
  ↓
BAIXAR_RELATORIO → ATUALIZAR_CHECKPOINT
  ↓
FINALIZAR → LIMPAR_CHECKPOINT
  ↓
AGUARDAR_PROXIMA_EXECUCAO
```

**Principais Funções:**

```python
def run_once():
    """
    Executa uma iteração completa do processo.
    
    Fluxo:
    1. Carrega checkpoint (se existir)
    2. Cria WebDriver
    3. Autentica
    4. Gera relatório (ou retoma)
    5. Baixa relatório (ou retoma)
    6. Limpa checkpoint
    """
    
def main():
    """
    Loop principal da aplicação.
    
    Comportamento:
    - Verifica horário de execução
    - Controla execução única por dia
    - Permite execução forçada fora do horário
    - Implementa retry em caso de erro
    """
```

### 2. config.py

**Estrutura de Configuração:**

```python
# Hierarquia de carregamento:
# 1. Variáveis de ambiente do sistema
# 2. Arquivo .env (sobrescreve se não existir no sistema)
# 3. Valores padrão (fallback)

# Validações:
- USER e PASSWORD são obrigatórios (RuntimeError se ausentes)
- Diretórios são criados automaticamente
- Paths são normalizados
```

**Variáveis Críticas:**

| Variável | Tipo | Fonte | Validação |
|----------|------|-------|-----------|
| `USER` | str | `.env` | Obrigatória |
| `PASSWORD` | str | `.env` | Obrigatória |
| `HEADLESS` | bool | `.env` | Converte string para bool |
| `WORK_START_HOUR` | int | `.env` | Conversão para int |
| `RUN_AT_HOUR` | int | `.env` | Conversão para int (0-23) |

### 3. services/auth.py

**Autenticação:**

```python
def login(driver, timeout=30):
    """
    Realiza login no sistema eLaw.
    
    Elementos utilizados:
    - fieldUser: Campo de usuário
    - fieldPassword: Campo de senha
    
    Validação:
    - Aguarda presença dos campos
    - Submete formulário
    - Aguarda redirecionamento
    """
    
def is_logged_in(driver):
    """
    Verifica se já existe sessão ativa.
    
    Método:
    - Busca elemento de perfil na página
    - Retorna True se encontrado
    
    Vantagem:
    - Evita login desnecessário
    - Reduz tempo de execução
    """
```

**Fluxo de Autenticação:**

```
GET URL_INICIAL
  ↓
Aguardar elementos (fieldUser, fieldPassword)
  ↓
Preencher credenciais
  ↓
Submit form
  ↓
Aguardar redirecionamento
  ↓
Sessão ativa
```

### 4. services/driver_factory.py

**Configuração do Chrome:**

```python
# Opções aplicadas:
chrome_options.add_argument("--headless=new")  # Se HEADLESS=true
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--log-level=3")  # Suprime logs

# Preferências de download:
prefs = {
    "download.default_directory": str(DOWNLOADS_TEMP),
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "safebrowsing.enabled": True
}
```

**Gerenciamento de Driver:**

- ChromeDriver instalado automaticamente via webdriver-manager
- Versão compatível detectada automaticamente
- Logs do driver suprimidos

### 5. services/reports_processos.py

**Estrutura Modular:**

```
gerar_relatorio()
  ├── _abrir_dialog_excel()     # Abre diálogo de exportação
  ├── _configurar_modelo()      # Seleciona modelo e tipo
  └── _capturar_id()            # Extrai ID gerado
```

**Elementos Interagidos:**

| Função | Elemento | Tipo | Ação |
|--------|----------|------|------|
| `_abrir_dialog_excel` | `btnExcel` | ID | Click |
| `_abrir_dialog_excel` | `#btnExcel_dlg iframe` | CSS | Switch frame |
| `_configurar_modelo` | `elawReportForm:elawReportOption:0` | XPath | Click (radio) |
| `_configurar_modelo` | `elawReportForm:selectElawReport_label` | ID | Click (dropdown) |
| `_configurar_modelo` | `Recebimentos` | Text | Select option |
| `_capturar_id` | `//span[normalize-space()='ID']/...` | XPath | Extract text |

### 6. services/baixar_relatorio.py

**Algoritmo de Download:**

```python
while True:
    1. Acessar página inicial
    2. Abrir menu "Meus relatórios"
    3. Executar pesquisa
    4. Localizar relatório pelo ID
    5. Verificar se link de download existe
    6. Se não existe: aguardar INTERVALO_BAIXAR minutos
    7. Se existe: clicar e baixar
    8. Aguardar conclusão do download
    9. Mover arquivo para destino final
    10. Sair do loop
```

**Detecção de Disponibilidade:**

- Busca por elemento: `td:nth-child(3) a`
- Se não encontrado: relatório ainda não está pronto
- Loop continua até encontrar link

### 7. services/utils.py

**Funções Utilitárias:**

#### `esperar_download(pasta, nome_final, timeout, estabilidade_s)`

**Algoritmo:**

```python
1. Lista arquivos na pasta (exceto .crdownload)
2. Ordena por data de modificação (mais recente primeiro)
3. Monitora tamanho do arquivo mais recente
4. Se tamanho estabilizar por estabilidade_s segundos:
   - Considera download completo
   - Renomeia para nome_final
   - Retorna caminho
5. Se timeout exceder:
   - Retorna arquivo existente (se houver)
   - Ou levanta TimeoutError
```

**Características:**
- Detecta arquivos `.crdownload` (download em andamento)
- Verifica estabilidade do tamanho (evita arquivos corruptos)
- Timeout configurável (padrão: 5 minutos)

#### `perguntar_com_timeout(pergunta, timeout)`

**Implementação:**

- Usa thread separada para ler input (não bloqueia)
- Queue para comunicação entre threads
- Timeout configurável (padrão: 15 segundos)
- Retorna "n" (não) se timeout exceder

### 8. services/checkpoint.py

**Formato do Arquivo de Estado:**

```json
{
  "data": "2024-01-15",
  "stage": "gerou_relatorio",
  "relatorio_id": "123456"
}
```

**Estados Possíveis:**

1. `gerou_relatorio`: Relatório foi gerado, aguardando download
2. `baixou_relatorio`: Download foi concluído (raramente usado)

**Operações:**

- `checkpoint_save(stage, relatorio_id)`: Salva estado atual
- `checkpoint_load()`: Carrega estado (retorna None se não existir)
- `checkpoint_clear()`: Remove arquivo de estado

**Validação:**

- Verifica se arquivo existe antes de ler
- Tratamento de exceção ao parsear JSON
- Retorna None em caso de erro (fallback seguro)

## 🔄 Sistema de Checkpoint

### Estados do Sistema

```
┌─────────────────────────────────────────────────┐
│           ESTADO: INICIAL                       │
│  - state.json não existe                        │
│  - Nova execução                                │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│      ESTADO: RELATÓRIO_GERADO                   │
│  state.json: {                                  │
│    "stage": "gerou_relatorio",                  │
│    "relatorio_id": "123456"                     │
│  }                                              │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│      ESTADO: DOWNLOAD_CONCLUIDO                 │
│  state.json: {                                  │
│    "stage": "baixou_relatorio",                 │
│    "relatorio_id": "123456"                     │
│  }                                              │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│           ESTADO: LIMPO                         │
│  - state.json deletado                          │
│  - Execução concluída                           │
└─────────────────────────────────────────────────┘
```

### Lógica de Retomada

```python
# No início de run_once():

estado = checkpoint_load()

# Caso 1: Sem checkpoint → execução normal
if estado is None:
    gerar_relatorio()
    baixar_relatorio()

# Caso 2: Checkpoint em "gerou_relatorio"
elif estado["stage"] == "gerou_relatorio":
    relatorio_id = estado["relatorio_id"]
    baixar_relatorio(relatorio_id)  # Pula geração

# Caso 3: Checkpoint em "baixou_relatorio"
elif estado["stage"] == "baixou_relatorio":
    # Considera completo, não faz nada
    pass
```

## 🗄️ Gerenciamento de Estado

### Estado da Aplicação

**Variáveis de Estado Global:**

```python
ultima_execucao: datetime | None
  - Registra última execução bem-sucedida
  - Usado para garantir execução única por dia

executar_fora_do_horario: bool
  - Flag para permitir execução fora do horário comercial
  - Ativado mediante confirmação do usuário
```

**Estado Persistente (Checkpoint):**

```python
{
  "data": str,           # Data da execução (YYYY-MM-DD)
  "stage": str,          # Estágio atual
  "relatorio_id": str    # ID do relatório (se aplicável)
}
```

### Transições de Estado

```
Nenhum checkpoint
  → Gera relatório
  → Salva checkpoint ("gerou_relatorio")
  
Checkpoint "gerou_relatorio"
  → Baixa relatório
  → Atualiza checkpoint ("baixou_relatorio")
  
Qualquer estado
  → Execução completa
  → Limpa checkpoint
```

## ⚠️ Tratamento de Erros

### Estratégias por Tipo de Erro

#### 1. Erros de Autenticação

```python
try:
    if not is_logged_in(driver):
        login(driver)
except:
    # Força novo login
    login(driver)
```

**Comportamento:** Sempre tenta login, mesmo se verificação falhar.

#### 2. Erros de Geração de Relatório

```python
try:
    relatorio_id = gerar_relatorio(driver)
except Exception as e:
    logger.exception(f"Erro: {e}")
    raise  # Propaga para retry no nível superior
```

**Comportamento:** Erro é propagado, sistema tenta novamente após 5 minutos.

#### 3. Erros de Download

```python
while True:
    try:
        # Tenta baixar
        ...
        break  # Sucesso, sai do loop
    except Exception as e:
        # Aguarda e repete
        time.sleep(INTERVALO_BAIXAR * 60)
```

**Comportamento:** Loop infinito até sucesso (com intervalo configurável).

#### 4. Erros Globais

```python
try:
    run_once()
except Exception as e:
    logger.exception(f"Erro na execução: {e}")
    time.sleep(300)  # Aguarda 5 minutos antes de retry
```

**Comportamento:** Retry automático após 5 minutos.

### Níveis de Logging

- **INFO:** Operações normais, progresso
- **WARNING:** Situações anômalas mas recuperáveis
- **ERROR:** Erros que requerem atenção
- **EXCEPTION:** Stack trace completo (via logger.exception())

## 🖥️ Configuração do WebDriver

### Opções do Chrome

```python
# Performance
--window-size=1920,1080        # Tamanho padrão
--disable-dev-shm-usage        # Evita problemas de memória
--no-sandbox                   # Necessário em alguns ambientes

# Logs
--log-level=3                  # Suprime avisos
excludeSwitches: ["enable-logging"]  # Remove logs do driver

# Features
--disable-features=OptimizationGuideModelDownloading
--disable-features=MediaRouter
```

### Preferências de Download

```python
{
    "download.default_directory": str(DOWNLOADS_TEMP),
    "download.prompt_for_download": False,  # Não pergunta onde salvar
    "download.directory_upgrade": True,     # Permite mudança de diretório
    "safebrowsing.enabled": True            # Proteção contra malware
}
```

### Gerenciamento de ChromeDriver

- Instalação automática via `ChromeDriverManager`
- Versão compatível detectada automaticamente
- Cache local para evitar downloads repetidos

## 📋 Estrutura de Dados

### Checkpoint (state.json)

```typescript
interface Checkpoint {
  data: string;           // "YYYY-MM-DD"
  stage: "gerou_relatorio" | "baixou_relatorio";
  relatorio_id: string;   // ID numérico do relatório
}
```

### Configuração (.env)

```typescript
interface Config {
  // Obrigatórias
  USER: string;
  PASSWORD: string;
  
  // Opcionais (com defaults)
  HEADLESS: "true" | "false";
  WORK_START_HOUR: number;      // 0-23
  WORK_END_HOUR: number;        // 0-23
  HOUR: string;                 // "08"
  MINUTE: string;               // "30"
  INTERVALO_EXECUCAO: number;   // minutos
  INTERVALO_BAIXAR: number;     // minutos
  OUTPUT_NAME: string;          // nome do arquivo
  FINAL_DIR: string;            // caminho do diretório
}
```

### Log Entry

```typescript
interface LogEntry {
  timestamp: string;      // "YYYY-MM-DD HH:MM:SS"
  level: "INFO" | "WARNING" | "ERROR";
  message: string;
}
```

## 🔌 APIs e Interfaces

### Interface de Autenticação

```python
def login(driver: WebDriver, timeout: int = 30) -> bool:
    """
    Realiza login no sistema eLaw.
    
    Args:
        driver: Instância do WebDriver
        timeout: Timeout para operações (segundos)
    
    Returns:
        True se login bem-sucedido
    
    Raises:
        TimeoutException: Se elementos não aparecerem
    """
```

### Interface de Geração de Relatório

```python
def gerar_relatorio(driver: WebDriver) -> str:
    """
    Gera relatório de "Recebimentos" no sistema.
    
    Args:
        driver: Instância do WebDriver já autenticado
    
    Returns:
        ID do relatório gerado (string)
    
    Raises:
        Exception: Se algum elemento não for encontrado
    """
```

### Interface de Download

```python
def baixar_relatorio(
    driver: WebDriver,
    relatorio_id: str,
    pasta_final: Path | str
) -> None:
    """
    Baixa relatório pelo ID e move para pasta final.
    
    Args:
        driver: Instância do WebDriver
        relatorio_id: ID do relatório a baixar
        pasta_final: Diretório de destino
    
    Raises:
        Exception: Se relatório não for encontrado
        TimeoutError: Se download não completar
    """
```

### Interface de Checkpoint

```python
def checkpoint_save(stage: str, relatorio_id: str | None = None) -> None:
    """
    Salva estado atual do processo.
    
    Args:
        stage: Estágio atual ("gerou_relatorio" ou "baixou_relatorio")
        relatorio_id: ID do relatório (opcional)
    """

def checkpoint_load() -> dict | None:
    """
    Carrega estado salvo.
    
    Returns:
        Dicionário com estado ou None se não existir
    """

def checkpoint_clear() -> None:
    """
    Remove arquivo de checkpoint.
    """
```

## 📝 Notas de Implementação

### Timeouts Utilizados

- **Login:** 30 segundos
- **Geração de relatório:** 30 segundos (WebDriverWait)
- **Download:** 300 segundos (5 minutos) - esperar_download
- **Verificação de sessão:** Imediato (sem timeout explícito)

### Esperas Explícitas

- `time.sleep(2-3)`: Aguarda renderização após cliques
- `WebDriverWait`: Aguarda elementos aparecerem
- `esperar_download`: Aguarda conclusão de download

### Seletores Utilizados

- **IDs:** Preferência quando disponíveis
- **XPath:** Para elementos complexos ou dinâmicos
- **CSS Selectors:** Para seleção eficiente
- **Text matching:** Para encontrar elementos por texto

---

**Documentação Técnica v1.0**  
*Última atualização: 2024*

