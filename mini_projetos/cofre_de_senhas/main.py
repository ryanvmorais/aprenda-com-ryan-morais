"""Cofre de senhas via terminal — projeto educacional de guardar e de atacar.

Material de estudo para prática de uma ideia em níveis: guardar as senhas de
alguém num arquivo e ver, nível a nível, como quem copiou o arquivo as lê. O
nível 1 grava o texto das contas como está; o nível 2 o disfarça em Base64, que
é codificação e se desfaz sem chave; o nível 3 o cifra com o AES-GCM, com a
chave que o PBKDF2 deriva da senha mestra, e cai num ataque de dicionário
porque a senha é fraca; o nível 4 troca o PBKDF2 pelo Argon2id, que torna cada
palpite caro, e mostra por que a cifra precisa conferir o arquivo: um byte
trocado no AES-CTR muda uma senha sem aviso, e o AES-GCM recusa o arquivo.
Cada nível termina com o defeito que o derrubou e a peça que o nível seguinte
troca no código. As contas e as senhas são inventadas e fixas no código: o
programa não pede senha, não lê nem grava arquivo e não usa rede. Não é um
gerenciador de senhas: mostra como um cofre é construído e por que cada versão
cai.

ESTRUTURA DO CÓDIGO (BASEADA EM FUNÇÕES):
1. TIPOS (Leitor, Relogio, Derivar, Avisar, Conta, Ataque): Os parâmetros
   injetáveis, a conta guardada no cofre e o resultado de um ataque.
2. CONSTANTES (as contas, as senhas mestras, a lista de palpites e os
   parâmetros da criptografia, LARGURA, OPCOES).
3. CONTAS (juntar_contas, separar_contas): As contas viram texto e voltam.
4. COFRES (guardar_texto_puro, ler_texto_puro, guardar_base64,
   desfazer_base64, derivar_pbkdf2, derivar_argon2id, cifrar_gcm,
   decifrar_gcm, trancar, abrir, cifrar_ctr, decifrar_ctr): O arquivo de cada
   nível e o caminho de volta.
5. ATAQUES (montar_palpites, atacar, estimar, medir_palpite,
   posicao_da_troca, adulterar): A lista do atacante, o ataque de dicionário,
   a medida do custo de um palpite e o byte trocado no arquivo.
6. TEXTOS (formatar_tempo, mostrar_bytes, cortar, listar_contas e as
   descrever_*): O resultado de cada opção, devolvido como texto.
7. OPÇÕES (as opcao_*): O cofre de cada nível, montado e atacado.
8. INTERFACE (limpar_tela, mostrar_progresso, exibir_tela): A limpeza, o
   contador do ataque e o desenho do quadro.
9. LOOP PRINCIPAL (main): O menu em laço e a saída com Ctrl+C.
"""

from __future__ import annotations

import base64
import hashlib
import os
import sys
import time
from collections.abc import Callable
from typing import NamedTuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.ciphers.algorithms import AES
from cryptography.hazmat.primitives.ciphers.modes import CTR
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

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


class Ataque(NamedTuple):
    """O resultado de um ataque de dicionário.

    Quando a lista acaba sem abrir o cofre, os três primeiros campos são `None`.

    Attributes:
        senha (str | None): A senha mestra achada.
        posicao (int | None): O número do palpite que abriu o cofre, contado
            de 1.
        contas (list[Conta] | None): As contas abertas.
        segundos (float): O tempo do ataque, do primeiro palpite ao último
            tentado.
    """

    senha: str | None
    posicao: int | None
    contas: list[Conta] | None
    segundos: float


# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------


# As contas da Dora e do Caio, inventadas. O e-mail usa o domínio example.com,
# reservado para exemplos pela RFC 2606: nenhuma caixa de correio real recebe
# nada nele.
CONTAS_DA_DORA = [
    Conta("Banco Girândola", "dora.exemplo", "Lua-cheia-47"),
    Conta("Correio Pombal", "dora@example.com", "cafe.com.bolo"),
    Conta("Loja Tamanduá", "dora.exemplo", "Meia9furada"),
    Conta("Rede Varanda", "doradoexemplo", "rede&sombra22"),
]
CONTAS_DO_CAIO = [
    Conta("Banco Girândola", "caio.exemplo", "Trem&bala-19"),
    Conta("Correio Pombal", "caio@example.com", "pao.na.chapa"),
    Conta("Loja Tamanduá", "caio.exemplo", "Bota7molhada"),
    Conta("Rede Varanda", "caiodoexemplo", "vento#sul31"),
]

