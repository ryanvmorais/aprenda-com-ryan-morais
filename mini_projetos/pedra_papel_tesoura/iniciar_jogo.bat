@echo off
REM Inicia o Pedra, Papel e Tesoura com o uv ou, sem ele, com o Python. Pre-requisito: um dos dois.
title Iniciando Pedra, Papel e Tesoura...
cls

echo ===========================================
echo   VERIFICANDO AMBIENTE...
echo ===========================================

where uv >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] uv detectado. Iniciando o jogo...
    uv run main.py
    pause
    exit
)

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] Nem uv nem Python foram encontrados!
    echo Instale o uv em: https://docs.astral.sh/uv/
    echo Ou o Python em: https://python.org
    pause
    exit
)

echo [OK] Python detectado (sem uv). Iniciando o jogo...
REM Programa, pause e exit num bloco: o cmd le o bloco inteiro de uma vez,
REM e o Ctrl+C nao o faz perguntar se encerra o arquivo em lotes.
(
    python main.py
    pause
    exit
)
