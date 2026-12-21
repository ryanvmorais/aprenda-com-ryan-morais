"""Testes para main.py.

Estratégia de isolamento: quase todas as funções do programa são puras, e os
testes as chamam com um valor e conferem o que elas devolvem, inclusive os
textos do resultado, que são devolvidos e não impressos. O que vem de fora entra
por parâmetro: o `LeitorFalso` devolve as respostas na ordem e guarda cada
pedido, sem `monkeypatch` em `input`, e o relógio falso devolve instantes de uma
lista, para o tempo mostrado ser sempre o mesmo. A saída de `main()` se confere
com o `capsys`. O único `monkeypatch` da suíte troca `limpar_tela` por uma
função que só conta as chamadas, porque ela chama `os.system`, um efeito de
terminal.
"""

from __future__ import annotations

import ast
import inspect
import time
import unicodedata
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

import main as modulo_main
from main import (
    CONTAS_DA_DORA,
    LARGURA,
    OPCOES,
    SEPARADOR,
    Conta,
    Relogio,
    cortar,
    descrever_nivel_1,
    descrever_nivel_2,
    desfazer_base64,
    exibir_tela,
    formatar_tempo,
    guardar_base64,
    guardar_texto_puro,
    juntar_contas,
    ler_texto_puro,
    listar_contas,
    main,
    opcao_nivel_1,
    opcao_nivel_2,
    separar_contas,
)

# A largura máxima de cada linha do programa, para o quadro caber num terminal
# estreito.
LARGURA_MAXIMA = 54

# O pedido do menu, igual ao do `main.py`.
PEDIDO_OPCAO = "Escolha uma opção: "

# O título do quadro, que abre cada volta do menu.
TITULO = "======== COFRE DE SENHAS ========"

# As despedidas, pelo menu e pelo Ctrl+C.
DESPEDIDA = "Até a próxima! 👋\n"
ENCERRADA = "\nCofre de senhas encerrado. Até a próxima! 👋\n"

# Os instantes do relógio falso no nível 2: 0,3 ms entre o início e o fim.
INSTANTES_DO_NIVEL_2 = (10.0, 10.0003)


class LeitorFalso:
    """Simula o teclado: devolve as respostas na ordem e guarda cada pedido.

    Attributes:
        pedidos (list[str]): Texto de cada pedido recebido, na ordem.
    """

    def __init__(self, *respostas: str) -> None:
        """Guarda as respostas a devolver.

        Args:
            *respostas (str): Respostas a devolver, uma por chamada.
        """
        self._respostas: Iterator[str] = iter(respostas)
        self.pedidos: list[str] = []

    def __call__(self, pedido: str) -> str:
        """Registra o pedido e devolve a próxima resposta.

        Args:
            pedido (str): Texto que o programa mostraria antes de ler o teclado.

        Returns:
            str: A próxima resposta da sequência.
        """
        self.pedidos.append(pedido)
        return next(self._respostas)


class LeitorQueInterrompe(LeitorFalso):
    """Simula o teclado e, acabadas as respostas, uma interrupção.

    Attributes:
        pedidos (list[str]): Texto de cada pedido recebido, na ordem.
    """

    def __init__(self, excecao: type[BaseException], *respostas: str) -> None:
        """Guarda a exceção e as respostas a devolver antes dela.

        Args:
            excecao (type[BaseException]): `KeyboardInterrupt` (Ctrl+C) ou
                `EOFError` (fim da entrada).
            *respostas (str): Respostas a devolver antes da interrupção.
        """
        super().__init__(*respostas)
        self._excecao = excecao

    def __call__(self, pedido: str) -> str:
        """Devolve a próxima resposta ou, sem nenhuma, lança a exceção.

        Args:
            pedido (str): Texto que o programa mostraria antes de ler o teclado.

        Returns:
            str: A próxima resposta da sequência.

        Raises:
            BaseException: A exceção guardada, quando as respostas acabam.
        """
        try:
            return super().__call__(pedido)
        except StopIteration:
            raise self._excecao from None


