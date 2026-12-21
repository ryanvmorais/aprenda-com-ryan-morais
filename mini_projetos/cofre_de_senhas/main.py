"""Cofre de senhas via terminal — projeto educacional de guardar e de atacar.

Material de estudo para prática de uma ideia em níveis: guardar as senhas de
alguém num arquivo e ver, nível a nível, como quem copiou o arquivo as lê. O
nível 1 grava o texto das contas como está; o nível 2 o disfarça em Base64, que
é codificação e se desfaz sem chave. Cada nível termina com o defeito que o
derrubou e a peça que o nível seguinte troca no código. As contas e as senhas
são inventadas e fixas no código: o programa não pede senha, não lê nem grava
arquivo e não usa rede. Não é um gerenciador de senhas: mostra como um cofre é
construído e por que cada versão cai.

ESTRUTURA DO CÓDIGO (BASEADA EM FUNÇÕES):
1. TIPOS (Leitor, Relogio, Derivar, Avisar, Conta): Os parâmetros injetáveis e
   a conta guardada no cofre.
2. CONSTANTES (CONTAS_DA_DORA, SEPARADOR, LARGURA, OPCOES).
3. CONTAS (juntar_contas, separar_contas): As contas viram texto e voltam.
4. COFRES (guardar_texto_puro, ler_texto_puro, guardar_base64,
   desfazer_base64): O arquivo de cada nível e o caminho de volta.
5. TEXTOS (formatar_tempo, cortar, listar_contas, descrever_nivel_1,
   descrever_nivel_2): O resultado de cada opção, devolvido como texto.
6. OPÇÕES (opcao_nivel_1, opcao_nivel_2): O cofre de cada nível, montado e
   atacado.
7. INTERFACE (limpar_tela, exibir_tela): A limpeza e o desenho do quadro.
8. LOOP PRINCIPAL (main): O menu em laço e a saída com Ctrl+C.
"""

from __future__ import annotations

import base64
import os
import sys
import time
from collections.abc import Callable
from typing import NamedTuple

# No Windows, stdout sem console UTF-8 (saída redirecionada/pipe, alguns
# executores de CI) cai para cp1252 e quebra os acentos e os emojis com
# UnicodeEncodeError; reconfigurar para UTF-8 evita o crash em qualquer
# ambiente.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Tipos
# ---------------------------------------------------------------------------


# O que vem de fora do programa entra por parâmetro, para os testes passarem uma
# versão falsa: o teclado, o relógio, a derivação de chave e o aviso de
# progresso. O `type` dá um nome curto a um tipo comprido, para as assinaturas
# abaixo ficarem legíveis.

# Recebe o texto do pedido e devolve o que foi digitado, como o `input`.
type Leitor = Callable[[str], str]

# Devolve o instante atual em segundos, como o `time.perf_counter`.
type Relogio = Callable[[], float]

# Recebe a senha mestra e o sal e devolve a chave que cifra o cofre.
type Derivar = Callable[[str, bytes], bytes]

# Recebe o palpite atual e o total, para mostrar o ataque andando.
type Avisar = Callable[[int, int], None]


class Conta(NamedTuple):
    """Uma conta guardada no cofre.

    A `NamedTuple` é uma tupla com nome em cada campo: `conta.senha` se lê
    melhor que `conta[2]`, e ela continua se desempacotando no `for`, como
    `for nome, usuario, senha in contas`.

    Attributes:
        nome (str): O nome do serviço, como "Banco Girândola".
        usuario (str): O usuário ou o e-mail de entrada.
        senha (str): A senha da conta.
    """

    nome: str
    usuario: str
    senha: str


# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------


# As contas da Dora, inventadas. O e-mail usa o domínio example.com, reservado
# para exemplos pela RFC 2606: nenhuma caixa de correio real recebe nada nele.
CONTAS_DA_DORA = [
    Conta("Banco Girândola", "dora.exemplo", "Lua-cheia-47"),
    Conta("Correio Pombal", "dora@example.com", "cafe.com.bolo"),
    Conta("Loja Tamanduá", "dora.exemplo", "Meia9furada"),
    Conta("Rede Varanda", "doradoexemplo", "rede&sombra22"),
]

# O que separa nome, usuário e senha numa linha do texto das contas. Nenhum
# campo das contas tem `;`, e um teste confere isso (ADR-2).
SEPARADOR = ";"

# As colunas de uma linha do programa, para o quadro caber num terminal
# estreito. O Base64 do nível 2 é cortado nela (ADR-11).
LARGURA = 54

# O menu, numerado a partir de 1 na tela.
OPCOES = [
    "Nível 1: texto puro",
    "Nível 2: Base64",
    "Sair",
]


# ---------------------------------------------------------------------------
# Contas
# ---------------------------------------------------------------------------


