#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de execução manual do Robô eLaw R2
Use este script para executar o robô e ver a saída em tempo real
"""
import sys
import os
from pathlib import Path

# Garantir que estamos no diretório correto
robot_dir = Path(__file__).parent.absolute()
os.chdir(robot_dir)

print("=" * 60)
print("Executando Robô eLaw R2")
print("=" * 60)
print(f"Diretório: {robot_dir}")
print(f"Python: {sys.executable}")
print(f"Versão: {sys.version}")
print("=" * 60)
print()

try:
    # Importar e executar
    from main import run_once
    
    print("Iniciando execução...\n")
    run_once()
    
    print("\n" + "=" * 60)
    print("Execução concluída com sucesso!")
    print("=" * 60)
    
except KeyboardInterrupt:
    print("\n\nExecução interrompida pelo usuário (Ctrl+C)")
    sys.exit(1)
    
except Exception as e:
    print("\n" + "=" * 60)
    print(f"ERRO na execução: {type(e).__name__}")
    print(f"Detalhes: {str(e)}")
    print("=" * 60)
    print("\nVerifique os logs em: logs/runtime.log")
    import traceback
    traceback.print_exc()
    sys.exit(1)