def relogio_falso(*instantes: float) -> Relogio:
    """Monta um relógio que devolve os instantes dados, um por chamada.

    Args:
        *instantes (float): Os instantes a devolver, em segundos, na ordem.

    Returns:
        Relogio: Uma função sem argumentos que devolve o próximo instante.
    """
    return iter(instantes).__next__


@pytest.fixture(autouse=True)
def limpezas(monkeypatch: pytest.MonkeyPatch) -> list[None]:
    """Troca `limpar_tela` por uma função que só conta as chamadas.

    Args:
        monkeypatch (pytest.MonkeyPatch): A fixture do pytest.

    Returns:
        list[None]: Um item por limpeza de tela pedida.
    """
    chamadas: list[None] = []
    monkeypatch.setattr(modulo_main, "limpar_tela", lambda: chamadas.append(None))
    return chamadas


def colunas(linha: str) -> int:
    """Conta quantas colunas do terminal uma linha ocupa.

    Os caracteres largos (como 🔒 e 💡) ocupam duas colunas.

    Args:
        linha (str): Uma linha de texto, sem "\\n".

    Returns:
        int: A largura da linha em colunas.
    """
    return sum(
        2 if unicodedata.east_asian_width(caractere) in ("W", "F") else 1
        for caractere in linha
    )


def fim_do_resultado(texto: str) -> list[str]:
    """Recorta o resultado a partir da linha do defeito.

    Args:
        texto (str): O resultado de uma opção.

    Returns:
        list[str]: A linha do defeito (❌) e as que vêm depois dela.
    """
    linhas = texto.splitlines()
    return linhas[linhas.index(next(linha for linha in linhas if "❌" in linha)) :]


# ---------------------------------------------------------------------------
# Contas
# ---------------------------------------------------------------------------


def test_juntar_contas_uma_por_linha_sem_quebra_no_fim() -> None:
    texto = juntar_contas(CONTAS_DA_DORA)
    assert texto.splitlines()[0] == "Banco Girândola;dora.exemplo;Lua-cheia-47"
    assert len(texto.splitlines()) == 4
    assert not texto.endswith("\n")


def test_separar_contas_desfaz_juntar_contas() -> None:
    assert separar_contas(juntar_contas(CONTAS_DA_DORA)) == CONTAS_DA_DORA


def test_separar_contas_devolve_contas_com_os_campos_nomeados() -> None:
    conta = separar_contas("Banco Girândola;dora.exemplo;Lua-cheia-47")[0]
    assert conta == Conta("Banco Girândola", "dora.exemplo", "Lua-cheia-47")
    assert conta.senha == "Lua-cheia-47"


def test_nenhum_campo_das_contas_tem_o_separador_nem_quebra_de_linha() -> None:
    # Um `;` ou uma quebra de linha num campo quebraria a volta de
    # `separar_contas` (ADR-2).
    for conta in CONTAS_DA_DORA:
        for campo in conta:
            assert SEPARADOR not in campo, campo
            assert "\n" not in campo, campo


def test_todo_email_das_contas_usa_o_dominio_de_exemplo() -> None:
    emails = [conta.usuario for conta in CONTAS_DA_DORA if "@" in conta.usuario]
    # O controle: há e-mail nas contas, e o teste não passa por lista vazia.
    assert emails
    for email in emails:
        assert email.endswith("@example.com"), email


# ---------------------------------------------------------------------------
# Cofres
# ---------------------------------------------------------------------------


def test_arquivo_do_nivel_1_traz_as_quatro_senhas_legiveis() -> None:
    arquivo = guardar_texto_puro(CONTAS_DA_DORA)
    for conta in CONTAS_DA_DORA:
        assert conta.senha.encode("utf-8") in arquivo


def test_arquivo_do_nivel_2_nao_traz_nenhuma_senha_legivel() -> None:
    # O controle é o teste acima: a mesma busca, no arquivo do nível 1, acha as
    # quatro senhas.
    arquivo = guardar_base64(CONTAS_DA_DORA)
    for conta in CONTAS_DA_DORA:
        assert conta.senha.encode("utf-8") not in arquivo


