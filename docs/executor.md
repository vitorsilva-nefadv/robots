# Executor Central de Robôs — Documentação Operacional

## 1. Visão Geral

O **executor** é um módulo Python central que orquestra a execução de múltiplos robôs
cadastrados em `executor/config.py`. Ele oferece:

- Manifesto declarativo de robôs (campos, schedules, overrides de ambiente)
- Execução direta (in-process) ou via subprocesso
- Agendamento por intervalo, horários fixos, execução única ou manual
- Persistência de estado de execução em JSON
- Rastreamento de progresso geral e individual por robô
- CLI completa para operação e debug

---

## 2. Estrutura dos Arquivos

```
executor/
├── __init__.py           # Docstring do módulo
├── config.py             # Manifesto dos robôs (ROBOTS = [...])
├── loader.py             # Carregamento e validação do manifesto
├── scheduler.py          # Lógica de agendamento (quando executar)
├── runner.py             # Motor de execução (direct e subprocess)
├── state_store.py        # Persistência de estado (runtime_state.json)
├── progress_store.py     # Backend de progresso em JSON (runtime_progress.json)
├── progress_ui.py        # Barra de progresso visual no terminal (ASCII)
├── progress.py           # Helper para robôs reportarem progresso (RobotProgressReporter)
├── logger.py             # Logger singleton padronizado
├── main.py               # CLI (python -m executor.main <comando>)
├── runtime_state.json    # Estado persistido dos schedules (gerado em runtime)
└── runtime_progress.json # Progresso das execuções (gerado em runtime)

docs/
└── executor.md           # Este arquivo

robo-*/                   # Diretório de cada robô cadastrado
```

---

## 3. Como Cadastrar um Novo Robô

Edite `executor/config.py` e adicione um item à lista `ROBOTS`:

```python
{
    "id": "robo_meu_robo",
    "name": "Meu Robô",
    "path": "robo-meu-robo",
    "entry_module": "main",
    "entry_function": "run_once",
    "execution_mode": "direct",
    "enabled": True,
    "timeout_seconds": 1800,
    "uses_status_json": True,
    "uses_state_json": False,
    "allow_concurrency": False,
    "tags": ["minha-tag"],
    "schedule": {"mode": "disabled"},
}
```

Depois valide: `python -m executor.main validate`

---

## 4. Campos do Manifesto

| Campo               | Tipo     | Obrigatório | Descrição                                                               |
|---------------------|----------|-------------|-------------------------------------------------------------------------|
| `id`                | str      | Sim         | Identificador único do robô (usado em todos os comandos CLI)            |
| `name`              | str      | Sim         | Nome legível para exibição em logs                                      |
| `path`              | str      | Sim         | Caminho relativo à raiz do projeto onde fica o diretório do robô        |
| `entry_module`      | str      | Sim         | Nome do arquivo `.py` de entrada (sem extensão), ex: `"main"`           |
| `entry_function`    | str      | Sim         | Nome da função a ser chamada dentro do módulo de entrada                |
| `execution_mode`    | str      | Sim         | `"direct"` ou `"subprocess"` (ver seção 6)                              |
| `enabled`           | bool     | Sim         | `True` para habilitar execução automática e manual                      |
| `timeout_seconds`   | int      | Sim         | Tempo máximo em segundos antes de abortar a execução                    |
| `uses_status_json`  | bool     | Sim         | Indica se o robô gera `status.json` (informativo, não altera execução)  |
| `uses_state_json`   | bool     | Sim         | Indica se o robô lê/grava `state.json` próprio (checkpoint interno)     |
| `allow_concurrency` | bool     | Sim         | Reservado. Hoje o executor sempre executa em série                      |
| `tags`              | list[str]| Sim         | Lista de tags para organização (não afeta execução)                     |
| `schedule`          | dict     | Sim         | Configuração de agendamento (ver seção 5)                               |
| `env_overrides`     | dict     | Não         | Variáveis de ambiente a sobrescrever durante a execução (ver seção 7)   |

---

## 5. Modos de Schedule

### 5.1 `disabled` — Sem agendamento

```python
"schedule": {"mode": "disabled"}
```

O robô nunca é executado automaticamente por `run-due` ou `loop`.
Pode ser executado manualmente via `run --robot <id>` ou `run-all`.

---

### 5.2 `interval` — Intervalo fixo