# As senhas mestras, também inventadas. A da Dora é uma palavra comum com um
# final numérico, e está na lista do atacante; a do Caio são cinco palavras
# sorteadas, e não está.
SENHA_DA_DORA = "girassol123"
SENHA_DO_CAIO = "varanda-tijolo-neblina-garfo-apito"

# A lista do atacante: 100 palavras comuns, sem acento e em minúscula, e os
# finais que ele junta a cada uma. A ordem importa: com ela, a senha da Dora é
# o palpite 237 (ADR-5). O `split()` quebra o texto nos espaços e nas quebras
# de linha, para a lista caber em dez linhas.
PALAVRAS = """
senha amor brasil familia futebol cachorro gatinho princesa estrela felicidade
saudade liberdade sucesso vitoria campeao dragao tigre leao aguia borboleta
chocolate brigadeiro pipoca banana morango abacaxi laranja melancia cafezinho
feijoada praia verao inverno primavera domingo janeiro girassol margarida
violeta orquidea jardim floresta montanha cachoeira oceano planeta universo
galaxia cometa foguete musica guitarra violao sanfona samba carnaval fantasia
alegria esperanca coragem amizade namorado casamento menina menino mamae papai
vovo filhinha irmao escola caderno professor estudante trabalho escritorio
dinheiro tesouro segredo cofre mestre guerreiro soldado capitao pirata castelo
rainha principe gigante fantasma computador internet teclado sistema usuario
mudar entrar acesso bemvindo teste
""".split()
FINAIS = ["", "1", "123", "12", "1234"]

# O que separa nome, usuário e senha numa linha do texto das contas. Nenhum
# campo das contas tem `;`, e um teste confere isso (ADR-2).
SEPARADOR = ";"

# Os parâmetros da criptografia, à vista (RNF-08). O PBKDF2 do nível 3 repete
# o SHA-256 1.000 vezes por palpite, pouco para os computadores de hoje: é o
# defeito daquele nível. O Argon2id do nível 4 ocupa 19 MiB de memória por
# palpite (19.456 KiB), em 2 passadas e 1 via, os valores mínimos que a OWASP
# recomenda para ele. Toda chave tem 32 bytes, o tamanho da chave do AES-256.
ITERACOES = 1_000
MEMORIA_KIB = 19_456
PASSADAS = 2
VIAS = 1
TAMANHO_CHAVE = 32

# Os bytes sorteados de cada cofre, em bytes. O sal faz a mesma senha mestra
# dar outra chave em outro cofre; o IV do AES-GCM e o nonce do AES-CTR fazem o
# mesmo texto dar outro cifrado a cada cifragem. Nenhum deles é segredo:
# viajam no começo do arquivo.
TAMANHO_SAL = 16
TAMANHO_IV = 12
TAMANHO_NONCE = 16

# Quantos palpites a estimativa mede, contra o cofre do Caio (ADR-6).
PALPITES_MEDIDOS = 10

# O caractere da senha do banco da Dora que a adulteração troca e o que ela põe
# no lugar: o 4 de Lua-cheia-47 vira 9. Um caractere fixo dá sempre o mesmo
# resultado, e nunca cai num separador (ADR-8).
TROCA = ("4", "9")

# As colunas de uma linha do programa, para o quadro caber num terminal
# estreito. O Base64 do nível 2 é cortado nela (ADR-11).
LARGURA = 54

