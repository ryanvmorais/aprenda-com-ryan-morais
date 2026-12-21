@echo off
REM Inicia a calculadora com o uv. Pre-requisito: uv instalado.
title Calculadora Simples em Python
cls

echo ===========================================
echo   VERIFICANDO AMBIENTE (uv)...
echo ===========================================

uv --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] uv nao encontrado!
    echo Instale em: https://docs.astral.sh/uv/getting-started/installation/
    pause
    exit
)

echo [OK] uv detectado. Abrindo calculadora...
REM Programa, pause e exit num bloco: o cmd le o bloco inteiro de uma vez,
REM e o Ctrl+C nao o faz perguntar se encerra o arquivo em lotes.
(
    uv run main.py
    pause
    exit
)