```python
"schedule": {
    "mode": "interval",
    "interval_minutes": 30,
    "timezone": "America/Campo_Grande",   # opcional
    "weekdays": [0, 1, 2, 3, 4],          # opcional: 0=seg, 6=dom
    "daily_window": {                      # opcional
        "start": "08:00",
        "end": "18:00"
    },
    "start_date": "2026-03-01",            # opcional
    "end_date": "2026-12-31",              # opcional
}
```

Executa a cada `interval_minutes` minutos desde a última tentativa.
Na primeira execução (sem histórico), dispara imediatamente.

**Campos:**
- `interval_minutes` *(obrigatório)*: inteiro positivo
- `timezone` *(opcional)*: string IANA (ex: `"America/Sao_Paulo"`)
- `weekdays` *(opcional)*: lista de inteiros 0-6 (0=segunda, 6=domingo)
- `daily_window` *(opcional)*: executa somente dentro da janela de horário
- `start_date` *(opcional)*: formato `YYYY-MM-DD` — não executa antes dessa data
- `end_date` *(opcional)*: formato `YYYY-MM-DD` — não executa após essa data

---

### 5.3 `fixed_times` — Horários fixos diários

```python
"schedule": {
    "mode": "fixed_times",
    "times": ["08:00", "13:00", "18:00"],
    "timezone": "America/Campo_Grande",   # opcional
    "weekdays": [0, 1, 2, 3, 4],          # opcional
    "start_date": "2026-03-27",            # opcional
    "end_date": "2026-12-31",              # opcional
}
```

Dispara nos horários listados, **uma única vez por slot por dia**.
O executor registra o `run_key = "YYYY-MM-DD HH:MM"` para evitar reexecução
no mesmo slot.

**Campos:**
- `times` *(obrigatório)*: lista de strings `"HH:MM"` não vazia
- Demais campos: iguais ao `interval`

---

### 5.4 `one_time` — Execução única

```python
"schedule": {
    "mode": "one_time",
    "run_at": "2026-03-28T09:30:00-04:00"
}
```

Executa **uma única vez** no instante especificado em `run_at`.
Após a execução, o estado registra `last_run_key = "one_time"` e o robô
nunca mais dispara automaticamente.

**Campos:**
- `run_at` *(obrigatório)*: string ISO8601, com ou sem offset de fuso
  - Ex: `"2026-03-28T09:30:00"` (hora local)
  - Ex: `"2026-03-28T09:30:00-04:00"` (com offset)
  - Ex: `"2026-03-28T13:30:00Z"` (UTC)

> **Nota:** Para "re-armar" um `one_time`, remova ou limpe a entrada do robô
> em `executor/runtime_state.json`.

---

### Tabela resumo de campos por modo

| Campo            | `interval` | `fixed_times` | `one_time` |
|------------------|:----------:|:-------------:|:----------:|
| `interval_minutes`| obrig.    | —             | —          |
| `times`          | —          | obrig.        | —          |
| `run_at`         | —          | —             | obrig.     |
| `timezone`       | opcional   | opcional      | —          |
| `weekdays`       | opcional   | opcional      | —          |
| `daily_window`   | opcional   | opcional      | —          |
| `start_date`     | opcional   | opcional      | —          |
| `end_date`       | opcional   | opcional      | —          |

---

## 6. Modos de Execução: `direct` e `subprocess`

### `direct`

O executor carrega o módulo do robô diretamente no mesmo processo Python,
via `importlib`, e chama a função de entrada (`entry_function()`).

- **Vantagens:** mais rápido (sem overhead de subprocesso), compartilha o mesmo Python e dependências.
- **Cuidados:** um erro não tratado que corrompa `sys.modules` ou o estado global pode afetar execuções seguintes. O executor implementa isolamento básico de módulos (`config`, `main`, `services`, `api`).
- **Uso recomendado:** robôs sem GUI/browser, que não manipulam `sys.path` de forma destrutiva.

### `subprocess`

O executor lança um subprocesso Python separado (`python main.py`) no diretório do robô.

- **Vantagens:** isolamento total de processo; falhas não afetam o executor; compatível com Selenium/Playwright e robôs que manipulam o ambiente.
- **Cuidados:** overhead de inicialização do Python; `stdout`/`stderr` capturados (preview de 800 chars nos logs).
- **Uso recomendado:** robôs com Selenium, checkpoints, ou que usam `state.json` próprio.

---

## 7. `env_overrides` — Variáveis de Ambiente

Sobrescreve variáveis de ambiente somente durante a execução do robô.