# O menu, numerado a partir de 1 na tela.
OPCOES = [
    "Nível 1: texto puro",
    "Nível 2: Base64",
    "Nível 3: senha mestra fraca",
    "Nível 4: Argon2id",
    "Nível 4: adulteração",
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


def derivar_pbkdf2(senha: str, sal: bytes) -> bytes:
    """Nível 3: deriva a chave da senha mestra pelo PBKDF2-SHA-256.

    Args:
        senha (str): A senha mestra.
        sal (bytes): O sal do cofre.

    Returns:
        bytes: A chave, com `TAMANHO_CHAVE` bytes.
    """
    # A chave do AES não pode ser a senha: ela precisa ter 32 bytes que pareçam
    # sorteados. O PBKDF2 mistura a senha com o sal e repete o SHA-256
    # `ITERACOES` vezes, e cada repetição é trabalho a mais para quem tenta
    # adivinhar a senha.
    return hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), sal, ITERACOES, TAMANHO_CHAVE
    )


def derivar_argon2id(senha: str, sal: bytes) -> bytes:
    """Nível 4: deriva a chave da senha mestra pelo Argon2id.

    Args:
        senha (str): A senha mestra.
        sal (bytes): O sal do cofre.

    Returns:
        bytes: A chave, com `TAMANHO_CHAVE` bytes.
    """
    # A única peça que muda do nível 3 para o 4 é esta. O Argon2id, além de
    # repetir o trabalho, ocupa `MEMORIA_KIB` de memória a cada palpite, o que
    # tira a vantagem de quem ataca com milhares de núcleos de placa de vídeo.
    # Um objeto `Argon2id` deriva uma chave só, por isso a função cria um novo a
    # cada chamada.
    derivador = Argon2id(
        salt=sal,
        length=TAMANHO_CHAVE,
        iterations=PASSADAS,
        lanes=VIAS,
        memory_cost=MEMORIA_KIB,
    )
    return derivador.derive(senha.encode("utf-8"))


def cifrar_gcm(texto: bytes, chave: bytes) -> bytes:
    """Cifra os bytes com o AES-GCM, com um IV sorteado.

    Args:
        texto (bytes): Os bytes a cifrar.
        chave (bytes): A chave, com `TAMANHO_CHAVE` bytes.

    Returns:
        bytes: O IV seguido do cifrado, que traz no fim a etiqueta de
            autenticação de 16 bytes.
    """
    # O IV ("vetor de inicialização") nunca se repete com a mesma chave: o
    # `os.urandom` o sorteia na fonte de bytes aleatórios do sistema.
    iv = os.urandom(TAMANHO_IV)
    return iv + AESGCM(chave).encrypt(iv, texto, None)


def decifrar_gcm(arquivo: bytes, chave: bytes) -> bytes | None:
    """Decifra o arquivo de `cifrar_gcm`, conferindo a etiqueta de autenticação.

    Args:
        arquivo (bytes): O IV seguido do cifrado.
        chave (bytes): A chave, com `TAMANHO_CHAVE` bytes.

    Returns:
        bytes | None: Os bytes decifrados, ou `None` quando a etiqueta não
            bate: chave errada ou arquivo adulterado.
    """
    iv, cifrado = arquivo[:TAMANHO_IV], arquivo[TAMANHO_IV:]
    try:
        return AESGCM(chave).decrypt(iv, cifrado, None)
    except InvalidTag:
        # O AES-GCM não diz se errou a chave ou se o arquivo mudou: nos dois
        # casos, a etiqueta calculada não bate com a guardada, e ele recusa.
        return None


def trancar(contas: list[Conta], senha: str, derivar: Derivar) -> bytes:
    """Níveis 3 e 4: cifra as contas com a chave derivada da senha mestra.

    Args:
        contas (list[Conta]): As contas a guardar.
        senha (str): A senha mestra.
        derivar (Derivar): A derivação de chave do nível, como
            `derivar_pbkdf2` ou `derivar_argon2id`.

    Returns:
        bytes: O arquivo: o sal, o IV e o cifrado, nessa ordem.
    """
    sal = os.urandom(TAMANHO_SAL)
    chave = derivar(senha, sal)
    # O sal vai no começo do arquivo, à vista: sem ele, nem a dona do cofre
    # chegaria à mesma chave.
    return sal + cifrar_gcm(guardar_texto_puro(contas), chave)