def juntar_contas(contas: list[Conta]) -> str:
    """Junta as contas num texto, uma por linha, com os campos separados.

    Args:
        contas (list[Conta]): As contas a guardar.

    Returns:
        str: Uma linha por conta, como "Banco Girândola;dora.exemplo;Lua-cheia-47",
            sem quebra de linha no fim.
    """
    return "\n".join(SEPARADOR.join(conta) for conta in contas)


def separar_contas(texto: str) -> list[Conta]:
    """Separa o texto de volta nas contas: o inverso de `juntar_contas`.

    Args:
        texto (str): Uma linha por conta, com os campos separados por
            `SEPARADOR`.

    Returns:
        list[Conta]: As contas, na ordem das linhas.
    """
    # `Conta(*campos)` passa os três pedaços da linha como nome, usuário e senha.
    return [Conta(*linha.split(SEPARADOR)) for linha in texto.split("\n")]


# ---------------------------------------------------------------------------
# Cofres
# ---------------------------------------------------------------------------


def guardar_texto_puro(contas: list[Conta]) -> bytes:
    """Nível 1: grava o texto das contas como está, em bytes.

    Args:
        contas (list[Conta]): As contas a guardar.

    Returns:
        bytes: O arquivo, que é o texto das contas em UTF-8.
    """
    # Um arquivo guarda bytes, não texto: o `encode` faz a passagem, e no UTF-8
    # cada letra acentuada ocupa dois bytes.
    return juntar_contas(contas).encode("utf-8")


def ler_texto_puro(arquivo: bytes) -> list[Conta]:
    """Nível 1: lê as contas do arquivo, sem senha nem chave.

    Args:
        arquivo (bytes): O arquivo de `guardar_texto_puro`.

    Returns:
        list[Conta]: As contas guardadas.
    """
    return separar_contas(arquivo.decode("utf-8"))


def guardar_base64(contas: list[Conta]) -> bytes:
    """Nível 2: grava o arquivo do nível 1 passado pelo Base64.

    Args:
        contas (list[Conta]): As contas a guardar.

    Returns:
        bytes: O arquivo em Base64, só com letras, algarismos, "+", "/" e "=".
    """
    # A única peça que muda do nível 1 para o 2 é esta: os bytes do texto passam
    # pelo `b64encode`, que troca cada 3 bytes por 4 caracteres.
    return base64.b64encode(guardar_texto_puro(contas))


def desfazer_base64(arquivo: bytes) -> list[Conta]:
    """Nível 2: desfaz o Base64 e lê as contas, também sem senha nem chave.

    Args:
        arquivo (bytes): O arquivo de `guardar_base64`.

    Returns:
        list[Conta]: As contas guardadas.
    """
    # O `b64decode` é público e não pede chave: quem tem o arquivo tem as contas.
    return ler_texto_puro(base64.b64decode(arquivo))


# ---------------------------------------------------------------------------
# Textos
# ---------------------------------------------------------------------------


def formatar_tempo(segundos: float) -> str:
    """Escreve um tempo em milissegundos ou em segundos, com a vírgula decimal.

    Args:
        segundos (float): O tempo medido, em segundos.

    Returns:
        str: "menos de 0,1 ms" abaixo de 0,1 milissegundo, "0,3 ms" abaixo de
            1 segundo e "7,6 s" a partir dele, sempre com uma casa.
    """
    # Um tempo tão curto que a casa decimal mostraria "0,0 ms", o que parece
    # erro: o texto diz só que foi menos que isso.
    if segundos < 0.0001:
        return "menos de 0,1 ms"
    if segundos < 1:
        texto = f"{segundos * 1000:.1f} ms"
    else:
        texto = f"{segundos:.1f} s"
    return texto.replace(".", ",")


def cortar(linha: str) -> str:
    """Corta a linha que não cabe em `LARGURA` caracteres, com reticências.

    Args:
        linha (str): Uma linha do resultado.

    Returns:
        str: A linha inteira, quando cabe; senão, os primeiros `LARGURA - 1`
            caracteres e o "…".
    """
    if len(linha) <= LARGURA:
        return linha
    return linha[: LARGURA - 1] + "…"


def listar_contas(contas: list[Conta]) -> list[str]:
    """Monta uma linha legível por conta.

    Args:
        contas (list[Conta]): As contas abertas.

    Returns:
        list[str]: Uma linha por conta, como
            "- Banco Girândola: dora.exemplo / Lua-cheia-47".
    """
    return [f"- {nome}: {usuario} / {senha}" for nome, usuario, senha in contas]