```python
"env_overrides": {
    "FINAL_DIR": "./output/final",
    "DB_HOST": "localhost",
    "RETRY_COUNT": "3"
}
```

- Para `direct`: aplicado via context manager (restaurado ao sair).
- Para `subprocess`: injetado no `env` do subprocesso via cópia de `os.environ`.
- Todos os valores são convertidos para `str`.
- Útil para redirecionar caminhos de saída em desenvolvimento vs produção.

---

## 8. `uses_status_json` e `uses_state_json`

Campos **informativos** — não alteram o comportamento do executor hoje.
Servem para documentar o contrato do robô:

| Campo              | Significado                                                                                  |
|--------------------|----------------------------------------------------------------------------------------------|
| `uses_status_json` | O robô grava `status.json` no próprio diretório com resultado da última execução             |
| `uses_state_json`  | O robô lê/grava `state.json` para checkpoint interno (ex: último ID processado, página etc.) |

---

## 9. `runtime_state.json` — Estado do Scheduler

Arquivo gerado automaticamente em `executor/runtime_state.json`.
Rastreia o histórico de execução de cada robô para cálculo de schedules.

```json
{
  "version": 1,
  "robots": {
    "robo_nb_cobcloud_r1": {
      "last_started_at": "2026-03-27T19:41:50Z",
      "last_finished_at": "2026-03-27T19:46:16Z",
      "last_attempt_at": "2026-03-27T19:41:50Z",
      "last_status": "success",
      "last_success_at": "2026-03-27T19:46:16Z",
      "last_run_key": "2026-03-27 13:00"
    }
  }
}
```

| Campo             | Uso                                                          |
|-------------------|--------------------------------------------------------------|
| `last_attempt_at` | Usado por `interval` para calcular tempo desde última tentativa |
| `last_run_key`    | Usado por `fixed_times` e `one_time` para evitar reexecução  |
| `last_status`     | `"success"` ou `"failure"`                                   |

---

## 10. `runtime_progress.json` — Progresso de Execução

Arquivo gerado automaticamente em `executor/runtime_progress.json`.
Atualizado em tempo real durante qualquer execução (run, run-all, run-due).

### Estrutura do progresso geral

```json
{
  "version": 1,
  "run_id": "20260327T193500-a1b2c3d4",
  "command": "run-all",
  "status": "running",
  "total": 4,
  "completed": 2,
  "succeeded": 2,
  "failed": 0,
  "skipped": 0,
  "percent": 50,
  "current_robot": "robo_nb_cobcloud_r2",
  "started_at": "2026-03-27T19:35:00Z",
  "finished_at": null,
  "message": "Executando 3/4: robo_nb_cobcloud_r2",
  "robots": {
    "robo_nb_cobcloud_r1": {
      "status": "success",
      "percent": 100,
      "phase": "finished",
      "message": "Concluido com sucesso.",
      "started_at": "2026-03-27T19:35:00Z",
      "finished_at": "2026-03-27T19:39:00Z",
      "error": null
    },
    "robo_nb_cobcloud_r2": {
      "status": "running",
      "percent": 0,
      "phase": "running",
      "message": "Executando...",
      "started_at": "2026-03-27T19:39:01Z",
      "finished_at": null,
      "error": null
    }
  }
}
```

### Status possíveis

**Lote (`status`):** `idle`, `running`, `success`, `partial_failure`, `failure`

**Robô individual (`robots.<id>.status`):** `pending`, `running`, `success`, `failure`, `skipped`

### Variáveis de ambiente injetadas pelo executor

Quando há um `progress_store` ativo, o executor injeta estas variáveis em **todos** os robôs
(`subprocess` e `direct`):

| Variável                | Valor                                              |
|-------------------------|----------------------------------------------------|
| `EXECUTOR_PROGRESS_FILE`| Caminho absoluto do `runtime_progress.json`        |
| `EXECUTOR_RUN_ID`       | Identificador da execução atual                    |
| `EXECUTOR_ROBOT_ID`     | ID do robô em execução                             |

Robôs que queiram reportar progresso granular podem usar essas variáveis
via `RobotProgressReporter.from_env()` (ver seção 13).

---

## 11. Comandos CLI

Execute via: `python -m executor.main <comando> [opções]`

### `list`
Lista todos os robôs cadastrados no manifesto.

```bash
python -m executor.main list
```

**Quando usar:** para ver rapidamente quais robôs existem e seus IDs.

---

### `validate`
Valida o manifesto `executor/config.py` sem executar nada.