def abrir(arquivo: bytes, senha: str, derivar: Derivar) -> list[Conta] | None:
    """Níveis 3 e 4: tenta abrir o cofre com uma senha mestra.

    Args:
        arquivo (bytes): O arquivo de `trancar`.
        senha (str): A senha mestra a tentar.
        derivar (Derivar): A mesma derivação de chave que trancou o cofre.

    Returns:
        list[Conta] | None: As contas, ou `None` se a senha não abriu.
    """
    sal, resto = arquivo[:TAMANHO_SAL], arquivo[TAMANHO_SAL:]
    texto = decifrar_gcm(resto, derivar(senha, sal))
    if texto is None:
        return None
    return ler_texto_puro(texto)


def cifrar_ctr(texto: bytes, chave: bytes) -> bytes:
    """Adulteração: cifra os bytes com o AES-CTR, com um nonce sorteado.

    Args:
        texto (bytes): Os bytes a cifrar.
        chave (bytes): A chave, com `TAMANHO_CHAVE` bytes.

    Returns:
        bytes: O nonce seguido do cifrado, do mesmo tamanho do texto e sem
            etiqueta de autenticação.
    """
    nonce = os.urandom(TAMANHO_NONCE)
    cifrador = Cipher(AES(chave), CTR(nonce)).encryptor()
    return nonce + cifrador.update(texto) + cifrador.finalize()


def decifrar_ctr(arquivo: bytes, chave: bytes) -> bytes:
    """Adulteração: decifra o arquivo de `cifrar_ctr`, sem conferir nada.

    Args:
        arquivo (bytes): O nonce seguido do cifrado.
        chave (bytes): A chave, com `TAMANHO_CHAVE` bytes.

    Returns:
        bytes: Os bytes decifrados. Com a chave certa, um arquivo adulterado
            também abre: o AES-CTR não tem como saber que ele mudou.
    """
    nonce, cifrado = arquivo[:TAMANHO_NONCE], arquivo[TAMANHO_NONCE:]
    decifrador = Cipher(AES(chave), CTR(nonce)).decryptor()
    return decifrador.update(cifrado) + decifrador.finalize()


# ---------------------------------------------------------------------------
# Ataques
# ---------------------------------------------------------------------------


def montar_palpites() -> list[str]:
    """Monta a lista do atacante, na ordem em que ele tenta cada palpite.

    Returns:
        list[str]: As 100 palavras sozinhas, depois as 100 com "1", com "123",
            com "12" e com "1234": 500 palpites.
    """
    # Os finais por fora e as palavras por dentro: primeiro as senhas mais
    # prováveis de todas, a palavra sozinha, e depois o final mais comum
    # (ADR-5).
    return [palavra + final for final in FINAIS for palavra in PALAVRAS]


def atacar(
    arquivo: bytes,
    derivar: Derivar,
    palpites: list[str],
    relogio: Relogio,
    avisar: Avisar,
) -> Ataque:
    """Tenta cada palpite como senha mestra, na ordem, até abrir o cofre.

    Args:
        arquivo (bytes): O arquivo de `trancar`.
        derivar (Derivar): A derivação de chave do cofre atacado.
        palpites (list[str]): Os palpites, na ordem em que são tentados.
        relogio (Relogio): Função que devolve o instante atual.
        avisar (Avisar): Função chamada antes de cada palpite, com o número
            dele e o total.

    Returns:
        Ataque: A senha achada, o número do palpite, as contas e o tempo; os
            três primeiros são `None` se nenhum palpite abriu.
    """
    # O ataque é o mesmo nos níveis 3 e 4: só a derivação recebida muda, e com
    # ela o custo de cada palpite (ADR-4).
    total = len(palpites)
    inicio = relogio()
    for posicao, palpite in enumerate(palpites, start=1):
        avisar(posicao, total)
        contas = abrir(arquivo, palpite, derivar)
        if contas is not None:
            return Ataque(palpite, posicao, contas, relogio() - inicio)
    return Ataque(None, None, None, relogio() - inicio)


