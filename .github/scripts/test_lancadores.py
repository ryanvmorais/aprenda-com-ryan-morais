"""
Testes do que os lançadores do Windows (`mini_projetos/*/iniciar_*.bat`) prometem ao Ctrl+C.

A promessa: o Ctrl+C encerra o programa, que se despede, sem que o cmd.exe pergunte em seguida
"Deseja finalizar o arquivo em lotes (S/N)?". O Ctrl+C chega a todos os processos do console,
inclusive ao cmd.exe que roda o lançador, e ele só faz a pergunta quando volta a ler o arquivo,
na linha seguinte. Com o programa, o `pause` e o `exit` num bloco entre parênteses, o cmd.exe
lê o bloco inteiro de uma vez e o `exit` termina antes da próxima leitura: a pergunta não sai,
nem com um segundo Ctrl+C no `pause`.
Isolamento: os lançadores são lidos como texto; nada é executado. O comportamento do cmd.exe
foi conferido no Windows, com o Ctrl+C no menu, no meio de um programa e no `pause`.
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

# A raiz do repositório, dois níveis acima desta pasta (.github/scripts/).
_RAIZ = Path(__file__).resolve().parents[2]

# O que vem logo depois da linha que roda o programa, na ordem, dentro do bloco.
_FIM_DO_BLOCO = ["pause", "exit", ")"]


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------


def programas_desprotegidos(texto: str) -> list[int]:
    """Diz quais linhas rodam o programa fora do bloco que evita a pergunta do cmd.exe.

    Args:
        texto (str): O conteúdo de um lançador `.bat`.

    Returns:
        list[int]: O número (contado de 1) de cada linha que roda o `main.py` sem ser seguida
            de `pause`, `exit` e `)`.
    """
    linhas = [linha.strip().lower() for linha in texto.splitlines()]
    return [
        numero
        for numero, linha in enumerate(linhas, start=1)
        if linha.endswith("main.py") and linhas[numero : numero + 3] != _FIM_DO_BLOCO
    ]


# ---------------------------------------------------------------------------
# Testes
# ---------------------------------------------------------------------------


def test_programas_desprotegidos_acusa_o_programa_fora_do_bloco() -> None:
    # O controle do teste dos lançadores: a forma antiga, com o programa e o `pause` soltos no
    # fim do arquivo, é acusada; a protegida, dentro do `if`, não.
    lancador = (
        "@echo off\r\n"
        "where uv >nul 2>&1\r\n"
        "if %errorlevel% equ 0 (\r\n"
        "    uv run main.py\r\n"
        "    pause\r\n"
        "    exit\r\n"
        ")\r\n"
        "python main.py\r\n"
        "pause\r\n"
    )
    assert programas_desprotegidos(lancador) == [8]


def test_cada_lancador_roda_o_programa_dentro_do_bloco_com_pause_e_exit() -> None:
    lancadores = sorted(_RAIZ.glob("mini_projetos/*/iniciar_*.bat"))
    # Sem nenhum lançador achado, o teste passaria sem conferir nada.
    assert lancadores
    for lancador in lancadores:
        texto = lancador.read_text(encoding="utf-8")
        assert "main.py" in texto, lancador.name
        assert programas_desprotegidos(texto) == [], lancador.relative_to(_RAIZ)