```bash
python -m executor.main validate
```

**Quando usar:** após editar `config.py`. Retorna código 1 se houver erros.

---

### `dry-run`
Simula o que seria executado, exibindo informações detalhadas de cada robô (schedule, tags, env_overrides, existência do diretório).

```bash
python -m executor.main dry-run
```

**Quando usar:** para verificar se a configuração está correta antes de rodar.

---

### `run`
Executa um robô específico, independente do schedule.

```bash
python -m executor.main run --robot robo_nb_cobcloud_r2
```

**Quando usar:** para execução manual forçada de um único robô.
Atualiza `runtime_state.json` e `runtime_progress.json`.

---

### `run-all`
Executa todos os robôs com `enabled: True`, em sequência.

```bash
python -m executor.main run-all
```

**Quando usar:** para rodar o lote completo manualmente (ex: teste de integração, execução de emergência).
O lote não para em falhas individuais — executa todos e reporta o resumo.

---

### `schedule-check`
Verifica quais robôs estão "due" (prontos para executar) neste momento, exibindo o motivo detalhado.

```bash
python -m executor.main schedule-check
```

**Quando usar:** para debug de schedules — verificar por que um robô está ou não sendo executado.

---

### `run-due`
Executa apenas os robôs que estão "due" neste momento conforme seus schedules.

```bash
python -m executor.main run-due
```

**Quando usar:** em um cron externo (ex: Windows Task Scheduler) a cada minuto,
delegando ao executor a decisão de quais robôs rodar.

---

### `loop`
Loop contínuo: a cada `--sleep` segundos, verifica e executa robôs due.

```bash
python -m executor.main loop --sleep 60
```

**Quando usar:** quando não há cron externo disponível. Mantém o executor rodando
em foreground. Ctrl+C encerra de forma limpa.

**Parâmetros:**
- `--sleep N`: intervalo em segundos entre ciclos (default: 60)

---

### `progress`
Inspeciona `runtime_progress.json` e exibe o status atual de forma legível.

```bash
python -m executor.main progress
```

**Quando usar:** para ver o estado da última execução (ou de uma execução em
andamento em outro terminal). Exibe barra de progresso, contadores e status
individual de cada robô com percent/phase/message/error.

---

## 12. Exemplos Reais de Configuração

### Robô simples sem agendamento

```python
{
    "id": "robo_relatorio_diario",
    "name": "Relatório Diário",
    "path": "robo-relatorio-diario",
    "entry_module": "main",
    "entry_function": "run_once",
    "execution_mode": "direct",
    "enabled": True,
    "timeout_seconds": 900,
    "uses_status_json": True,
    "uses_state_json": False,
    "allow_concurrency": False,
    "tags": ["relatorio", "http"],
    "schedule": {"mode": "disabled"},
}
```

### Robô com intervalo de 30 minutos em dias úteis

```python
{
    "id": "robo_sync_db",
    "name": "Sync Database",
    "path": "robo-sync-db",
    "entry_module": "main",
    "entry_function": "run_once",
    "execution_mode": "direct",
    "enabled": True,
    "timeout_seconds": 600,
    "uses_status_json": False,
    "uses_state_json": False,
    "allow_concurrency": False,
    "tags": ["database", "sync"],
    "schedule": {
        "mode": "interval",
        "interval_minutes": 30,
        "timezone": "America/Campo_Grande",
        "weekdays": [0, 1, 2, 3, 4],
        "daily_window": {"start": "08:00", "end": "18:00"},
    },
    "env_overrides": {"DB_HOST": "prod-server"},
}
```

### Robô com horários fixos e período limitado

```python
{
    "id": "robo_cobranca_mensal",
    "name": "Cobrança Mensal",
    "path": "robo-cobranca-mensal",
    "entry_module": "main",
    "entry_function": "run_once",
    "execution_mode": "subprocess",
    "enabled": True,
    "timeout_seconds": 3600,
    "uses_status_json": True,
    "uses_state_json": True,
    "allow_concurrency": False,
    "tags": ["cobranca", "selenium", "checkpoint"],
    "schedule": {
        "mode": "fixed_times",
        "times": ["08:00", "12:00", "17:00"],
        "timezone": "America/Campo_Grande",
        "weekdays": [0, 1, 2, 3, 4],
        "start_date": "2026-04-01",
        "end_date": "2026-04-30",
    },
}
```

### Robô de execução única