def estimar(
    arquivo: bytes, derivar: Derivar, palpites: list[str], relogio: Relogio
) -> float:
    """Mede o tempo médio de um palpite contra o cofre, sem rodar a lista toda.

    Args:
        arquivo (bytes): O arquivo de `trancar`.
        derivar (Derivar): A derivação de chave do cofre.
        palpites (list[str]): A lista do atacante; só os `PALPITES_MEDIDOS`
            primeiros são tentados.
        relogio (Relogio): Função que devolve o instante atual.

    Returns:
        float: O tempo médio de um palpite, em segundos.
    """
    medidos = palpites[:PALPITES_MEDIDOS]
    inicio = relogio()
    for palpite in medidos:
        abrir(arquivo, palpite, derivar)
    return (relogio() - inicio) / len(medidos)


def medir_palpite(derivar: Derivar, relogio: Relogio) -> float:
    """Mede o tempo médio de uma derivação de chave.

    Args:
        derivar (Derivar): A derivação a medir.
        relogio (Relogio): Função que devolve o instante atual.

    Returns:
        float: O tempo médio de uma chave derivada, em segundos.
    """
    # Quase todo o custo de um palpite é derivar a chave: decifrar 213 bytes
    # com o AES leva milésimos de milissegundo.
    sal = os.urandom(TAMANHO_SAL)
    inicio = relogio()
    for _ in range(PALPITES_MEDIDOS):
        derivar("um palpite qualquer", sal)
    return (relogio() - inicio) / PALPITES_MEDIDOS


def posicao_da_troca(cabecalho: int) -> int:
    """Acha, no arquivo cifrado, o byte do caractere que a adulteração troca.

    Args:
        cabecalho (int): Os bytes antes do cifrado: `TAMANHO_IV` no AES-GCM ou
            `TAMANHO_NONCE` no AES-CTR.

    Returns:
        int: A posição, no arquivo, do byte de `TROCA[0]` dentro da senha do
            banco da Dora.
    """
    # A conta é feita em bytes, não em caracteres: o "â" de Girândola ocupa
    # dois bytes no UTF-8. As duas cifras cifram byte a byte, sem mudar o
    # tamanho, então o byte 40 do texto é o byte 40 do cifrado.
    texto = guardar_texto_puro(CONTAS_DA_DORA)
    senha = CONTAS_DA_DORA[0].senha.encode("utf-8")
    return cabecalho + texto.index(senha) + senha.index(TROCA[0].encode("utf-8"))


def adulterar(arquivo: bytes, posicao: int) -> bytes:
    """Troca um byte do arquivo cifrado, sem conhecer a chave.

    Args:
        arquivo (bytes): O arquivo cifrado.
        posicao (int): A posição do byte a trocar, de `posicao_da_troca`.

    Returns:
        bytes: Uma cópia do arquivo com aquele byte combinado por XOR com
            `TROCA[0]` e `TROCA[1]`.
    """
    # O AES-CTR decifra cada byte com um XOR: cifrado ^ máscara = texto. Quem
    # combina o cifrado com "4" ^ "9" faz o texto sair com "4" ^ "4" ^ "9", que
    # é "9", sem saber a máscara nem a chave.
    copia = bytearray(arquivo)
    copia[posicao] ^= ord(TROCA[0]) ^ ord(TROCA[1])
    return bytes(copia)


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


def mostrar_bytes(arquivo: bytes) -> str:
    """Mostra o começo do arquivo em hexadecimal.

    Args:
        arquivo (bytes): Um arquivo cifrado.

    Returns:
        str: Os primeiros 16 bytes, com dois algarismos hexadecimais cada,
            separados por espaço e seguidos de reticências, como
            "3f a1 9c 04 7e 55 d2 18 b0 6a e3 41 0c 97 5b 2d …".
    """
    # Um byte vai de 0 a 255, e em hexadecimal (base 16) cabe sempre em dois
    # algarismos, de 00 a ff: o jeito comum de mostrar bytes que não são texto.
    return arquivo[:16].hex(" ") + " …"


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