def test_tamanho_dos_arquivos_dos_niveis_1_e_2() -> None:
    # Os tamanhos do design: 169 bytes de texto viram 228 em Base64 (cada 3
    # bytes viram 4 caracteres).
    assert len(guardar_texto_puro(CONTAS_DA_DORA)) == 169
    assert len(guardar_base64(CONTAS_DA_DORA)) == 228


def test_ler_texto_puro_devolve_as_contas_sem_chave() -> None:
    assert ler_texto_puro(guardar_texto_puro(CONTAS_DA_DORA)) == CONTAS_DA_DORA


def test_desfazer_base64_devolve_as_contas_sem_chave() -> None:
    assert desfazer_base64(guardar_base64(CONTAS_DA_DORA)) == CONTAS_DA_DORA


# ---------------------------------------------------------------------------
# Textos
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("segundos", "texto"),
    [
        (0.0, "menos de 0,1 ms"),
        (0.00004, "menos de 0,1 ms"),
        (0.0001, "0,1 ms"),
        (0.0003, "0,3 ms"),
        (0.0814, "81,4 ms"),
        (0.5, "500,0 ms"),
        (1.0, "1,0 s"),
        (7.6, "7,6 s"),
        (16.1, "16,1 s"),
    ],
)
def test_formatar_tempo_em_ms_ou_s_com_virgula(segundos: float, texto: str) -> None:
    assert formatar_tempo(segundos) == texto


def test_cortar_deixa_a_linha_que_cabe() -> None:
    linha = "a" * LARGURA
    assert cortar(linha) == linha


def test_cortar_corta_a_linha_um_caractere_acima() -> None:
    cortada = cortar("a" * (LARGURA + 1))
    assert cortada == "a" * (LARGURA - 1) + "…"
    assert len(cortada) == LARGURA


def test_listar_contas_uma_linha_por_conta() -> None:
    assert listar_contas(CONTAS_DA_DORA) == [
        "- Banco Girândola: dora.exemplo / Lua-cheia-47",
        "- Correio Pombal: dora@example.com / cafe.com.bolo",
        "- Loja Tamanduá: dora.exemplo / Meia9furada",
        "- Rede Varanda: doradoexemplo / rede&sombra22",
    ]


def test_descrever_nivel_1_mostra_o_arquivo_como_esta() -> None:
    texto = descrever_nivel_1(guardar_texto_puro(CONTAS_DA_DORA))
    linhas = texto.splitlines()
    assert linhas[0] == "📄 O arquivo, como quem o copiou o vê (169 bytes):"
    assert linhas[1:5] == juntar_contas(CONTAS_DA_DORA).splitlines()


def test_descrever_nivel_2_mostra_o_base64_cortado_e_as_contas() -> None:
    arquivo = guardar_base64(CONTAS_DA_DORA)
    texto = descrever_nivel_2(arquivo, CONTAS_DA_DORA, 0.0003)
    linhas = texto.splitlines()
    assert linhas[0] == "📄 O arquivo em Base64 (228 bytes):"
    assert linhas[1] == cortar(arquivo.decode("ascii"))
    assert linhas[1].endswith("…")
    assert linhas[2] == "🔓 Desfeito pelo b64decode em 0,3 ms:"
    assert linhas[3:7] == listar_contas(CONTAS_DA_DORA)


