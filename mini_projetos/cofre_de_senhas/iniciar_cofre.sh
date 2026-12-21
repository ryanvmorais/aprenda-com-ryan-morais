#!/usr/bin/env bash
# Inicia o Cofre de Senhas com o uv, que instala o pacote cryptography sozinho.
set -euo pipefail

clear
echo "=================================================="
echo "   INICIANDO COFRE DE SENHAS..."
echo "=================================================="

if ! command -v uv &> /dev/null; then
    echo "[ERRO] O uv não foi encontrado!"
    echo "O cofre precisa do pacote cryptography, que o uv instala sozinho."
    echo "Instale o uv em: https://docs.astral.sh/uv/"
    exit 1
fi

echo "[OK] uv detectado. Iniciando o cofre..."
uv run main.py