def descrever_nivel_3(arquivo: bytes, ataque: Ataque) -> str:
    """Monta o resultado do nível 3: o arquivo cifrado e o ataque de dicionário.

    Args:
        arquivo (bytes): O arquivo de `trancar`.
        ataque (Ataque): O resultado de `atacar` contra esse arquivo.

    Returns:
        str: O tamanho e o começo do arquivo, a conta da lista, o palpite que
            abriu, o tempo, as contas, o defeito e a correção.
    """
    linhas = [
        f"🔒 O arquivo cifrado ({len(arquivo)} bytes):",
        f"   {mostrar_bytes(arquivo)}",
        "   A senha mestra não está nele.",
        f"🔎 {len(PALAVRAS)} palavras × {len(FINAIS)} finais = "
        f"{len(PALAVRAS) * len(FINAIS)} palpites",
    ]
    tempo = formatar_tempo(ataque.segundos)
    if ataque.contas is None:
        linhas.append(f"🔒 Nenhum palpite abriu o cofre, em {tempo}.")
    else:
        linhas += [
            f"🔓 Aberto no palpite {ataque.posicao}, em {tempo}.",
            f"   Senha mestra: {ataque.senha}",
            *listar_contas(ataque.contas),
        ]
    linhas += [
        "❌ Com 1.000 iterações, cada palpite sai quase",
        "   de graça, e a senha fraca cai na lista.",
        "💡 O nível 4 troca o PBKDF2 pelo Argon2id.",
    ]
    return "\n".join(linhas)


def descrever_nivel_4(
    ataque: Ataque,
    pbkdf2: float,
    argon2id: float,
    caio: float,
    palpites: list[str],
) -> str:
    """Monta o resultado do nível 4: o ataque ao Argon2id e a estimativa.

    Args:
        ataque (Ataque): O resultado de `atacar` contra o cofre da Dora.
        pbkdf2 (float): O tempo de um palpite com o PBKDF2, em segundos.
        argon2id (float): O tempo de um palpite com o Argon2id, em segundos.
        caio (float): O tempo de um palpite contra o cofre do Caio, em
            segundos, medido por `estimar`.
        palpites (list[str]): A lista do atacante.

    Returns:
        str: O palpite que abriu o cofre da Dora e o tempo, a comparação dos
            dois palpites, a estimativa do cofre do Caio com a conta, o defeito
            e a correção.
    """
    tempo = formatar_tempo(ataque.segundos)
    if ataque.contas is None:
        linhas = [f"🔒 Cofre da Dora: nenhum palpite abriu, em {tempo}."]
    else:
        linhas = [f"🔓 Cofre da Dora aberto no palpite {ataque.posicao}, em {tempo}."]
    # O `:,` separa os milhares com vírgula, e o `replace` a troca pelo ponto.
    vezes = f"{round(argon2id / pbkdf2):,}".replace(",", ".")
    por_palpite = formatar_tempo(caio)
    lista_inteira = formatar_tempo(len(palpites) * caio)
    linhas += [
        f"⌛ Um palpite com o PBKDF2: {formatar_tempo(pbkdf2)}.",
        f"   Um palpite com o Argon2id: {formatar_tempo(argon2id)} e "
        f"{MEMORIA_KIB // 1024} MiB,",
        f"   {vezes} vezes mais lento.",
        f"🔒 Cofre do Caio: {PALPITES_MEDIDOS} palpites medidos, {por_palpite}",
        f"   cada. A lista inteira: {len(palpites)} × {por_palpite} = {lista_inteira},",
    ]
    # O "nenhum palpite abre" vem de conferir a senha do Caio na lista, não de
    # tentar os 500 palpites contra o cofre dele (ADR-6).
    if SENHA_DO_CAIO in palpites:
        linhas.append("   e um palpite da lista abre o cofre dele.")
    else:
        linhas += [
            "   e nenhum palpite abre: a senha dele, de cinco",
            "   palavras sorteadas, não está na lista.",
        ]
    linhas += [
        "❌ O Argon2id atrasa o ataque, mas a senha fraca",
        "   ainda cai. Só a senha forte resiste.",
        "💡 Outro defeito: trocar um byte do arquivo.",
        "   Veja a opção 5.",
    ]
    return "\n".join(linhas)