@pytest.mark.parametrize(
    ("montar", "defeito", "correcao"),
    [
        (
            opcao_nivel_1,
            "❌ Quem copia o arquivo lê tudo, sem senha.",
            "💡 O nível 2 disfarça o texto em Base64.",
        ),
        (
            lambda: opcao_nivel_2(relogio_falso(*INSTANTES_DO_NIVEL_2)),
            "❌ Base64 é codificação, não cifra: não tem chave.",
            "💡 O nível 3 cifra com o AES-GCM, e a chave vem",
        ),
    ],
)
def test_cada_nivel_termina_com_o_defeito_e_a_correcao(
    montar: Callable[[], str], defeito: str, correcao: str
) -> None:
    # O resultado é montado dentro do teste, não na coleta: um defeito no
    # programa falha este teste, em vez de interromper a suíte inteira.
    fim = fim_do_resultado(montar())
    assert fim[0] == defeito
    assert fim[1] == correcao
    # Depois da correção, só a continuação dela, recuada.
    assert all(linha.startswith("   ") for linha in fim[2:])


# ---------------------------------------------------------------------------
# Opções
# ---------------------------------------------------------------------------


def test_opcao_nivel_1_mostra_as_contas_da_dora() -> None:
    assert opcao_nivel_1() == descrever_nivel_1(guardar_texto_puro(CONTAS_DA_DORA))


def test_opcao_nivel_2_mede_o_tempo_com_o_relogio_recebido() -> None:
    texto = opcao_nivel_2(relogio_falso(*INSTANTES_DO_NIVEL_2))
    assert texto == descrever_nivel_2(
        guardar_base64(CONTAS_DA_DORA), CONTAS_DA_DORA, 0.0003
    )
    assert "em 0,3 ms" in texto


# ---------------------------------------------------------------------------
# Largura das linhas
# ---------------------------------------------------------------------------


def textos_do_programa() -> list[str]:
    """Monta um resultado de cada tipo e a mensagem de erro do menu.

    Returns:
        list[str]: Os resultados das opções e a mensagem de opção inválida.
    """
    return [
        opcao_nivel_1(),
        descrever_nivel_2(guardar_base64(CONTAS_DA_DORA), CONTAS_DA_DORA, 0.0),
        descrever_nivel_2(guardar_base64(CONTAS_DA_DORA), CONTAS_DA_DORA, 999.9),
        f"❌ Opção inválida. Digite um número de 1 a {len(OPCOES)}.",
    ]


def test_nenhuma_linha_dos_textos_passa_da_largura_maxima() -> None:
    for texto in textos_do_programa():
        for linha in texto.splitlines():
            assert colunas(linha) <= LARGURA_MAXIMA, linha


def test_o_pedido_nao_passa_da_largura_maxima() -> None:
    assert colunas(PEDIDO_OPCAO) <= LARGURA_MAXIMA