```python
{
    "id": "robo_migracao_dados",
    "name": "Migração de Dados",
    "path": "robo-migracao-dados",
    "entry_module": "main",
    "entry_function": "run_once",
    "execution_mode": "direct",
    "enabled": True,
    "timeout_seconds": 7200,
    "uses_status_json": True,
    "uses_state_json": False,
    "allow_concurrency": False,
    "tags": ["migracao", "database"],
    "schedule": {
        "mode": "one_time",
        "run_at": "2026-04-01T02:00:00-04:00",
    },
}
```

---

## 13. Como um Robô Pode Reportar Progresso

### Via `RobotProgressReporter` (recomendado)

Use o helper oficial em `executor/progress.py`. Funciona em robôs `subprocess`
**e** `direct`. Se as variáveis de ambiente não estiverem definidas (ex: robô
executado fora do executor), todos os métodos são no-ops silenciosos.

**Padrão de importação recomendado** (funciona dentro e fora do executor):

```python
try:
    from executor.progress import RobotProgressReporter as _RPR
    _reporter = _RPR.from_env()
except ImportError:
    class _RPR:  # type: ignore[no-redef]
        active = False
        def update(self, **kw): pass
        def done(self, msg=""): pass
        def fail(self, error=""): pass
    _reporter = _RPR()
```

**Uso em `run_once()`:**

```python
def run_once():
    _reporter.update(percent=10, phase="init",          message="Iniciando...")
    # ... lógica do robô ...
    _reporter.update(percent=50, phase="processamento", message="Processando lote...")
    # ... mais lógica ...
    _reporter.update(percent=90, phase="salvando",      message="Gravando arquivo...")
    _reporter.done("Concluido com sucesso.")

    # Em caso de erro (no bloco except):
    # _reporter.fail(str(e))
```

**API completa:**

| Método | Descrição |
|--------|-----------|
| `RobotProgressReporter.from_env()` | Cria reporter lendo env vars do executor |
| `reporter.active` | `True` se conectado ao executor |
| `reporter.update(percent, phase, message)` | Atualiza percentual, fase e mensagem |
| `reporter.done(message)` | Marca como concluído (percent=100) |
| `reporter.fail(error)` | Marca como falhou com mensagem de erro |

### Convenções de `phase` e `percent`

Não há convenção obrigatória, mas o padrão adotado nos robôs adaptados é:

| Fase          | `percent` típico | Significado                              |
|---------------|:----------------:|------------------------------------------|
| `init`        | 5–15%            | Carregando env, inicializando recursos   |
| `driver`      | 10–20%           | Criando Selenium/Playwright WebDriver    |
| `login`       | 25–35%           | Autenticação realizada                   |
| `sql`         | 30–50%           | Executando consulta SQL                  |
| `relatorio`   | 40–55%           | Gerando relatório no sistema web         |
| `download`    | 55–70%           | Baixando arquivo do sistema              |
| `file-gen`    | 60–80%           | Gerando arquivo de saída                 |
| `parquet`     | 70–85%           | Convertendo formato do arquivo           |
| `finalizando` | 90–95%           | Logout, limpeza e finalização            |

### Como o executor exibe o progresso granular em tempo real

Durante a execução de cada robô, o executor inicia uma **thread de background**
(`LiveProgressPoller`) que lê `runtime_progress.json` a cada 2 segundos e imprime
uma linha quando o `percent` ou a `phase` do robô muda:

```
  >> [#######.........] 35%  [sql]            Executando consulta SQL no banco...
  >> [##############..] 70%  [file-gen]       Gerando arquivo XLSX...
  >> [################] 95%  [finalizando]    Finalizando execucao...
```

**Limitações do LiveProgressPoller:**

- O primeiro poll ocorre 0,5 segundos após o início da execução. Robôs que
  completam em menos de 0,5s não terão linhas de progresso exibidas.
- Robôs que não chamam `_reporter.update()` não terão linhas de progresso
  granular — apenas o resultado final é exibido.
- O poller imprime apenas quando `percent > 0` e algo mudou desde o último poll.
  Fases muito curtas podem ser puladas se a mudança ocorrer entre dois polls.

### Para robôs que não usam o helper

O executor registra automaticamente as fases macro `pending → running → finished`
com base no início e fim da execução. Nenhuma adaptação é necessária.

---

## 13.1 Robôs Adaptados com Progresso Granular

### `robo-nb-cobcloud-r2` (modo `direct`)

