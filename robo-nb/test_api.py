"""
Script de teste para verificar se a API pode ser iniciada.
Execute: python test_api.py
"""
import sys
from pathlib import Path

# CRÍTICO: Importar logging padrão ANTES de adicionar python-core ao path
# Isso garante que o módulo padrão seja usado, não nosso diretório
import logging as _ensure_std_logging
# Verificar se é o módulo padrão
if not hasattr(_ensure_std_logging, 'getLogger'):
    raise ImportError("Módulo logging padrão não está disponível!")

# Salvar referência ao módulo padrão ANTES de adicionar python-core
_std_logging_module = _ensure_std_logging
_std_logging_file = _ensure_std_logging.__file__

# Adicionar python-core ao path
core_path = Path(__file__).parent.parent / 'python-core'

# Verificar se o diretório logging problemático ainda existe
logging_dir = core_path / 'logging'
if logging_dir.exists():
    print(f"⚠️  ATENÇÃO: Diretório 'logging' ainda existe em {logging_dir}")
    print("   Mas logging padrão já foi importado, então não deve causar problema.")

# Adicionar python-core ao path normalmente
# Como já importamos logging antes, nosso diretório não vai sobrescrever
if str(core_path) not in sys.path:
    sys.path.insert(0, str(core_path))

# Verificar se logging ainda é o módulo padrão após adicionar ao path
import logging as _check_logging
if _check_logging.__file__ != _std_logging_file:
    print("⚠️  ATENÇÃO: logging foi sobrescrito! Restaurando...")
    # Remover nosso logging do sys.modules se existir
    if 'logging' in sys.modules:
        del sys.modules['logging']
    # Restaurar o módulo padrão
    sys.modules['logging'] = _std_logging_module
    import logging
    # Verificar novamente
    if logging.__file__ != _std_logging_file:
        print("❌ ERRO: Não foi possível restaurar logging padrão!")
        sys.exit(1)
    print("✅ logging padrão restaurado com sucesso")

# Adicionar raiz do projeto ao path
robot_path = Path(__file__).parent
sys.path.insert(0, str(robot_path))

print("=" * 60)
print("TESTE DE IMPORTAÇÕES - API do Robô NB")
print("=" * 60)

try:
    print("\n1. Testando importação do python-core...")
    from http_api.base_api import BaseRobotAPI
    print("   ✅ BaseRobotAPI importado com sucesso")
except Exception as e:
    print(f"   ❌ Erro ao importar BaseRobotAPI: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n2. Testando importação do main...")
    from main import run_once
    print("   ✅ run_once importado com sucesso")
except Exception as e:
    print(f"   ❌ Erro ao importar run_once: {e}")
    print(f"   ⚠️  Isso pode ser normal se o main.py não existir ainda")
    run_once = None

try:
    print("\n3. Testando criação da API...")
    api = BaseRobotAPI(
        robot_path=str(robot_path),
        robot_name="NB - Relatórios",
        port=8001
    )
    print("   ✅ API criada com sucesso")
except Exception as e:
    print(f"   ❌ Erro ao criar API: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

try:
    print("\n4. Testando app FastAPI...")
    app = api.get_app()
    print("   ✅ App FastAPI criado com sucesso")
except Exception as e:
    print(f"   ❌ Erro ao criar app: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ TODOS OS TESTES PASSARAM!")
print("=" * 60)
print("\nA API pode ser iniciada. Execute:")
print("   python api\\server.py")
print("\nOu use uvicorn diretamente:")
print("   uvicorn api.server:app --host 0.0.0.0 --port 8001")