def test_nenhuma_linha_do_quadro_passa_da_largura_maxima(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exibir_tela("")
    for texto in textos_do_programa():
        exibir_tela(texto)
    for linha in capsys.readouterr().out.splitlines():
        assert colunas(linha) <= LARGURA_MAXIMA, linha


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def ultima_tela(saida: str) -> str:
    """Recorta a saída a partir do último título, como o terminal limpo mostraria.

    Args:
        saida (str): Tudo o que `main()` imprimiu.

    Returns:
        str: O último quadro e o que veio depois dele.
    """
    return saida[saida.rindex(TITULO) :]


def test_main_primeira_tela_sem_resultado(capsys: pytest.CaptureFixture[str]) -> None:
    main(LeitorFalso("3"))
    assert capsys.readouterr().out.startswith(
        f"{TITULO}\n\n1 : Nível 1: texto puro\n2 : Nível 2: Base64\n3 : Sair\n\n"
    )


def test_main_mostra_titulo_resultado_e_menu_nessa_ordem(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ler = LeitorFalso("1", "3")
    main(ler)
    tela = ultima_tela(capsys.readouterr().out)
    assert tela.startswith(
        f"{TITULO}\n\n{opcao_nivel_1()}\n\n1 : Nível 1: texto puro\n"
    )
    assert ler.pedidos == [PEDIDO_OPCAO, PEDIDO_OPCAO]


@pytest.mark.parametrize(
    ("escolha", "montar"),
    [
        ("1", opcao_nivel_1),
        (" 2 ", lambda: opcao_nivel_2(relogio_falso(*INSTANTES_DO_NIVEL_2))),
    ],
)
def test_main_mostra_o_resultado_de_cada_opcao(
    capsys: pytest.CaptureFixture[str], escolha: str, montar: Callable[[], str]
) -> None:
    main(LeitorFalso(escolha, "3"), relogio_falso(*INSTANTES_DO_NIVEL_2))
    tela = ultima_tela(capsys.readouterr().out)
    assert f"\n\n{montar()}\n\n1 : Nível 1: texto puro" in tela


@pytest.mark.parametrize("entrada", ["", "0", "4", "9", "abc", "1.5", "٣", "x" * 500])
def test_main_recusa_a_opcao_invalida(
    capsys: pytest.CaptureFixture[str], entrada: str
) -> None:
    main(LeitorFalso(entrada, "3"))
    tela = ultima_tela(capsys.readouterr().out)
    assert "❌ Opção inválida. Digite um número de 1 a 3." in tela


def test_main_limpa_a_tela_a_cada_volta(
    capsys: pytest.CaptureFixture[str], limpezas: list[None]
) -> None:
    main(LeitorFalso("x", "1", "3"))
    assert len(limpezas) == 3
    assert capsys.readouterr().out.count(TITULO) == 3


def test_main_o_resultado_some_na_volta_seguinte(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(LeitorFalso("1", "x", "3"))
    tela = ultima_tela(capsys.readouterr().out)
    assert "Lua-cheia-47" not in tela


def test_main_sai_pelo_menu_com_despedida(capsys: pytest.CaptureFixture[str]) -> None:
    main(LeitorFalso("3"))
    assert capsys.readouterr().out.endswith("3 : Sair\n\n" + DESPEDIDA)


@pytest.mark.parametrize("excecao", [KeyboardInterrupt, EOFError])
@pytest.mark.parametrize("respostas", [(), ("x",), ("1",), ("1", "2")])
def test_main_sai_sem_stack_trace(
    capsys: pytest.CaptureFixture[str],
    excecao: type[BaseException],
    respostas: tuple[str, ...],
) -> None:
    ler = LeitorQueInterrompe(excecao, *respostas)
    main(ler, relogio_falso(*INSTANTES_DO_NIVEL_2))
    assert ler.pedidos[-1] == PEDIDO_OPCAO
    assert capsys.readouterr().out.endswith(ENCERRADA)


def test_main_le_o_teclado_com_o_input_e_mede_com_o_perf_counter() -> None:
    parametros = inspect.signature(main).parameters
    assert parametros["ler"].default is input
    assert parametros["relogio"].default is time.perf_counter


# ---------------------------------------------------------------------------
# Nada sai do computador
# ---------------------------------------------------------------------------


# Os módulos que o `main.py` pode importar: nenhum de rede, de arquivo ou de
# processo.
MODULOS_PREVISTOS = {
    "__future__",
    "base64",
    "collections.abc",
    "os",
    "sys",
    "time",
    "typing",
}

# O `os` e o `sys` também abrem caminho para o disco (`os.open`, `os.popen`,
# `os.remove`) e para a linha de comando (`sys.argv`): deles, só o que o
# programa usa para limpar a tela e reconfigurar a saída.
ATRIBUTOS_PREVISTOS = {("os", "name"), ("os", "system"), ("sys", "stdout")}


def inventariar(fonte: str) -> tuple[set[str], set[str], set[tuple[str, str]]]:
    """Lista os módulos, as chamadas por nome e os atributos de `os` e `sys`.

    Args:
        fonte (str): O código Python a examinar.

    Returns:
        tuple[set[str], set[str], set[tuple[str, str]]]: Os módulos importados,
            os nomes chamados direto (como `open`) e cada par (módulo, nome)
            de `os` e `sys`, lido como `os.popen` ou importado com
            `from os import popen`.
    """
    modulos: set[str] = set()
    chamadas: set[str] = set()
    atributos: set[tuple[str, str]] = set()
    for no in ast.walk(ast.parse(fonte)):
        if isinstance(no, ast.Import):
            modulos.update(apelido.name for apelido in no.names)
        elif isinstance(no, ast.ImportFrom):
            modulos.add(no.module or "")
            atributos.update((no.module or "", apelido.name) for apelido in no.names)
        elif isinstance(no, ast.Call) and isinstance(no.func, ast.Name):
            chamadas.add(no.func.id)
        elif isinstance(no, ast.Attribute) and isinstance(no.value, ast.Name):
            atributos.add((no.value.id, no.attr))
    return modulos, chamadas, {par for par in atributos if par[0] in ("os", "sys")}


def usos_do_input(fonte: str) -> list[str]:
    """Diz onde o nome `input` aparece no código.

    Args:
        fonte (str): O código Python a examinar.

    Returns:
        list[str]: Um item por aparição: "padrão do ler" quando o `input` é o
            valor padrão do parâmetro `ler` de `main`, e "linha N" em qualquer
            outro lugar.
    """
    arvore = ast.parse(fonte)
    padroes: list[ast.expr] = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.FunctionDef) and no.name == "main":
            # Os padrões casam com os últimos parâmetros, da direita para a
            # esquerda: em `def main(a, ler=input)`, o `input` é do `ler`.
            com_padrao = no.args.args[len(no.args.args) - len(no.args.defaults) :]
            padroes += [
                padrao
                for parametro, padrao in zip(com_padrao, no.args.defaults, strict=True)
                if parametro.arg == "ler"
            ]
    # O `ast.walk` anda por níveis, não pela ordem do código: a ordenação por
    # linha e coluna devolve as aparições na ordem em que se leem.
    aparicoes = sorted(
        (
            no
            for no in ast.walk(arvore)
            if isinstance(no, ast.Name) and no.id == "input"
        ),
        key=lambda no: (no.lineno, no.col_offset),
    )
    return [
        "padrão do ler"
        if any(no is padrao for padrao in padroes)
        else f"linha {no.lineno}"
        for no in aparicoes
    ]


def test_inventariar_acusa_rede_arquivo_e_linha_de_comando() -> None:
    # O controle do teste do `main.py`: cada forma que ele recusa aparece aqui.
    fonte = (
        "import os\n"
        "import socket\n"
        "import sys\n"
        "from os import remove\n"
        "open('texto.txt', 'w')\n"
        "os.popen('echo')\n"
        "os.open('texto.txt', os.O_CREAT)\n"
        "print(sys.argv)\n"
    )
    modulos, chamadas, atributos = inventariar(fonte)
    assert modulos == {"os", "socket", "sys"}
    assert not modulos <= MODULOS_PREVISTOS
    assert "open" in chamadas
    assert atributos == {
        ("os", "remove"),
        ("os", "popen"),
        ("os", "open"),
        ("os", "O_CREAT"),
        ("sys", "argv"),
    }


def test_usos_do_input_acusa_o_input_fora_do_padrao_do_ler() -> None:
    # O controle do teste do `main.py`: o `input` chamado direto e o padrão de
    # outro parâmetro aparecem como linha.
    fonte = (
        "def main(ler=input, outro=input):\n"
        "    input('Senha: ')\n"
        "def pedir(ler=input):\n"
        "    pass\n"
    )
    assert usos_do_input(fonte) == ["padrão do ler", "linha 1", "linha 2", "linha 3"]


def test_main_py_so_importa_os_modulos_previstos_e_nao_le_nem_grava_arquivo() -> None:
    fonte = Path(modulo_main.__file__).read_text(encoding="utf-8")
    modulos, chamadas, atributos = inventariar(fonte)
    assert modulos <= MODULOS_PREVISTOS
    assert "open" not in chamadas
    assert atributos <= ATRIBUTOS_PREVISTOS


def test_main_py_so_usa_o_input_como_padrao_do_ler() -> None:
    fonte = Path(modulo_main.__file__).read_text(encoding="utf-8")
    assert usos_do_input(fonte) == ["padrão do ler"]