def descrever_adulteracao(
    intacto: bool,
    ctr: list[Conta],
    gcm: list[Conta] | None,
    mudados: int,
) -> str:
    """Monta o resultado da adulteração: o AES-CTR engana, o AES-GCM recusa.

    Args:
        intacto (bool): Se as duas cifras abriram o arquivo antes da troca e
            devolveram as contas guardadas.
        ctr (list[Conta]): As contas que o AES-CTR abriu do arquivo trocado.
        gcm (list[Conta] | None): As contas que o AES-GCM abriu do arquivo
            trocado, ou `None` se ele o recusou.
        mudados (int): Quantos bytes do arquivo do AES-GCM a troca mudou.

    Returns:
        str: A chave, o arquivo intacto, o byte trocado, o que cada cifra fez
            com ele e a correção.
    """
    guardada = CONTAS_DA_DORA[0]
    banco = ctr[0]
    if intacto:
        aberto = "✅ Arquivo intacto: o AES-CTR e o AES-GCM abrem."
    else:
        aberto = "❌ Arquivo intacto: as cifras não o abriram."
    linhas = [
        "🔑 Chave da senha da Dora, pelo Argon2id.",
        aberto,
        f"🔧 Um byte trocado: o {TROCA[0]} de {guardada.senha} vira {TROCA[1]}.",
        "🚨 O AES-CTR abriu sem aviso:",
        f"   {banco.nome}: {banco.senha} (era {guardada.senha})",
    ]
    if gcm is None:
        quantos = "1 byte mudou" if mudados == 1 else f"{mudados} bytes mudaram"
        linhas += [
            f"🔒 O AES-GCM recusou: {quantos}, e a etiqueta",
            "   de autenticação não bateu.",
        ]
    else:
        linhas.append("🚨 O AES-GCM também abriu o arquivo trocado.")
    linhas += [
        "💡 O AES-GCM é a cifra dos níveis 3 e 4. O que a",
        "   criptografia não resolve está no README.",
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


def opcao_nivel_3(relogio: Relogio) -> str:
    """Tranca as contas da Dora com o PBKDF2, ataca o cofre e devolve o resultado.

    Args:
        relogio (Relogio): Função que devolve o instante atual.

    Returns:
        str: O resultado de `descrever_nivel_3`, com o tempo medido.
    """
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    ataque = atacar(
        arquivo, derivar_pbkdf2, montar_palpites(), relogio, mostrar_progresso
    )
    return descrever_nivel_3(arquivo, ataque)


def opcao_nivel_4(relogio: Relogio, avisar: Avisar, derivar: Derivar) -> str:
    """Ataca o cofre da Dora com o Argon2id e estima o do Caio.

    Args:
        relogio (Relogio): Função que devolve o instante atual.
        avisar (Avisar): Função chamada antes de cada palpite do ataque, como
            `mostrar_progresso`.
        derivar (Derivar): A derivação de chave dos dois cofres:
            `derivar_argon2id` no programa.

    Returns:
        str: O resultado de `descrever_nivel_4`, com os tempos medidos.
    """
    palpites = montar_palpites()
    # 1. O cofre da Dora, com a mesma senha fraca do nível 3, atacado de
    #    verdade com a mesma lista.
    arquivo_da_dora = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar)
    ataque = atacar(arquivo_da_dora, derivar, palpites, relogio, avisar)
    # 2. O custo de um palpite em cada derivação, medido agora, neste
    #    computador.
    pbkdf2 = medir_palpite(derivar_pbkdf2, relogio)
    argon2id = medir_palpite(derivar, relogio)
    # 3. O cofre do Caio: a lista inteira levaria segundos para não abrir nada,
    #    então só alguns palpites são medidos, e o resto é a conta (ADR-6).
    arquivo_do_caio = trancar(CONTAS_DO_CAIO, SENHA_DO_CAIO, derivar)
    caio = estimar(arquivo_do_caio, derivar, palpites, relogio)
    return descrever_nivel_4(ataque, pbkdf2, argon2id, caio, palpites)


