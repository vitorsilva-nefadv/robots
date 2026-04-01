# Python Core - Infraestrutura Padrão para Robôs

Esta é a infraestrutura Python padrão que todos os robôs do Gestor NB utilizam.

## Estrutura

```
python-core/
├── http_api/              # API FastAPI padrão
│   ├── base_api.py       # Classe base para APIs dos robôs
│   └── routers/          # Routers padrão (status, logs, actions, config)
├── process_manager/      # Gerenciamento de processos
│   ├── flags.py         # Sistema de flags (stop, restart, run)
│   ├── run_manager.py    # Gerenciamento local de processos
│   └── supervisor_client.py  # Cliente supervisor (Fase 4)
├── env_manager/          # Gerenciamento de .env
│   ├── env_loader.py    # Carregamento de variáveis
│   └── env_writer.py    # Atualização de variáveis
├── logging/              # Sistema de logs
│   └── setup_logger.py  # Logger padronizado
├── scheduler/            # Sistema de agendamento
│   ├── rules.py         # Validação de regras
│   ├── evaluator.py     # Avaliação de execução
│   └── cron_simulator.py # Simulador de cron
├── utils/                # Utilitários genéricos
│   ├── file_utils.py    # Manipulação de arquivos
│   ├── time_utils.py    # Manipulação de tempo
│   └── json_utils.py    # Manipulação de JSON
├── status_manager.py     # Gerenciamento de status.json
└── requirements.txt     # Dependências Python
```

## Instalação

```bash
cd robots/python-core
pip install -r requirements.txt
```

## Uso

### API Padrão

Todos os robôs têm a mesma API FastAPI com os seguintes endpoints:

- `GET /status` - Status do robô
- `GET /logs` - Logs do robô
- `GET /logs/error` - Logs de erro
- `POST /action/start` - Iniciar robô
- `POST /action/stop` - Parar robô
- `POST /action/restart` - Reiniciar robô
- `POST /action/run-once` - Executar uma vez (Fase 3)
- `POST /config/update` - Atualizar configuração
- `GET /config` - Obter configurações

### Exemplo de uso em um robô

```python
from http_api.base_api import BaseRobotAPI

# Criar API do robô
api = BaseRobotAPI(
    robot_path="robots/nb-reports",
    robot_name="NB - Relatórios",
    port=8001
)

# Executar API
api.run()
```

### Sistema de Flags

```python
from process_manager.flags import FlagManager

flags = FlagManager("robots/nb-reports")

# Verificar flags
if flags.check_stop():
    # Parar execução
    pass

# Criar flags
flags.set_stop()
flags.set_restart()
```

### Sistema de Logs

```python
from robot_logging.setup_logger import get_logger

logger = get_logger("robots/nb-reports")
logger.info("Mensagem de informação")
logger.error("Mensagem de erro", exc_info=True)
```

### Gerenciamento de Status

```python
from status_manager import StatusManager

status = StatusManager("robots/nb-reports")
status.set_running(True, pid=1234)
status.set_error("Erro ocorrido")
status_data = status.get()
```

### Gerenciamento de .env

```python
from env_manager.env_loader import EnvLoader
from env_manager.env_writer import EnvWriter

# Carregar variáveis
loader = EnvLoader("robots/nb-reports")
value = loader.get("API_KEY")

# Atualizar variáveis
writer = EnvWriter("robots/nb-reports")
writer.set("API_KEY", "novo_valor")
```

## Fases de Implementação

- **Fase 2** (Atual): Infraestrutura Python Core criada
- **Fase 3**: Integração dos robôs reais (NB e eLaw)
- **Fase 4**: Integração com Supervisor
