"""Testes para main.py.

Estratégia de isolamento: quase todas as funções do programa são puras, e os
testes as chamam com um valor e conferem o que elas devolvem, inclusive os
textos do resultado, que são devolvidos e não impressos. O que vem de fora entra
por parâmetro: o `LeitorFalso` devolve as respostas na ordem e guarda cada
pedido, sem `monkeypatch` em `input`, e o relógio falso devolve instantes de uma
lista, para o tempo mostrado ser sempre o mesmo. O ataque ao nível 4 recebe um
Argon2id de custo mínimo (8 KiB, 1 passada), que passa pelo mesmo código do
`cryptography` em milésimos de milissegundo; os parâmetros reais têm um teste
só. O aviso de progresso falso guarda cada chamada numa lista. A saída de
`main()` se confere com o `capsys`. O único `monkeypatch` da suíte troca
`limpar_tela` por uma função que só conta as chamadas, porque ela chama
`os.system`, um efeito de terminal.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import time
import unicodedata
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

import main as modulo_main
from main import (
    CONTAS_DA_DORA,
    CONTAS_DO_CAIO,
    FINAIS,
    ITERACOES,
    LARGURA,
    MEMORIA_KIB,
    OPCOES,
    PALAVRAS,
    PALPITES_MEDIDOS,
    PASSADAS,
    SENHA_DA_DORA,
    SENHA_DO_CAIO,
    SEPARADOR,
    TAMANHO_CHAVE,
    TAMANHO_IV,
    TAMANHO_NONCE,
    TAMANHO_SAL,
    TROCA,
    VIAS,
    Ataque,
    Conta,
    Derivar,
    Relogio,
    abrir,
    adulterar,
    atacar,
    cifrar_ctr,
    cifrar_gcm,
    cortar,
    decifrar_ctr,
    decifrar_gcm,
    derivar_argon2id,
    derivar_pbkdf2,
    descrever_adulteracao,
    descrever_nivel_1,
    descrever_nivel_2,
    descrever_nivel_3,
    descrever_nivel_4,
    desfazer_base64,
    estimar,
    exibir_tela,
    formatar_tempo,
    guardar_base64,
    guardar_texto_puro,
    juntar_contas,
    ler_texto_puro,
    listar_contas,
    main,
    medir_palpite,
    montar_palpites,
    mostrar_bytes,
    mostrar_progresso,
    opcao_adulteracao,
    opcao_nivel_1,
    opcao_nivel_2,
    opcao_nivel_3,
    opcao_nivel_4,
    posicao_da_troca,
    separar_contas,
    trancar,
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

# Os instantes do relógio falso no nível 3: 81,4 ms de ataque.
INSTANTES_DO_NIVEL_3 = (10.0, 10.0814)

# Os instantes do relógio falso no nível 4, aos pares: 7,6 s de ataque; 10
# palpites do PBKDF2 em 3 ms; 10 do Argon2id em 320 ms; 10 contra o cofre do
# Caio em 322 ms.
INSTANTES_DO_NIVEL_4 = (0.0, 7.6, 10.0, 10.003, 20.0, 20.32, 30.0, 30.322)

# O custo mínimo que o Argon2id aceita: 8 KiB de memória por via, 1 passada.
MEMORIA_MINIMA_KIB = 8


def argon2id_com(memoria_kib: int, passadas: int) -> Derivar:
    """Monta uma derivação Argon2id com o custo dado, escrito no teste.

    Args:
        memoria_kib (int): A memória de cada palpite, em KiB.
        passadas (int): As passadas sobre a memória.

    Returns:
        Derivar: Uma função que recebe a senha e o sal e devolve a chave de 32
            bytes, com 1 via.
    """

    def derivar(senha: str, sal: bytes) -> bytes:
        derivador = Argon2id(
            salt=sal, length=32, iterations=passadas, lanes=1, memory_cost=memoria_kib
        )
        return derivador.derive(senha.encode("utf-8"))

    return derivar


def nivel_4_barato() -> str:
    """Monta o resultado do nível 4 com o Argon2id de custo mínimo.

    Returns:
        str: O resultado de `opcao_nivel_4`, com o relógio falso e sem aviso.
    """
    return opcao_nivel_4(
        relogio_falso(*INSTANTES_DO_NIVEL_4),
        lambda atual, total: None,
        argon2id_com(MEMORIA_MINIMA_KIB, 1),
    )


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


@pytest.fixture
def argon2id_minimo() -> Derivar:
    """O Argon2id de custo mínimo, no lugar do real nos ataques do nível 4.

    Returns:
        Derivar: A derivação com 8 KiB e 1 passada.
    """
    return argon2id_com(MEMORIA_MINIMA_KIB, 1)


class AvisoFalso:
    """Simula o contador do ataque: guarda cada chamada, na ordem.

    Attributes:
        chamadas (list[tuple[int, int]]): O palpite e o total de cada aviso.
    """

    def __init__(self) -> None:
        """Começa sem nenhuma chamada."""
        self.chamadas: list[tuple[int, int]] = []

    def __call__(self, atual: int, total: int) -> None:
        """Guarda o aviso recebido.

        Args:
            atual (int): O número do palpite.
            total (int): O número de palpites da lista.
        """
        self.chamadas.append((atual, total))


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
    for conta in CONTAS_DA_DORA + CONTAS_DO_CAIO:
        for campo in conta:
            assert SEPARADOR not in campo, campo
            assert "\n" not in campo, campo


def test_todo_email_das_contas_usa_o_dominio_de_exemplo() -> None:
    contas = CONTAS_DA_DORA + CONTAS_DO_CAIO
    emails = [conta.usuario for conta in contas if "@" in conta.usuario]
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


def test_derivar_pbkdf2_da_a_mesma_chave_so_para_a_mesma_senha_e_o_mesmo_sal() -> None:
    sal = bytes(16)
    chave = derivar_pbkdf2(SENHA_DA_DORA, sal)
    assert len(chave) == 32
    assert derivar_pbkdf2(SENHA_DA_DORA, sal) == chave
    assert derivar_pbkdf2(SENHA_DA_DORA, bytes([1]) * 16) != chave
    assert derivar_pbkdf2("girassol12", sal) != chave


def test_derivar_pbkdf2_usa_os_parametros_do_rnf_08() -> None:
    # A referência é o `hashlib` chamado com os valores escritos aqui, não com
    # as constantes do programa: um parâmetro trocado no `main.py` aparece.
    sal = bytes(range(16))
    esperada = hashlib.pbkdf2_hmac("sha256", b"girassol123", sal, 1_000, 32)
    assert derivar_pbkdf2(SENHA_DA_DORA, sal) == esperada


def test_os_parametros_do_pbkdf2_e_do_aes_gcm_sao_os_do_rnf_08() -> None:
    assert ITERACOES == 1_000
    assert TAMANHO_CHAVE == 32
    assert TAMANHO_SAL == 16
    assert TAMANHO_IV == 12


def test_arquivo_cifrado_nao_contem_a_senha_mestra_nem_as_senhas() -> None:
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    segredos = [SENHA_DA_DORA, *(conta.senha for conta in CONTAS_DA_DORA)]
    for segredo in segredos:
        assert segredo.encode("utf-8") not in arquivo, segredo
    # O controle: o mesmo arquivo abre com a senha certa e traz as quatro.
    assert abrir(arquivo, SENHA_DA_DORA, derivar_pbkdf2) == CONTAS_DA_DORA


def test_arquivo_cifrado_e_o_sal_o_iv_e_o_cifrado_com_a_etiqueta() -> None:
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    # 16 de sal, 12 de IV, os 169 bytes do texto cifrados e 16 de etiqueta.
    assert len(arquivo) == 213
    chave = derivar_pbkdf2(SENHA_DA_DORA, arquivo[:16])
    assert decifrar_gcm(arquivo[16:], chave) == guardar_texto_puro(CONTAS_DA_DORA)


def test_cada_cofre_sorteia_outro_sal_e_outro_iv() -> None:
    primeiro = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    segundo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    assert primeiro[:16] != segundo[:16]
    assert primeiro[16:28] != segundo[16:28]


def test_abrir_recusa_a_senha_errada() -> None:
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    assert abrir(arquivo, "girassol12", derivar_pbkdf2) is None
    # O controle: a senha certa abre o mesmo arquivo.
    assert abrir(arquivo, SENHA_DA_DORA, derivar_pbkdf2) == CONTAS_DA_DORA


def test_derivar_argon2id_usa_os_parametros_do_rnf_08() -> None:
    # A única derivação da suíte com o custo real: o cofre trancado pelo
    # programa abre com um Argon2id montado com os valores escritos aqui.
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_argon2id)
    assert abrir(arquivo, SENHA_DA_DORA, argon2id_com(19_456, 2)) == CONTAS_DA_DORA


def test_os_parametros_do_argon2id_sao_os_do_rnf_08() -> None:
    assert MEMORIA_KIB == 19_456
    assert PASSADAS == 2
    assert VIAS == 1


# ---------------------------------------------------------------------------
# Ataques
# ---------------------------------------------------------------------------


def test_a_lista_tem_100_palavras_distintas_sem_acento_e_os_cinco_finais() -> None:
    assert len(PALAVRAS) == 100
    assert len(set(PALAVRAS)) == 100
    assert all(palavra.isascii() and palavra.islower() for palavra in PALAVRAS)
    assert PALAVRAS[36] == "girassol"
    assert FINAIS == ["", "1", "123", "12", "1234"]


def test_montar_palpites_da_500_com_os_finais_por_fora() -> None:
    palpites = montar_palpites()
    assert len(palpites) == 500
    assert palpites[:100] == PALAVRAS
    assert palpites[100:102] == ["senha1", "amor1"]
    assert palpites[200] == "senha123"
    assert palpites[-1] == "teste1234"


def test_a_senha_da_dora_e_o_palpite_237_e_a_do_caio_nao_esta_na_lista() -> None:
    palpites = montar_palpites()
    assert palpites.index(SENHA_DA_DORA) + 1 == 237
    assert SENHA_DO_CAIO not in palpites


def test_atacar_abre_o_cofre_do_pbkdf2_no_palpite_237() -> None:
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, derivar_pbkdf2)
    avisar = AvisoFalso()
    ataque = atacar(
        arquivo,
        derivar_pbkdf2,
        montar_palpites(),
        relogio_falso(*INSTANTES_DO_NIVEL_3),
        avisar,
    )
    assert ataque.senha == SENHA_DA_DORA
    assert ataque.posicao == 237
    assert ataque.contas == CONTAS_DA_DORA
    assert ataque.segundos == pytest.approx(0.0814)
    assert avisar.chamadas == [(posicao, 500) for posicao in range(1, 238)]


def test_atacar_nao_abre_o_cofre_de_senha_fora_da_lista() -> None:
    # O controle é o teste acima: o mesmo ataque, com a mesma derivação, abre o
    # cofre da Dora.
    arquivo = trancar(CONTAS_DA_DORA, "senha-fora-da-lista", derivar_pbkdf2)
    avisar = AvisoFalso()
    ataque = atacar(
        arquivo, derivar_pbkdf2, montar_palpites(), relogio_falso(0.0, 0.15), avisar
    )
    assert ataque == Ataque(None, None, None, 0.15)
    # A pré-condição: os 500 palpites foram tentados.
    assert len(avisar.chamadas) == 500


def test_atacar_abre_o_cofre_do_argon2id_no_palpite_237(
    argon2id_minimo: Derivar,
) -> None:
    arquivo = trancar(CONTAS_DA_DORA, SENHA_DA_DORA, argon2id_minimo)
    avisar = AvisoFalso()
    ataque = atacar(
        arquivo, argon2id_minimo, montar_palpites(), relogio_falso(0.0, 7.6), avisar
    )
    assert ataque == Ataque(SENHA_DA_DORA, 237, CONTAS_DA_DORA, 7.6)
    assert len(avisar.chamadas) == 237


def test_nenhum_palpite_abre_o_cofre_do_caio(argon2id_minimo: Derivar) -> None:
    # O controle é o teste acima: o mesmo ataque, com a mesma derivação, abre o
    # cofre da Dora no palpite 237.
    arquivo = trancar(CONTAS_DO_CAIO, SENHA_DO_CAIO, argon2id_minimo)
    avisar = AvisoFalso()
    ataque = atacar(
        arquivo, argon2id_minimo, montar_palpites(), relogio_falso(0.0, 1.0), avisar
    )
    assert ataque == Ataque(None, None, None, 1.0)
    assert len(avisar.chamadas) == 500
    # O cofre resiste pela senha, não por defeito: com ela, abre.
    assert abrir(arquivo, SENHA_DO_CAIO, argon2id_minimo) == CONTAS_DO_CAIO


class DerivarQueConta:
    """Embrulha uma derivação e conta quantas chaves ela derivou.

    Attributes:
        chamadas (int): O número de chaves derivadas.
    """

    def __init__(self, derivar: Derivar) -> None:
        """Guarda a derivação embrulhada.

        Args:
            derivar (Derivar): A derivação que faz o trabalho.
        """
        self._derivar = derivar
        self.chamadas = 0

    def __call__(self, senha: str, sal: bytes) -> bytes:
        """Conta a chamada e deriva a chave.

        Args:
            senha (str): A senha.
            sal (bytes): O sal.

        Returns:
            bytes: A chave da derivação embrulhada.
        """
        self.chamadas += 1
        return self._derivar(senha, sal)


def test_estimar_mede_so_os_primeiros_palpites_e_devolve_a_media(
    argon2id_minimo: Derivar,
) -> None:
    arquivo = trancar(CONTAS_DO_CAIO, SENHA_DO_CAIO, argon2id_minimo)
    derivar = DerivarQueConta(argon2id_minimo)
    media = estimar(arquivo, derivar, montar_palpites(), relogio_falso(5.0, 5.322))
    assert media == pytest.approx(0.0322)
    assert derivar.chamadas == PALPITES_MEDIDOS == 10


def test_medir_palpite_deriva_dez_chaves_e_devolve_a_media(
    argon2id_minimo: Derivar,
) -> None:
    derivar = DerivarQueConta(argon2id_minimo)
    assert medir_palpite(derivar, relogio_falso(1.0, 1.003)) == pytest.approx(0.0003)
    assert derivar.chamadas == 10


# ---------------------------------------------------------------------------
# Adulteração
# ---------------------------------------------------------------------------


# Uma chave qualquer de 32 bytes: a troca do byte não depende de qual é.
CHAVE = bytes(range(32))

# As contas da Dora como o AES-CTR as abre do arquivo trocado: só a senha do
# banco muda.
CONTAS_TROCADAS = [
    CONTAS_DA_DORA[0]._replace(senha="Lua-cheia-97"),
    *CONTAS_DA_DORA[1:],
]


def test_o_nonce_do_aes_ctr_e_a_troca_sao_os_do_design() -> None:
    assert TAMANHO_NONCE == 16
    assert TROCA == ("4", "9")


@pytest.mark.parametrize(
    ("cabecalho", "posicao"), [(TAMANHO_IV, 52), (TAMANHO_NONCE, 56)]
)
def test_posicao_da_troca_aponta_o_4_da_senha_do_banco(
    cabecalho: int, posicao: int
) -> None:
    # A conta é em bytes: o "â" de Girândola ocupa dois, e o 4 é o byte 40.
    assert posicao_da_troca(cabecalho) == posicao
    arquivo = bytes(cabecalho) + guardar_texto_puro(CONTAS_DA_DORA)
    assert arquivo[posicao] == ord("4")


def test_adulterar_muda_so_aquele_byte_pelo_xor_do_4_com_o_9() -> None:
    # Bytes todos diferentes de zero, para o XOR não se confundir com um valor
    # fixo posto no lugar.
    arquivo = bytes(range(1, 101))
    trocado = adulterar(arquivo, 52)
    assert len(trocado) == len(arquivo)
    assert trocado[:52] == arquivo[:52]
    assert trocado[53:] == arquivo[53:]
    assert trocado[52] == arquivo[52] ^ ord("4") ^ ord("9")


def test_arquivo_do_aes_ctr_e_o_nonce_e_o_cifrado_sem_etiqueta() -> None:
    texto = guardar_texto_puro(CONTAS_DA_DORA)
    arquivo = cifrar_ctr(texto, CHAVE)
    # 16 de nonce e os 169 bytes do texto cifrados, sem nada no fim.
    assert len(arquivo) == 185
    assert decifrar_ctr(arquivo, CHAVE) == texto


def test_cada_cifragem_do_aes_ctr_sorteia_outro_nonce() -> None:
    texto = guardar_texto_puro(CONTAS_DA_DORA)
    assert cifrar_ctr(texto, CHAVE)[:16] != cifrar_ctr(texto, CHAVE)[:16]


def test_o_aes_ctr_abre_o_arquivo_trocado_com_a_senha_do_banco_mudada() -> None:
    arquivo = cifrar_ctr(guardar_texto_puro(CONTAS_DA_DORA), CHAVE)
    # O controle: o arquivo intacto abre com as contas guardadas.
    assert ler_texto_puro(decifrar_ctr(arquivo, CHAVE)) == CONTAS_DA_DORA
    trocado = adulterar(arquivo, posicao_da_troca(TAMANHO_NONCE))
    assert ler_texto_puro(decifrar_ctr(trocado, CHAVE)) == CONTAS_TROCADAS


def test_o_aes_gcm_recusa_o_arquivo_trocado_com_a_chave_certa() -> None:
    texto = guardar_texto_puro(CONTAS_DA_DORA)
    arquivo = cifrar_gcm(texto, CHAVE)
    # O controle: o mesmo arquivo, antes da troca, abre com a mesma chave.
    assert decifrar_gcm(arquivo, CHAVE) == texto
    trocado = adulterar(arquivo, posicao_da_troca(TAMANHO_IV))
    assert decifrar_gcm(trocado, CHAVE) is None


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


def test_mostrar_bytes_mostra_os_16_primeiros_em_hexadecimal() -> None:
    assert mostrar_bytes(bytes(range(250, 256)) + bytes(range(20))) == (
        "fa fb fc fd fe ff 00 01 02 03 04 05 06 07 08 09 …"
    )


# O fim comum do resultado do nível 3: o defeito e a correção.
FIM_DO_NIVEL_3 = [
    "❌ Com 1.000 iterações, cada palpite sai quase",
    "   de graça, e a senha fraca cai na lista.",
    "💡 O nível 4 troca o PBKDF2 pelo Argon2id.",
]


def test_descrever_nivel_3_mostra_o_arquivo_a_conta_e_o_ataque() -> None:
    ataque = Ataque(SENHA_DA_DORA, 237, CONTAS_DA_DORA, 0.0814)
    assert descrever_nivel_3(bytes(213), ataque).splitlines() == [
        "🔒 O arquivo cifrado (213 bytes):",
        "   00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 …",
        "   A senha mestra não está nele.",
        "🔎 100 palavras × 5 finais = 500 palpites",
        "🔓 Aberto no palpite 237, em 81,4 ms.",
        "   Senha mestra: girassol123",
        *listar_contas(CONTAS_DA_DORA),
        *FIM_DO_NIVEL_3,
    ]


def test_descrever_nivel_3_quando_nenhum_palpite_abre() -> None:
    texto = descrever_nivel_3(bytes(213), Ataque(None, None, None, 0.15))
    assert texto.splitlines()[4:] == [
        "🔒 Nenhum palpite abriu o cofre, em 150,0 ms.",
        *FIM_DO_NIVEL_3,
    ]


# O fim comum do resultado do nível 4: o defeito e a correção.
FIM_DO_NIVEL_4 = [
    "❌ O Argon2id atrasa o ataque, mas a senha fraca",
    "   ainda cai. Só a senha forte resiste.",
    "💡 Outro defeito: trocar um byte do arquivo.",
    "   Veja a opção 5.",
]


def test_descrever_nivel_4_compara_os_palpites_e_estima_o_cofre_do_caio() -> None:
    ataque = Ataque(SENHA_DA_DORA, 237, CONTAS_DA_DORA, 7.6)
    texto = descrever_nivel_4(ataque, 0.0003, 0.0279, 0.0322, montar_palpites())
    assert texto.splitlines() == [
        "🔓 Cofre da Dora aberto no palpite 237, em 7,6 s.",
        "⌛ Um palpite com o PBKDF2: 0,3 ms.",
        "   Um palpite com o Argon2id: 27,9 ms e 19 MiB,",
        "   93 vezes mais lento.",
        "🔒 Cofre do Caio: 10 palpites medidos, 32,2 ms",
        "   cada. A lista inteira: 500 × 32,2 ms = 16,1 s,",
        "   e nenhum palpite abre: a senha dele, de cinco",
        "   palavras sorteadas, não está na lista.",
        *FIM_DO_NIVEL_4,
    ]


def test_descrever_nivel_4_separa_os_milhares_das_vezes_com_ponto() -> None:
    ataque = Ataque(SENHA_DA_DORA, 237, CONTAS_DA_DORA, 7.6)
    texto = descrever_nivel_4(ataque, 0.0001, 0.5, 0.0322, montar_palpites())
    assert "   5.000 vezes mais lento." in texto.splitlines()


def test_descrever_nivel_4_confere_a_senha_do_caio_na_lista() -> None:
    # O "nenhum palpite abre" sai de conferir a lista: com a senha dele dentro,
    # o texto muda.
    ataque = Ataque(SENHA_DA_DORA, 237, CONTAS_DA_DORA, 7.6)
    palpites = [*montar_palpites(), SENHA_DO_CAIO]
    linhas = descrever_nivel_4(ataque, 0.0003, 0.0279, 0.0322, palpites).splitlines()
    assert linhas[5:] == [
        "   cada. A lista inteira: 501 × 32,2 ms = 16,1 s,",
        "   e um palpite da lista abre o cofre dele.",
        *FIM_DO_NIVEL_4,
    ]


def test_descrever_nivel_4_quando_nenhum_palpite_abre_o_cofre_da_dora() -> None:
    ataque = Ataque(None, None, None, 16.0)
    texto = descrever_nivel_4(ataque, 0.0003, 0.0279, 0.0322, montar_palpites())
    assert texto.splitlines()[0] == "🔒 Cofre da Dora: nenhum palpite abriu, em 16,0 s."


# O fim do resultado da adulteração: a cifra dos níveis 3 e 4 e o README.
FIM_DA_ADULTERACAO = [
    "💡 O AES-GCM é a cifra dos níveis 3 e 4. O que a",
    "   criptografia não resolve está no README.",
]


def test_descrever_adulteracao_mostra_o_ctr_enganado_e_o_gcm_recusando() -> None:
    assert descrever_adulteracao(True, CONTAS_TROCADAS, None, 1).splitlines() == [
        "🔑 Chave da senha da Dora, pelo Argon2id.",
        "✅ Arquivo intacto: o AES-CTR e o AES-GCM abrem.",
        "🔧 Um byte trocado: o 4 de Lua-cheia-47 vira 9.",
        "🚨 O AES-CTR abriu sem aviso:",
        "   Banco Girândola: Lua-cheia-97 (era Lua-cheia-47)",
        "🔒 O AES-GCM recusou: 1 byte mudou, e a etiqueta",
        "   de autenticação não bateu.",
        *FIM_DA_ADULTERACAO,
    ]


def test_descrever_adulteracao_diz_o_que_as_cifras_devolveram() -> None:
    # O texto segue o que as cifras fizeram, não o resultado esperado.
    linhas = descrever_adulteracao(
        False, CONTAS_TROCADAS, CONTAS_TROCADAS, 1
    ).splitlines()
    assert linhas[1] == "❌ Arquivo intacto: as cifras não o abriram."
    assert linhas[5:] == [
        "🚨 O AES-GCM também abriu o arquivo trocado.",
        *FIM_DA_ADULTERACAO,
    ]


def test_descrever_adulteracao_conta_os_bytes_mudados_no_plural() -> None:
    linhas = descrever_adulteracao(True, CONTAS_TROCADAS, None, 3).splitlines()
    assert linhas[5] == "🔒 O AES-GCM recusou: 3 bytes mudaram, e a etiqueta"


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
        (
            lambda: opcao_nivel_3(relogio_falso(*INSTANTES_DO_NIVEL_3)),
            FIM_DO_NIVEL_3[0],
            FIM_DO_NIVEL_3[2],
        ),
        (nivel_4_barato, FIM_DO_NIVEL_4[0], FIM_DO_NIVEL_4[2]),
    ],
)
def test_cada_nivel_termina_com_o_defeito_e_a_correcao(
    montar: Callable[[], str], defeito: str, correcao: str
) -> None:
    # O resultado é montado dentro do teste, não na coleta: um defeito no
    # programa falha este teste, em vez de interromper a suíte inteira.
    fim = fim_do_resultado(montar())
    assert fim[0] == defeito
    indice = next(i for i, linha in enumerate(fim) if linha.startswith("💡"))
    assert fim[indice] == correcao
    # Fora as duas, só as continuações delas, recuadas.
    continuacoes = fim[1:indice] + fim[indice + 1 :]
    assert all(linha.startswith("   ") for linha in continuacoes)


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


def test_opcao_nivel_3_abre_o_cofre_da_dora_e_mostra_o_contador(
    capsys: pytest.CaptureFixture[str],
) -> None:
    linhas = opcao_nivel_3(relogio_falso(*INSTANTES_DO_NIVEL_3)).splitlines()
    assert linhas[0] == "🔒 O arquivo cifrado (213 bytes):"
    assert linhas[4:6] == [
        "🔓 Aberto no palpite 237, em 81,4 ms.",
        "   Senha mestra: girassol123",
    ]
    assert linhas[6:10] == listar_contas(CONTAS_DA_DORA)
    # O contador escreve cada palpite por cima do anterior; o último é o 237.
    assert capsys.readouterr().out.split("\r")[-1] == "🔎 Palpite 237 de 500"


def test_opcao_nivel_3_sorteia_outro_arquivo_a_cada_volta() -> None:
    primeiro = opcao_nivel_3(relogio_falso(*INSTANTES_DO_NIVEL_3)).splitlines()
    segundo = opcao_nivel_3(relogio_falso(*INSTANTES_DO_NIVEL_3)).splitlines()
    assert primeiro[1] != segundo[1]
    assert primeiro[2:] == segundo[2:]


def test_opcao_nivel_4_ataca_a_dora_mede_os_palpites_e_estima_o_caio(
    argon2id_minimo: Derivar,
) -> None:
    avisar = AvisoFalso()
    texto = opcao_nivel_4(relogio_falso(*INSTANTES_DO_NIVEL_4), avisar, argon2id_minimo)
    assert texto.splitlines()[:6] == [
        "🔓 Cofre da Dora aberto no palpite 237, em 7,6 s.",
        "⌛ Um palpite com o PBKDF2: 0,3 ms.",
        "   Um palpite com o Argon2id: 32,0 ms e 19 MiB,",
        "   107 vezes mais lento.",
        "🔒 Cofre do Caio: 10 palpites medidos, 32,2 ms",
        "   cada. A lista inteira: 500 × 32,2 ms = 16,1 s,",
    ]
    assert avisar.chamadas == [(posicao, 500) for posicao in range(1, 238)]


def test_opcao_nivel_4_ataca_com_a_derivacao_recebida(
    argon2id_minimo: Derivar,
) -> None:
    # Os dois cofres, o ataque, a medida do Argon2id e a estimativa usam a
    # derivação recebida; só a medida do PBKDF2 usa a dele.
    derivar = DerivarQueConta(argon2id_minimo)
    opcao_nivel_4(relogio_falso(*INSTANTES_DO_NIVEL_4), AvisoFalso(), derivar)
    # 2 cofres + 237 palpites + 10 medidos + 10 contra o Caio.
    assert derivar.chamadas == 2 + 237 + 10 + 10


def test_opcao_adulteracao_mostra_o_ctr_enganado_e_o_gcm_recusando(
    argon2id_minimo: Derivar,
) -> None:
    texto = opcao_adulteracao(argon2id_minimo)
    assert texto == descrever_adulteracao(True, CONTAS_TROCADAS, None, 1)


def test_opcao_adulteracao_deriva_uma_chave_com_a_derivacao_recebida(
    argon2id_minimo: Derivar,
) -> None:
    derivar = DerivarQueConta(argon2id_minimo)
    opcao_adulteracao(derivar)
    assert derivar.chamadas == 1


# ---------------------------------------------------------------------------
# Largura das linhas
# ---------------------------------------------------------------------------


def textos_do_programa() -> list[str]:
    """Monta um resultado de cada tipo e a mensagem de erro do menu.

    Os tempos extremos (o mais curto e um longo) dão as linhas mais largas.

    Returns:
        list[str]: Os resultados das opções e a mensagem de opção inválida.
    """
    aberto = Ataque(SENHA_DA_DORA, 237, CONTAS_DA_DORA, 999.9)
    fechado = Ataque(None, None, None, 999.9)
    palpites = montar_palpites()
    return [
        opcao_nivel_1(),
        descrever_nivel_2(guardar_base64(CONTAS_DA_DORA), CONTAS_DA_DORA, 0.0),
        descrever_nivel_2(guardar_base64(CONTAS_DA_DORA), CONTAS_DA_DORA, 999.9),
        descrever_nivel_3(bytes(213), aberto),
        descrever_nivel_3(bytes(213), fechado),
        descrever_nivel_4(aberto, 0.0001, 9.9999, 9.9999, palpites),
        # Um palpite do Argon2id de 19 MiB nunca leva menos de 0,1 ms; o do
        # PBKDF2, sim.
        descrever_nivel_4(fechado, 0.00004, 0.0001, 0.0001, [*palpites, SENHA_DO_CAIO]),
        descrever_nivel_4(aberto, 0.0003, 0.9999, 0.9999, palpites),
        descrever_adulteracao(True, CONTAS_TROCADAS, None, 1),
        descrever_adulteracao(True, CONTAS_TROCADAS, None, 99),
        descrever_adulteracao(False, CONTAS_TROCADAS, CONTAS_TROCADAS, 1),
        f"❌ Opção inválida. Digite um número de 1 a {len(OPCOES)}.",
    ]


def test_nenhuma_linha_dos_textos_passa_da_largura_maxima() -> None:
    for texto in textos_do_programa():
        for linha in texto.splitlines():
            assert colunas(linha) <= LARGURA_MAXIMA, linha


def test_o_pedido_nao_passa_da_largura_maxima() -> None:
    assert colunas(PEDIDO_OPCAO) <= LARGURA_MAXIMA


def test_o_contador_escreve_por_cima_e_nao_passa_da_largura_maxima(
    capsys: pytest.CaptureFixture[str],
) -> None:
    mostrar_progresso(120, 500)
    mostrar_progresso(500, 500)
    saida = capsys.readouterr().out
    assert saida == "\r🔎 Palpite 120 de 500\r🔎 Palpite 500 de 500"
    assert colunas("🔎 Palpite 500 de 500") <= LARGURA_MAXIMA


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
    main(LeitorFalso("6"))
    assert capsys.readouterr().out.startswith(
        f"{TITULO}\n\n"
        "1 : Nível 1: texto puro\n"
        "2 : Nível 2: Base64\n"
        "3 : Nível 3: senha mestra fraca\n"
        "4 : Nível 4: Argon2id\n"
        "5 : Nível 4: adulteração\n"
        "6 : Sair\n\n"
    )


def test_main_mostra_titulo_resultado_e_menu_nessa_ordem(
    capsys: pytest.CaptureFixture[str],
) -> None:
    ler = LeitorFalso("1", "6")
    main(ler)
    tela = ultima_tela(capsys.readouterr().out)
    assert tela.startswith(
        f"{TITULO}\n\n{opcao_nivel_1()}\n\n1 : Nível 1: texto puro\n"
    )
    assert ler.pedidos == [PEDIDO_OPCAO, PEDIDO_OPCAO]


@pytest.mark.parametrize(
    ("escolha", "instantes", "montar"),
    [
        ("1", (), opcao_nivel_1),
        (
            " 2 ",
            INSTANTES_DO_NIVEL_2,
            lambda: opcao_nivel_2(relogio_falso(*INSTANTES_DO_NIVEL_2)),
        ),
        ("4", INSTANTES_DO_NIVEL_4, nivel_4_barato),
        ("5", (), lambda: opcao_adulteracao(argon2id_com(MEMORIA_MINIMA_KIB, 1))),
    ],
)
def test_main_mostra_o_resultado_de_cada_opcao(
    capsys: pytest.CaptureFixture[str],
    argon2id_minimo: Derivar,
    escolha: str,
    instantes: tuple[float, ...],
    montar: Callable[[], str],
) -> None:
    main(LeitorFalso(escolha, "6"), relogio_falso(*instantes), argon2id_minimo)
    tela = ultima_tela(capsys.readouterr().out)
    assert f"\n\n{montar()}\n\n1 : Nível 1: texto puro" in tela


def test_main_mostra_o_nivel_3(capsys: pytest.CaptureFixture[str]) -> None:
    # O arquivo cifrado muda a cada volta, então a tela não se compara inteira.
    main(LeitorFalso("3", "6"), relogio_falso(*INSTANTES_DO_NIVEL_3))
    tela = ultima_tela(capsys.readouterr().out)
    assert "\n\n🔒 O arquivo cifrado (213 bytes):\n" in tela
    assert "\n🔓 Aberto no palpite 237, em 81,4 ms.\n" in tela
    assert f"\n{FIM_DO_NIVEL_3[-1]}\n\n1 : Nível 1: texto puro" in tela


def test_main_mostra_o_contador_durante_o_ataque_ao_argon2id(
    capsys: pytest.CaptureFixture[str], argon2id_minimo: Derivar
) -> None:
    main(LeitorFalso("4", "6"), relogio_falso(*INSTANTES_DO_NIVEL_4), argon2id_minimo)
    saida = capsys.readouterr().out
    # O contador sai entre o pedido do menu e a tela seguinte.
    contador = saida[saida.index("\r") : saida.rindex(TITULO)]
    assert contador.split("\r")[1:] == [
        f"🔎 Palpite {posicao} de 500" for posicao in range(1, 238)
    ]


@pytest.mark.parametrize("entrada", ["", "0", "7", "9", "abc", "1.5", "٣", "x" * 500])
def test_main_recusa_a_opcao_invalida(
    capsys: pytest.CaptureFixture[str], entrada: str
) -> None:
    main(LeitorFalso(entrada, "6"))
    tela = ultima_tela(capsys.readouterr().out)
    assert "❌ Opção inválida. Digite um número de 1 a 6." in tela


def test_main_limpa_a_tela_a_cada_volta(
    capsys: pytest.CaptureFixture[str], limpezas: list[None]
) -> None:
    main(LeitorFalso("x", "1", "6"))
    assert len(limpezas) == 3
    assert capsys.readouterr().out.count(TITULO) == 3


def test_main_o_resultado_some_na_volta_seguinte(
    capsys: pytest.CaptureFixture[str],
) -> None:
    main(LeitorFalso("1", "x", "6"))
    tela = ultima_tela(capsys.readouterr().out)
    assert "Lua-cheia-47" not in tela


def test_main_sai_pelo_menu_com_despedida(capsys: pytest.CaptureFixture[str]) -> None:
    main(LeitorFalso("6"))
    assert capsys.readouterr().out.endswith("6 : Sair\n\n" + DESPEDIDA)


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


def test_main_sai_sem_stack_trace_no_meio_do_ataque_ao_argon2id(
    capsys: pytest.CaptureFixture[str], argon2id_minimo: Derivar
) -> None:
    # O Ctrl+C chega na 5ª chave derivada: a do cofre e as dos palpites 1 a 3
    # passaram, e a do palpite 4 é interrompida.
    derivadas: list[str] = []

    def derivar_e_interromper(senha: str, sal: bytes) -> bytes:
        derivadas.append(senha)
        if len(derivadas) == 5:
            raise KeyboardInterrupt
        return argon2id_minimo(senha, sal)

    main(LeitorFalso("4"), relogio_falso(0.0), derivar_e_interromper)
    saida = capsys.readouterr().out
    assert saida.endswith("\r🔎 Palpite 4 de 500" + ENCERRADA)
    assert "Palpite 5 de" not in saida


def test_main_le_o_teclado_com_o_input_e_mede_com_o_perf_counter() -> None:
    parametros = inspect.signature(main).parameters
    assert parametros["ler"].default is input
    assert parametros["relogio"].default is time.perf_counter


def test_main_ataca_o_nivel_4_com_o_argon2id_real() -> None:
    parametros = inspect.signature(main).parameters
    assert parametros["derivar"].default is derivar_argon2id


# ---------------------------------------------------------------------------
# Nada sai do computador
# ---------------------------------------------------------------------------


# Os módulos que o `main.py` pode importar: nenhum de rede, de arquivo ou de
# processo. Do `cryptography`, só os de que os cofres e a adulteração precisam.
MODULOS_PREVISTOS = {
    "__future__",
    "base64",
    "collections.abc",
    "cryptography.exceptions",
    "cryptography.hazmat.primitives.ciphers",
    "cryptography.hazmat.primitives.ciphers.aead",
    "cryptography.hazmat.primitives.ciphers.algorithms",
    "cryptography.hazmat.primitives.ciphers.modes",
    "cryptography.hazmat.primitives.kdf.argon2",
    "hashlib",
    "os",
    "sys",
    "time",
    "typing",
}

# O `os` e o `sys` também abrem caminho para o disco (`os.open`, `os.popen`,
# `os.remove`) e para a linha de comando (`sys.argv`): deles, só o que o
# programa usa para limpar a tela, sortear o sal e o IV e reconfigurar a saída.
ATRIBUTOS_PREVISTOS = {
    ("os", "name"),
    ("os", "system"),
    ("os", "urandom"),
    ("sys", "stdout"),
}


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
