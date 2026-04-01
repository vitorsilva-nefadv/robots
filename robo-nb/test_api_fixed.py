"""
Script de teste para verificar se a API pode ser iniciada.
Execute: python test_api_fixed.py
"""
import sys
from pathlib import Path

# IMPORTANTE: Importar logging padrão ANTES de adicionar python-core ao path
import logging as _std_logging
print(f"✅ Módulo logging padrão importado: {_std_logging.__file__}")

# Verificar se é o módulo padrão
if not hasattr(_std_logging, 'getLogger'):
    raise ImportError("Módulo logging padrão não está disponível!")

# Adicionar python-core ao path
core_path = Path(__file__).parent.parent / 'python-core'
print(f"📁 Adicionando ao path: {core_path}")

# Verificar se o diretório logging ainda existe
logging_dir = core_path / 'logging'
if logging_dir.exists():
    print(f"⚠️  ATENÇÃO: Diretório 'logging' ainda existe em {logging_dir}")
    print("   Isso causará conflito! Remova manualmente.")
    sys.exit(1)

# Adicionar no início para ter prioridade
if str(core_path) not in sys.path:
    sys.path.insert(0, str(core_path))

# Verificar novamente o logging após adicionar ao path
import logging as _check_logging
if not hasattr(_check_logging, 'getLogger'):
    print(f"❌ ERRO: Após adicionar python-core ao path, logging foi sobrescrito!")
    print(f"   logging.__file__: {_check_logging.__file__}")
    sys.exit(1)

print("✅ Módulo logging ainda está correto após adicionar python-core")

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
