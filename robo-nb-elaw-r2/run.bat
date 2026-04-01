@echo off
REM Script para executar o robô eLaw R2 manualmente
echo ========================================
echo Executando Robo eLaw R2...
echo ========================================
echo.

REM Navegar para o diretório do robô
cd /d "%~dp0"

REM Executar o robô
py main.py

REM Verificar código de saída
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo Execucao concluida com sucesso!
    echo ========================================
) else (
    echo.
    echo ========================================
    echo Erro na execucao! Codigo: %ERRORLEVEL%
    echo ========================================
    echo.
    echo Verifique os logs em: logs\runtime.log
)

pause