def descrever_nivel_1(arquivo: bytes) -> str:
    """Monta o resultado do nível 1: o arquivo como quem o copiou o vê.

    Args:
        arquivo (bytes): O arquivo de `guardar_texto_puro`.

    Returns:
        str: O tamanho e o conteúdo do arquivo, o defeito e a correção.
    """
    linhas = [
        f"📄 O arquivo, como quem o copiou o vê ({len(arquivo)} bytes):",
        arquivo.decode("utf-8"),
        "❌ Quem copia o arquivo lê tudo, sem senha.",
        "💡 O nível 2 disfarça o texto em Base64.",
    ]
    return "\n".join(linhas)


def descrever_nivel_2(arquivo: bytes, contas: list[Conta], segundos: float) -> str:
    """Monta o resultado do nível 2: o Base64 e as contas que ele esconde.

    Args:
        arquivo (bytes): O arquivo de `guardar_base64`.
        contas (list[Conta]): As contas que `desfazer_base64` devolveu.
        segundos (float): O tempo que o `b64decode` levou.

    Returns:
        str: O tamanho e o começo do arquivo, as contas, o tempo para
            desfazê-lo, o defeito e a correção.
    """
    # O Base64 inteiro ocuparia cinco linhas sem mostrar nada além do começo.
    linhas = [
        f"📄 O arquivo em Base64 ({len(arquivo)} bytes):",
        cortar(arquivo.decode("ascii")),
        f"🔓 Desfeito pelo b64decode em {formatar_tempo(segundos)}:",
        *listar_contas(contas),
        "❌ Base64 é codificação, não cifra: não tem chave.",
        "💡 O nível 3 cifra com o AES-GCM, e a chave vem",
        "   da senha mestra.",
    ]
    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Opções
# ---------------------------------------------------------------------------


def opcao_nivel_1() -> str:
    """Guarda as contas da Dora em texto puro e devolve o resultado.

    Returns:
        str: O resultado de `descrever_nivel_1`.
    """
    return descrever_nivel_1(guardar_texto_puro(CONTAS_DA_DORA))


def opcao_nivel_2(relogio: Relogio) -> str:
    """Guarda as contas da Dora em Base64, desfaz o arquivo e devolve o resultado.

    Args:
        relogio (Relogio): Função que devolve o instante atual, como o
            `time.perf_counter`.

    Returns:
        str: O resultado de `descrever_nivel_2`, com o tempo medido.
    """
    arquivo = guardar_base64(CONTAS_DA_DORA)
    inicio = relogio()
    contas = desfazer_base64(arquivo)
    segundos = relogio() - inicio
    return descrever_nivel_2(arquivo, contas, segundos)


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------


def limpar_tela() -> None:
    """Limpa o terminal, detectando o sistema operacional automaticamente."""
    # 'nt' é o identificador interno para Windows. O comando é sempre um destes
    # dois textos fixos, nunca algo digitado pelo usuário.
    comando = "cls" if os.name == "nt" else "clear"
    os.system(comando)


def exibir_tela(resultado: str) -> None:
    """Desenha o quadro: título, resultado da ação anterior e menu.

    Args:
        resultado (str): Resultado da ação anterior, ou "" se não houver.
    """
    print("======== COFRE DE SENHAS ========")
    print()
    if resultado:
        print(resultado)
        print()
    for numero, opcao in enumerate(OPCOES, start=1):
        print(f"{numero} : {opcao}")
    print()


# ---------------------------------------------------------------------------
# Loop principal
# ---------------------------------------------------------------------------


def main(ler: Leitor = input, relogio: Relogio = time.perf_counter) -> None:
    """Roda o programa: repete o menu até o usuário sair.

    O resultado de cada opção aparece acima do menu na volta seguinte e só vive
    na variável `resultado`. Ctrl+C e o fim da entrada (Ctrl+D no Linux)
    encerram o programa em qualquer ponto com uma despedida, sem stack trace.

    Args:
        ler (Leitor, optional): Função que lê o teclado. Padrão: `input`.
        relogio (Relogio, optional): Função que devolve o instante atual.
            Padrão: `time.perf_counter`, o relógio de medir intervalos.
    """
    resultado = ""
    try:
        while True:
            limpar_tela()
            exibir_tela(resultado)
            # A escolha é comparada como texto: "1" é a opção 1, e qualquer
            # outra coisa ("", "abc", "1.5") cai na opção inválida, sem `int()`
            # e sem exceção.
            escolha = ler("Escolha uma opção: ").strip()
            if escolha == "1":
                resultado = opcao_nivel_1()
            elif escolha == "2":
                resultado = opcao_nivel_2(relogio)
            elif escolha == "3":
                break
            else:
                resultado = f"❌ Opção inválida. Digite um número de 1 a {len(OPCOES)}."

        print("Até a próxima! 👋")
    except (KeyboardInterrupt, EOFError):
        # Um só lugar trata a saída, qualquer que seja o ponto interrompido.
        print("\nCofre de senhas encerrado. Até a próxima! 👋")


if __name__ == "__main__":
    main()
