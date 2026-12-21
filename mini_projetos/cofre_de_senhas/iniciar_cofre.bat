@echo off
REM Inicia o Cofre de Senhas com o uv, que instala o pacote cryptography sozinho. Pre-requisito: o uv.
title Iniciando Cofre de Senhas...
cls

echo ===========================================
echo   VERIFICANDO AMBIENTE...
echo ===========================================

where uv >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] O uv nao foi encontrado!
    echo O cofre precisa do pacote cryptography, que o uv instala sozinho.
    echo Instale o uv em: https://docs.astral.sh/uv/
    pause
    exit
)

echo [OK] uv detectado. Iniciando o cofre...
REM Programa, pause e exit num bloco: o cmd le o bloco inteiro de uma vez,
REM e o Ctrl+C nao o faz perguntar se encerra o arquivo em lotes.
(
    uv run main.py
    pause
    exit
)