def opcao_adulteracao(derivar: Derivar) -> str:
    """Cifra as contas da Dora com o AES-CTR e o AES-GCM e troca um byte de cada.

    Args:
        derivar (Derivar): A derivação da chave: `derivar_argon2id` no
            programa.

    Returns:
        str: O resultado de `descrever_adulteracao`.
    """
    # 1. Uma chave só, da senha da Dora, para as duas cifras: ela abre o
    #    próprio arquivo com a senha certa (ADR-8).
    chave = derivar(SENHA_DA_DORA, os.urandom(TAMANHO_SAL))
    texto = guardar_texto_puro(CONTAS_DA_DORA)
    arquivo_ctr = cifrar_ctr(texto, chave)
    arquivo_gcm = cifrar_gcm(texto, chave)
    intacto = (
        decifrar_ctr(arquivo_ctr, chave) == texto
        and decifrar_gcm(arquivo_gcm, chave) == texto
    )
    # 2. O mesmo caractere trocado nos dois arquivos, sem usar a chave.
    trocado_ctr = adulterar(arquivo_ctr, posicao_da_troca(TAMANHO_NONCE))
    trocado_gcm = adulterar(arquivo_gcm, posicao_da_troca(TAMANHO_IV))
    mudados = sum(
        antes != depois for antes, depois in zip(arquivo_gcm, trocado_gcm, strict=True)
    )
    # 3. Cada cifra abre o arquivo trocado com a chave certa.
    ctr = ler_texto_puro(decifrar_ctr(trocado_ctr, chave))
    aberto_gcm = decifrar_gcm(trocado_gcm, chave)
    gcm = None if aberto_gcm is None else ler_texto_puro(aberto_gcm)
    return descrever_adulteracao(intacto, ctr, gcm, mudados)


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------


def limpar_tela() -> None:
    """Limpa o terminal, detectando o sistema operacional automaticamente."""
    # 'nt' é o identificador interno para Windows. O comando é sempre um destes
    # dois textos fixos, nunca algo digitado pelo usuário.
    comando = "cls" if os.name == "nt" else "clear"
    os.system(comando)


def mostrar_progresso(atual: int, total: int) -> None:
    """Mostra o palpite atual do ataque, sempre na mesma linha.

    Args:
        atual (int): O número do palpite que vai ser tentado.
        total (int): O número de palpites da lista.
    """
    # O "\r" volta o cursor ao começo da linha, e o número novo escreve por
    # cima do anterior. O `flush=True` mostra a linha na hora, sem esperar a
    # quebra de linha que nunca vem.
    print(f"\r🔎 Palpite {atual} de {total}", end="", flush=True)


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


def main(
    ler: Leitor = input,
    relogio: Relogio = time.perf_counter,
    derivar: Derivar = derivar_argon2id,
) -> None:
    """Roda o programa: repete o menu até o usuário sair.

    O resultado de cada opção aparece acima do menu na volta seguinte e só vive
    na variável `resultado`. Ctrl+C e o fim da entrada (Ctrl+D no Linux)
    encerram o programa em qualquer ponto com uma despedida, sem stack trace,
    inclusive no meio de um ataque.

    Args:
        ler (Leitor, optional): Função que lê o teclado. Padrão: `input`.
        relogio (Relogio, optional): Função que devolve o instante atual.
            Padrão: `time.perf_counter`, o relógio de medir intervalos.
        derivar (Derivar, optional): A derivação de chave do nível 4 e da
            adulteração. Padrão: `derivar_argon2id`; os testes passam um
            Argon2id mais barato.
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
                resultado = opcao_nivel_3(relogio)
            elif escolha == "4":
                resultado = opcao_nivel_4(relogio, mostrar_progresso, derivar)
            elif escolha == "5":
                resultado = opcao_adulteracao(derivar)
            elif escolha == "6":
                break
            else:
                resultado = f"❌ Opção inválida. Digite um número de 1 a {len(OPCOES)}."

        print("Até a próxima! 👋")
    except (KeyboardInterrupt, EOFError):
        # Um só lugar trata a saída, qualquer que seja o ponto interrompido.
        print("\nCofre de senhas encerrado. Até a próxima! 👋")


if __name__ == "__main__":
    main()