Robô de consulta SQL que gera arquivo de saída. 4 etapas reportadas:

| Etapa | `percent` | `phase`      | Descrição                             |
|-------|:---------:|--------------|---------------------------------------|
| 1     | 10%       | `init`       | Carregando variáveis de ambiente      |
| 2     | 35%       | `sql`        | Executando consulta SQL               |
| 3     | 70%       | `file-gen`   | Gerando arquivo (XLSX, CSV, etc.)     |
| 4     | 95%       | `finalizando`| Finalizando execução                  |

### `robo-nb-elaw-r1` (modo `subprocess`)

Robô de automação web com Selenium para geração de relatórios. 6 etapas:

| Etapa | `percent` | `phase`      | Descrição                             |
|-------|:---------:|--------------|---------------------------------------|
| 1     | 5%        | `init`       | Carregando variáveis de ambiente      |
| 2a    | 15%       | `driver`     | Criando WebDriver do Selenium         |
| 2b    | 30%       | `login`      | Login realizado com sucesso           |
| 3     | 45%       | `relatorio`  | Gerando relatório de processos        |
| 4     | 60%       | `download`   | Baixando relatório                    |
| 5     | 78%       | `parquet`    | Convertendo Excel para Parquet        |
| 6     | 92%       | `finalizando`| Logout e finalização                  |

---

## 14. Boas Práticas para Novos Robôs

1. **Use IDs sem espaços e com underscores**, ex: `robo_meu_modulo_v2`.
2. **Use `path` igual ao nome da pasta** com hífen para separação visual, ex: `robo-meu-modulo-v2`.
3. **Comece com `schedule: {mode: disabled}`** e só habilite agendamento quando o robô estiver estável.
4. **Use `execution_mode: subprocess`** para robôs com Selenium ou qualquer biblioteca que altere estado global.
5. **Use `env_overrides`** para separar caminhos de dev/prod em vez de hardcodar variáveis no código.
6. **Teste manualmente** com `run --robot <id>` antes de habilitar no scheduler.
7. **Valide sempre** com `validate` após editar `config.py`.
8. **Use `dry-run`** para confirmar que o schedule está configurado como esperado.

---

## 15. Debug de Falhas Comuns

### Robô não executa no schedule

```bash
python -m executor.main schedule-check
```

Verifique o campo `motivo` na saída. Causas comuns:
- `robo desabilitado no manifesto` → defina `"enabled": True`
- `schedule desabilitado` → altere `mode` para `interval` ou `fixed_times`
- `fora dos horarios fixos (proximo: HH:MM)` → não é o horário do slot ainda
- `slot 'YYYY-MM-DD HH:MM' ja executado` → já rodou neste slot, aguarde o próximo
- `dia da semana nao permitido` → verifique `weekdays`
- `fora da janela diaria` → verifique `daily_window`
- `fora do periodo configurado` → verifique `start_date`/`end_date`

### Erro de importação de módulo

Para `execution_mode: direct`:
- Verifique se o `path` em `config.py` aponta para a pasta correta
- Confirme que `entry_module.py` existe na pasta do robô
- Confirme que `entry_function` existe no módulo

### Robô `one_time` não dispara

Verifique `executor/runtime_state.json` — se `last_run_key == "one_time"`, o robô já executou.
Para re-armar, remova a entrada do robô do arquivo JSON ou defina um novo `run_at` no futuro.

### Timeout

Aumente `timeout_seconds` no manifesto ou investigue por que o robô está demorando.
Para `subprocess`, o processo é encerrado e `return_code` será `None`.

### `ModuleNotFoundError` em execução

Instale a dependência faltante:
```bash
pip install <pacote>
```
Se necessário no contexto do executor: `pip install pyarrow tzdata` são dependências comuns.

### Progresso não atualiza

Verifique se `executor/runtime_progress.json` existe e tem permissão de escrita.
O arquivo é criado automaticamente na primeira execução.

---

## 16. Dependências Necessárias

O executor usa somente a biblioteca padrão do Python 3.9+, com exceções:

| Pacote    | Motivo                                                           | Instalação              |
|-----------|------------------------------------------------------------------|-------------------------|
| `tzdata`  | Base de dados IANA de timezones para Windows (`zoneinfo` stdlib precisa dela no Windows) | `pip install tzdata` |
| `pyarrow` | Conversão de Excel para Parquet em robôs que usam `parquet_converter` | `pip install pyarrow` |

Instale com:
```bash
pip install tzdata pyarrow
```
