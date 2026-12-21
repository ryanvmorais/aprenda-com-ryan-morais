---
feature: Cofre de senhas via terminal, em quatro níveis, cada um atacado e corrigido pelo seguinte
status: concluído
date: 2026-12-21
related:
  - 001-cofre-de-senhas/requirements.md
origin: concepção
---

# 001 — Cofre de senhas — design

## Visão geral da abordagem

Um único módulo (`main.py`) com funções pequenas, uma por responsabilidade, em cinco grupos: as
contas (juntar em texto e separar de volta), os cofres (guardar e abrir em cada nível, derivar a
chave, cifrar e decifrar), os ataques (montar a lista de palpites, atacar, medir um palpite e
adulterar um byte), os textos (o resultado de cada opção, devolvido sem imprimir) e a tela
(limpar, desenhar o quadro, mostrar o progresso e ler a opção). Contas, cofres, ataques e textos
são funções puras, a não ser pelos bytes sorteados; só `limpar_tela`, `mostrar_progresso`,
`exibir_tela` e `main()` tocam no terminal.

Os níveis são um caminho só, em que cada um troca uma peça do anterior: o nível 1 grava o texto
das contas em bytes; o nível 2 passa esses bytes pelo `base64`; o nível 3 os cifra com o AES-GCM,
com a chave que o PBKDF2 deriva da senha mestra; o nível 4 troca o PBKDF2 pelo Argon2id, sem mudar
mais nada. O ataque de dicionário é uma função só, que recebe a derivação de chave do cofre que
ataca: a mesma `atacar` abre o cofre do nível 3 em décimos de segundo e o do nível 4 em segundos,
e a diferença é toda do custo de cada palpite. A adulteração cifra o mesmo texto com o AES-CTR e
com o AES-GCM e troca o mesmo byte nos dois arquivos.

`main()` repete o laço do menu: limpa a tela, mostra o título, o resultado da ação anterior e o
menu, lê a opção e guarda o texto que a opção devolveu para a próxima volta. A leitura do teclado,
o relógio e a derivação de chave do nível 4 entram por parâmetro, e o Ctrl+C é tratado num lugar
só.

## Layout de módulos

```text
main.py                # constantes, contas, cofres, ataques, textos, tela e main()
tests/test_main.py     # suíte pytest
```

O programa não lê nem cria nenhum arquivo: os "arquivos" dos cofres são valores `bytes` que vivem
só enquanto a opção monta o resultado (RNF-07, decisão 4 do `requirements.md`).

## Modelo de dados

Uma conta é uma `NamedTuple` `Conta(nome: str, usuario: str, senha: str)` (ADR-1). O arquivo de
cada nível é `bytes`: no nível 1, o texto das contas em UTF-8; no nível 2, esse texto em Base64;
nos níveis 3 e 4, `sal (16 bytes) + IV (12 bytes) + cifrado`, em que o cifrado do AES-GCM já traz
no fim a etiqueta de autenticação de 16 bytes (ADR-3). No AES-CTR da adulteração, o arquivo é
`nonce (16 bytes) + cifrado`, sem etiqueta. O resultado de um ataque é uma `NamedTuple`
`Ataque(senha: str | None, posicao: int | None, contas: list[Conta] | None, segundos: float)`:
a senha mestra achada, o número do palpite que abriu o cofre, contado de 1, as contas abertas e o
tempo do ataque; os três primeiros campos são `None` quando a lista acaba sem abrir.

Constantes de módulo:

- `CONTAS_DA_DORA` e `CONTAS_DO_CAIO: list[Conta]`: as quatro contas inventadas de cada um, com os
  valores da seção "Interfaces" (RNF-10).
- `SENHA_DA_DORA = "girassol123"` e `SENHA_DO_CAIO = "varanda-tijolo-neblina-garfo-apito"`: as
  senhas mestras, uma fraca, dentro da lista, e uma forte, fora dela (decisão 5).
- `PALAVRAS: list[str]`: as 100 palavras da lista do atacante, e `FINAIS = ["", "1", "123", "12",
  "1234"]`: o que ele junta a cada uma (RF-06, ADR-5).
- `SEPARADOR = ";"`: o que separa os campos de uma conta no texto (ADR-2).
- `ITERACOES = 1_000`: as iterações do PBKDF2-SHA-256 do nível 3 (RNF-08).
- `MEMORIA_KIB = 19_456`, `PASSADAS = 2`, `VIAS = 1` e `TAMANHO_CHAVE = 32`: o Argon2id do nível 4
  e o tamanho, em bytes, de toda chave do programa (RNF-08).
- `TAMANHO_SAL = 16`, `TAMANHO_IV = 12` e `TAMANHO_NONCE = 16`: os bytes sorteados de cada cofre
  (RNF-08, ADR-3).
- `PALPITES_MEDIDOS = 10`: quantos palpites a estimativa do cofre do Caio mede (RF-07, ADR-6).
- `TROCA = ("4", "9")`: o caractere da senha do banco da Dora que a adulteração troca e o que ela
  põe no lugar (RF-08, ADR-8).
- `LARGURA = 54`: as colunas de uma linha do programa, usadas para cortar o Base64 (ADR-11).
- `OPCOES: list[str]`: o menu, numerado a partir de 1 na exibição: `Nível 1: texto puro`,
  `Nível 2: Base64`, `Nível 3: senha mestra fraca`, `Nível 4: Argon2id`, `Nível 4: adulteração`
  e `Sair`.

Apelidos de tipo para os parâmetros injetáveis, com a instrução `type` (Python 3.12) e `Callable`
de `collections.abc` (RNF-06):

- `type Leitor = Callable[[str], str]`: recebe o texto do pedido e devolve o que foi digitado, como
  o `input`.
- `type Relogio = Callable[[], float]`: devolve o instante atual em segundos, como o
  `time.perf_counter`.
- `type Derivar = Callable[[str, bytes], bytes]`: recebe a senha e o sal e devolve a chave, como
  `derivar_pbkdf2` e `derivar_argon2id`.
- `type Avisar = Callable[[int, int], None]`: recebe o palpite atual e o total, como
  `mostrar_progresso`.

## Componentes

### `juntar_contas(contas)`

Função pura: uma linha por conta, com nome, usuário e senha separados por `SEPARADOR`, e as linhas
unidas por `"\n"`, sem quebra no fim. Devolve `str` (ADR-2).

### `separar_contas(texto)`

Função pura, o inverso de `juntar_contas`: divide o texto em linhas e cada linha em três campos,
devolvendo `list[Conta]` (ADR-2).

### `guardar_texto_puro(contas)` e `ler_texto_puro(arquivo)`

Nível 1. A primeira devolve `juntar_contas(contas).encode("utf-8")`; a segunda faz o caminho de
volta, sem senha nem chave (RF-04).

### `guardar_base64(contas)` e `desfazer_base64(arquivo)`

Nível 2. A primeira passa os bytes do texto pelo `base64.b64encode`; a segunda os devolve pelo
`base64.b64decode` e separa as contas, também sem senha nem chave (RF-05).

### `derivar_pbkdf2(senha, sal)`

Função pura: `hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, ITERACOES)`, que devolve os
32 bytes da chave (RF-06, RNF-08).

### `derivar_argon2id(senha, sal)`

Função pura: o `Argon2id` do `cryptography`, com `salt=sal`, `length=TAMANHO_CHAVE`,
`iterations=PASSADAS`, `lanes=VIAS` e `memory_cost=MEMORIA_KIB`, derivando a chave da senha em
UTF-8 (RF-07, RNF-08). Um objeto `Argon2id` deriva uma vez só, então a função cria um por chamada.

### `cifrar_gcm(texto, chave)` e `decifrar_gcm(arquivo, chave)`

A primeira sorteia o IV com `os.urandom(TAMANHO_IV)` e devolve `iv + AESGCM(chave).encrypt(iv,
texto, None)`. A segunda separa o IV, decifra e devolve os bytes do texto, ou `None` quando o
`decrypt` lança `InvalidTag`: senha errada e arquivo adulterado dão a mesma recusa (RF-06, RF-08).

### `trancar(contas, senha, derivar)` e `abrir(arquivo, senha, derivar)`

Níveis 3 e 4. `trancar` sorteia o sal com `os.urandom(TAMANHO_SAL)`, deriva a chave e devolve
`sal + cifrar_gcm(texto, chave)`. `abrir` separa o sal, deriva a chave com a senha dada e devolve
as contas, ou `None` se `decifrar_gcm` recusou. O nível 3 passa `derivar_pbkdf2`; o nível 4,
`derivar_argon2id` (RF-06, RF-07, ADR-4).

### `montar_palpites()`

Função pura: `[palavra + final for final in FINAIS for palavra in PALAVRAS]`, os 500 palpites com
os finais por fora, na ordem em que o atacante os tenta (RF-06, ADR-5).

### `atacar(arquivo, derivar, palpites, relogio, avisar)`

Tenta cada palpite com `abrir`, na ordem, chamando `avisar(posicao, total)` antes de cada um, e
para no primeiro que abre. Devolve um `Ataque` com o tempo medido pelo `relogio` do primeiro
palpite ao último tentado (RF-06, RF-07, ADR-4, ADR-7).

### `estimar(arquivo, derivar, palpites, relogio)`

Tenta só os `PALPITES_MEDIDOS` primeiros palpites contra o cofre e devolve o tempo médio de um
palpite, em segundos, medido pelo `relogio` (RF-07, ADR-6).

### `medir_palpite(derivar, relogio)`

Deriva `PALPITES_MEDIDOS` chaves de uma senha qualquer, com um sal sorteado, e devolve o tempo
médio de uma, em segundos. O nível 4 a usa para o tempo de um palpite do PBKDF2, que compara com o
do Argon2id (RF-07).

### `cifrar_ctr(texto, chave)` e `decifrar_ctr(arquivo, chave)`

Adulteração. A primeira sorteia o nonce com `os.urandom(TAMANHO_NONCE)` e devolve `nonce +` o
cifrado do `Cipher(AES(chave), CTR(nonce))`; a segunda separa o nonce e devolve o que o decifrador
produz, sem conferir nada (RF-08, ADR-8).

### `posicao_da_troca(cabecalho)`

Função pura: a posição, no arquivo, do byte de `TROCA[0]` dentro da senha do banco da Dora, que é
o tamanho do cabeçalho (12 bytes do IV ou 16 do nonce) mais a posição desse caractere no texto das
contas. O AES-GCM e o AES-CTR cifram byte a byte, sem mudar o tamanho, então o byte 40 do texto é
o byte 40 do cifrado (RF-08, ADR-8).

### `adulterar(arquivo, posicao)`

Função pura: devolve uma cópia do arquivo com o byte de `posicao` combinado por XOR com
`ord(TROCA[0]) ^ ord(TROCA[1])`. Na cifra de fluxo, isso troca o `4` do texto decifrado pelo `9`
sem que quem adultera conheça a chave (RF-08, ADR-8).

### `formatar_tempo(segundos)`

Função pura: abaixo de 0,1 milissegundo, `menos de 0,1 ms`; abaixo de 1 segundo, em
milissegundos com uma casa (`0,3 ms`); a partir dele, em segundos com uma casa (`7,6 s`); sempre
com a vírgula decimal (RNF-09, ADR-10).

### `mostrar_bytes(arquivo)`

Função pura: os primeiros 16 bytes em hexadecimal, separados por espaço e seguidos de
reticências, como `3f a1 9c 04 …` (ADR-3).

### `cortar(linha)` e `listar_contas(contas)`

Funções puras. `cortar` limita a linha a `LARGURA` caracteres, com as reticências no último, para
o Base64 numa linha só (ADR-11). `listar_contas` devolve uma linha por conta, no formato
`- Banco Girândola: dora.exemplo / Lua-cheia-47`.

### As `descrever_*`

`descrever_nivel_1`, `descrever_nivel_2`, `descrever_nivel_3`, `descrever_nivel_4` e
`descrever_adulteracao` são funções puras que recebem os valores já calculados (os arquivos, os
`Ataque`, os tempos medidos) e devolvem o texto do quadro de cada opção, terminado pelo defeito e
pela correção (RF-03 a RF-08).

### As `opcao_*`

`opcao_nivel_1()`, `opcao_nivel_2(relogio)`, `opcao_nivel_3(relogio)`,
`opcao_nivel_4(relogio, avisar, derivar)` e `opcao_adulteracao(derivar)` montam o cofre do nível,
rodam o ataque e devolvem o texto da `descrever_*` correspondente. O
`derivar` de `opcao_nivel_4` e de `opcao_adulteracao` vale `derivar_argon2id` no programa; os
testes passam um Argon2id de custo mínimo (ADR-4).

### `limpar_tela()`, `mostrar_progresso(atual, total)` e `exibir_tela(resultado)`

`limpar_tela` chama `os.system` com `cls` ou `clear` (ADR-12). `mostrar_progresso` reescreve a
mesma linha com `\r` e `flush=True` (`🔎 Palpite 120 de 500`), para o ataque ao Argon2id não
parecer travado (RF-07, ADR-7). `exibir_tela` imprime o título, o resultado da ação anterior, se
houver, e o menu numerado de `OPCOES` (RF-01).

### `main(ler, relogio, derivar)`

Repete: limpa a tela, exibe o quadro, lê a opção e escolhe num `if`/`elif` qual função `opcao_*`
chamar, guardando o texto devolvido; na opção inválida, guarda a mensagem de opção inválida
(RF-02); em Sair, encerra o laço com a despedida (RF-09). Os padrões são `ler=input`,
`relogio=time.perf_counter` e `derivar=derivar_argon2id` (RNF-06, ADR-13). O laço inteiro fica
dentro de um `try` que captura `KeyboardInterrupt` e `EOFError`, inclusive durante um ataque
(RNF-04, ADR-14).

## Interfaces

### O terminal

Como a tela é limpa a cada volta do menu, o terminal mostra sempre um quadro só. Os quadros
abaixo são ilustrativos: o texto exato de cada mensagem fica no `main.py`, os bytes em hexadecimal
mudam a cada volta, porque o sal e o IV são sorteados, e os tempos são os de um computador comum.
O nível 1:

```text
======== COFRE DE SENHAS ========

📄 O arquivo, como quem o copiou o vê (169 bytes):
Banco Girândola;dora.exemplo;Lua-cheia-47
Correio Pombal;dora@example.com;cafe.com.bolo
Loja Tamanduá;dora.exemplo;Meia9furada
Rede Varanda;doradoexemplo;rede&sombra22
❌ Quem copia o arquivo lê tudo, sem senha.
💡 O nível 2 disfarça o texto em Base64.

1 : Nível 1: texto puro
2 : Nível 2: Base64
3 : Nível 3: senha mestra fraca
4 : Nível 4: Argon2id
5 : Nível 4: adulteração
6 : Sair

Escolha uma opção:
```

O nível 2 ocupa o mesmo lugar, entre o título e o menu:

```text
📄 O arquivo em Base64 (228 bytes):
QmFuY28gR2lyw6JuZG9sYTtkb3JhLmV4ZW1wbG87THVhLWNoZWl…
🔓 Desfeito pelo b64decode em menos de 0,1 ms:
- Banco Girândola: dora.exemplo / Lua-cheia-47
- Correio Pombal: dora@example.com / cafe.com.bolo
- Loja Tamanduá: dora.exemplo / Meia9furada
- Rede Varanda: doradoexemplo / rede&sombra22
❌ Base64 é codificação, não cifra: não tem chave.
💡 O nível 3 cifra com o AES-GCM, e a chave vem
   da senha mestra.
```

O nível 3:

```text
🔒 O arquivo cifrado (213 bytes):
   3f a1 9c 04 7e 55 d2 18 b0 6a e3 41 0c 97 5b 2d …
   A senha mestra não está nele.
🔎 100 palavras × 5 finais = 500 palpites
🔓 Aberto no palpite 237, em 81,4 ms.
   Senha mestra: girassol123
- Banco Girândola: dora.exemplo / Lua-cheia-47
- Correio Pombal: dora@example.com / cafe.com.bolo
- Loja Tamanduá: dora.exemplo / Meia9furada
- Rede Varanda: doradoexemplo / rede&sombra22
❌ Com 1.000 iterações, cada palpite sai quase
   de graça, e a senha fraca cai na lista.
💡 O nível 4 troca o PBKDF2 pelo Argon2id.
```

O nível 4, durante o ataque, mostra o contador numa linha só, abaixo do menu:

```text
Escolha uma opção: 4
🔎 Palpite 120 de 500
```

E, no fim:

```text
🔓 Cofre da Dora aberto no palpite 237, em 7,6 s.
⌛ Um palpite com o PBKDF2: 0,3 ms.
   Um palpite com o Argon2id: 32,0 ms e 19 MiB,
   93 vezes mais lento.
🔒 Cofre do Caio: 10 palpites medidos, 32,1 ms
   cada. A lista inteira: 500 × 32,1 ms = 16,1 s,
   e nenhum palpite abre: a senha dele, de cinco
   palavras sorteadas, não está na lista.
❌ O Argon2id atrasa o ataque, mas a senha fraca
   ainda cai. Só a senha forte resiste.
💡 Outro defeito: trocar um byte do arquivo.
   Veja a opção 5.
```

A adulteração:

```text
🔑 Chave da senha da Dora, pelo Argon2id.
✅ Arquivo intacto: o AES-CTR e o AES-GCM abrem.
🔧 Um byte trocado: o 4 de Lua-cheia-47 vira 9.
🚨 O AES-CTR abriu sem aviso:
   Banco Girândola: Lua-cheia-97 (era Lua-cheia-47)
🔒 O AES-GCM recusou: 1 byte mudou, e a etiqueta
   de autenticação não bateu.
💡 O AES-GCM é a cifra dos níveis 3 e 4. O que a
   criptografia não resolve está no README.
```

A mensagem de erro do menu ocupa o mesmo lugar: `❌ Opção inválida. Digite um número de 1 a 6.`
O menu segue o formato do `calculadora_simples` (`1 : Nível 1: texto puro`). Nenhuma linha escrita
pelo programa passa de 54 colunas, com os emojis contando duas; os emojis são todos de um só
caractere, sem seletor de variação, para a largura não mudar de um terminal para outro.

### As contas e as senhas mestras

As contas, todas inventadas (RNF-10), com o e-mail no domínio `example.com`, reservado para
exemplos pela RFC 2606:

| Pessoa | Conta           | Usuário            | Senha           |
| ------ | --------------- | ------------------ | --------------- |
| Dora   | Banco Girândola | `dora.exemplo`     | `Lua-cheia-47`  |
| Dora   | Correio Pombal  | `dora@example.com` | `cafe.com.bolo` |
| Dora   | Loja Tamanduá   | `dora.exemplo`     | `Meia9furada`   |
| Dora   | Rede Varanda    | `doradoexemplo`    | `rede&sombra22` |
| Caio   | Banco Girândola | `caio.exemplo`     | `Trem&bala-19`  |
| Caio   | Correio Pombal  | `caio@example.com` | `pao.na.chapa`  |
| Caio   | Loja Tamanduá   | `caio.exemplo`     | `Bota7molhada`  |
| Caio   | Rede Varanda    | `caiodoexemplo`    | `vento#sul31`   |

A senha mestra da Dora é `girassol123`, a 37ª palavra com o final `123`; a do Caio,
`varanda-tijolo-neblina-garfo-apito`, cinco palavras sorteadas. O texto das contas da Dora tem 169
bytes, 228 em Base64 e 213 no arquivo do AES-GCM (16 de sal, 12 de IV, 169 cifrados e 16 de
etiqueta).

### A lista de palpites

As 100 palavras, na ordem em que o atacante as tenta, sem acento e em minúscula:

```text
senha amor brasil familia futebol cachorro gatinho princesa estrela felicidade
saudade liberdade sucesso vitoria campeao dragao tigre leao aguia borboleta
chocolate brigadeiro pipoca banana morango abacaxi laranja melancia cafezinho feijoada
praia verao inverno primavera domingo janeiro girassol margarida violeta orquidea
jardim floresta montanha cachoeira oceano planeta universo galaxia cometa foguete
musica guitarra violao sanfona samba carnaval fantasia alegria esperanca coragem
amizade namorado casamento menina menino mamae papai vovo filhinha irmao
escola caderno professor estudante trabalho escritorio dinheiro tesouro segredo cofre
mestre guerreiro soldado capitao pirata castelo rainha principe gigante fantasma
computador internet teclado sistema usuario mudar entrar acesso bemvindo teste
```

Com os finais por fora (as 100 palavras sozinhas, depois as 100 com `1`, depois com `123`), a
senha da Dora é o palpite 200 + 37 = 237 (ADR-5).

## ADRs

### ADR-1 — Funções soltas; a conta e o resultado do ataque como `NamedTuple`

**Decisão.** O programa é um conjunto de funções no nível do módulo; a conta é a `NamedTuple`
`Conta` e o resultado do ataque, a `NamedTuple` `Ataque`.

**Alternativas.** (a) uma classe por nível, com os métodos `guardar` e `abrir`. (b) tuplas soltas
(`tuple[str, str, str]`). (c) `dataclass`.

**Porquê.** Cada operação é independente: entram as contas, a senha ou o arquivo, e sai o arquivo
ou as contas, como nos projetos anteriores da série. A conta tem três campos usados em vários
lugares, e `conta.senha` se lê melhor que `conta[2]`. Descartar (a): os níveis não guardam estado,
e a troca de uma peça entre um nível e outro se vê melhor em funções lado a lado. Descartar (c): a
`NamedTuple` é imutável e se desempacota no `for`, que é tudo o que o programa pede.

**Trade-off.** A `NamedTuple` é uma ideia a mais para quem começa, explicada num comentário.

### ADR-2 — As contas em texto, uma por linha, com os campos separados por `;`

**Decisão.** O texto que os cofres guardam tem uma conta por linha, com nome, usuário e senha
separados por `;`, sem quebra de linha no fim.

**Alternativas.** (a) JSON, como na `lista_de_tarefas`. (b) o módulo `csv`.

**Porquê.** O arquivo do nível 1 parece o `contas.txt` que alguém escreveria e cabe na tela de 54
colunas; o caminho de volta é um `split`. Nenhum valor das contas inventadas tem `;` ou quebra de
linha. Descartar (a): o JSON das quatro contas ocuparia o dobro de linhas no quadro do nível 1.
Descartar (b): as aspas e o escape do `csv` resolvem um caso que os dados fixos não têm.

**Trade-off.** Um `;` numa conta quebraria a separação; os dados são fixos no código, e um teste
confere que nenhum campo tem o separador.

### ADR-3 — O cofre cifrado em `sal + IV + cifrado`, com os bytes sorteados pelo `os.urandom`

**Decisão.** O arquivo dos níveis 3 e 4 é a concatenação do sal (16 bytes), do IV (12 bytes) e do
cifrado do AES-GCM, que traz a etiqueta nos 16 bytes finais. Sal, IV e nonce vêm do `os.urandom`. O
quadro mostra os primeiros 16 bytes em hexadecimal.

**Alternativas.** (a) guardar os campos em JSON com Base64, como num formato de troca. (b) os bytes
pelo `secrets.token_bytes`. (c) mostrar o arquivo inteiro em Base64.

**Porquê.** O sal e o IV não são segredo e precisam viajar com o cifrado: juntá-los no começo é o
formato mais comum de arquivo cifrado, e a separação na volta é fatiar os bytes. O `os.urandom` é
o que a documentação do `cryptography` usa nos exemplos do AES-GCM. Descartar (b): os dois leem a
mesma fonte do sistema, e o `secrets` foi o centro do `gerador_de_senhas`, não deste. Descartar
(c): 213 bytes em Base64 encheriam quatro linhas sem ensinar mais que 16 bytes em hexadecimal.

**Trade-off.** O hexadecimal é uma notação nova para quem nunca a viu, explicada no README.

### ADR-4 — A derivação de chave entra por parâmetro

**Decisão.** `trancar`, `abrir`, `atacar`, `estimar` e as opções do nível 4 recebem a função que
deriva a chave (`Derivar`). O programa passa `derivar_pbkdf2` ao nível 3 e `derivar_argon2id` ao
nível 4; a suíte passa, ao nível 4, um Argon2id com o custo mínimo (8 KiB, 1 passada).

**Alternativas.** (a) cada nível chama a sua derivação direto, e a suíte espera o ataque real. (b)
a suíte troca a derivação com `monkeypatch`.

**Porquê.** Um ataque real ao Argon2id leva perto de 8 segundos (237 palpites de 32 ms, medidos com
o `cryptography` 51.0.1), e a suíte teria vários. O Argon2id de custo mínimo leva 0,04 ms por
palpite e passa pelo mesmo código do `cryptography`. Os parâmetros reais têm o seu teste: as
constantes conferidas contra o RNF-08 e um cofre aberto com `derivar_argon2id` e a senha certa
(uma derivação). O parâmetro também deixa à vista que o ataque é o mesmo e só o custo muda.
Descartar (b): seria um segundo `monkeypatch` na suíte, que tem um só.

**Trade-off.** Um parâmetro a mais nas funções do nível 4 e em `main()`.

### ADR-5 — A lista com os finais por fora

**Decisão.** `montar_palpites` tenta as 100 palavras sem final, depois as 100 com `1`, com `123`,
com `12` e com `1234`, nesta ordem.

**Alternativas.** (a) as palavras por fora: cada palavra com os cinco finais antes da seguinte.

**Porquê.** É a ordem de quem ataca: primeiro as senhas mais prováveis de todas (a palavra
sozinha), depois o final mais comum. Com ela, a senha da Dora é o palpite 237, o mesmo do Cofre de
Vidro, para quem vem de lá reconhecer o número. Descartar (a): mudaria o palpite para 183, sem
ganho.

**Trade-off.** Nenhum relevante.

### ADR-6 — O cofre do Caio estimado por 10 palpites medidos

**Decisão.** O nível 4 tenta os 10 primeiros palpites contra o cofre do Caio, mede o tempo médio e
mostra a conta da lista inteira (500 × tempo de um palpite). O texto diz que nenhum palpite abre
porque `SENHA_DO_CAIO` não está entre os palpites, o que o programa confere com `in`.

**Alternativas.** (a) rodar a lista inteira, perto de 16 segundos. (b) medir 100 palpites.

**Porquê.** O que se quer mostrar é o custo, e 10 palpites de 32 ms já dão uma média estável em
0,3 s. A afirmação de que nenhum abre é conferida, não suposta, e a suíte roda a lista inteira
contra o cofre do Caio com o Argon2id de custo mínimo. Descartar (b): três segundos de espera sem
mudar a primeira casa da média.

**Trade-off.** O "nenhum abre" vem de saber a senha, não de tentar; o texto diz isso em palavras
("a senha dele não está na lista").

### ADR-7 — O progresso por um `avisar` recebido

**Decisão.** `atacar` chama `avisar(posicao, total)` antes de cada palpite. O programa passa
`mostrar_progresso`, que reescreve a mesma linha com `\r`; os testes passam uma função que guarda
as chamadas.

**Alternativas.** (a) `atacar` imprime o progresso. (b) progresso só a cada 10 palpites.

**Porquê.** `atacar` continua sem imprimir, e o teste vê cada palpite tentado. A 32 ms por palpite,
reescrever a linha a cada um não pesa. Descartar (b): no nível 3, com 0,3 ms por palpite, o
contador nem aparece; no 4, a linha andando de um em um mostra o ataque acontecendo.

**Trade-off.** No nível 3, o contador escreve 237 vezes em 80 ms, invisível e sem custo
perceptível.

### ADR-8 — A adulteração por XOR num byte fixo, com a chave da senha da Dora

**Decisão.** A opção 5 deriva a chave de `SENHA_DA_DORA` pelo Argon2id, cifra as contas da Dora
com o AES-CTR e com o AES-GCM e troca, nos dois arquivos, o byte do `4` de `Lua-cheia-47`
combinando-o por XOR com `ord("4") ^ ord("9")`.

**Alternativas.** (a) chave sorteada. (b) byte sorteado. (c) trocar o byte por um valor
qualquer.

**Porquê.** A chave da senha mantém a história do quadro: a Dora abre o próprio arquivo com a
senha certa. O byte fixo dá sempre o mesmo resultado, testável. O XOR mostra o pior da cifra sem
integridade: quem adultera escolhe o caractere que sai (`Lua-cheia-97`), sem conhecer a chave,
porque o AES-CTR decifra cada byte com um XOR. Descartar (b) e (c): o byte trocado poderia cair
num separador ou virar um caractere que não se imprime, e o resultado mudaria a cada volta.

**Trade-off.** Uma derivação do Argon2id (32 ms) só para a chave, imperceptível.

### ADR-9 — `cryptography` como dependência, com o piso na versão atual

**Decisão.** O `pyproject.toml` declara `cryptography>=51.0.1` em `dependencies`.

**Alternativas.** (a) `argon2-cffi` para o Argon2id e `cryptography` para o AES. (b) PyCryptodome.

**Porquê.** O `cryptography` traz o AES-GCM, o AES-CTR e o Argon2id (desde a 44.0) num pacote só,
com wheels para Windows, Linux e macOS que já incluem o OpenSSL; o piso é a versão estável atual,
como nos outros mini-projetos. Descartar (a): duas dependências onde uma já serve. Descartar (b):
menos usado, e sem razão para trocar a biblioteca mais comum em Python.

**Trade-off.** Os atalhos não caem mais no Python do sistema (decisão 2 do `requirements.md`).

### ADR-10 — O relógio entra por parâmetro, e o tempo sai em ms ou s

**Decisão.** Todo tempo é medido pelo `relogio` recebido (`time.perf_counter` no programa) e
formatado por `formatar_tempo`, em milissegundos abaixo de 1 segundo e em segundos a partir dele,
com uma casa e a vírgula decimal; abaixo de 0,1 ms, o texto diz `menos de 0,1 ms`.

**Alternativas.** (a) `time.time`. (b) sempre em segundos.

**Porquê.** O `perf_counter` é o relógio de medir intervalos, que não volta quando o sistema
ajusta a hora. O relógio recebido deixa o teste conferir a conta da estimativa com valores fixos.
Os tempos vão de frações de milissegundo (o Base64) a segundos (o Argon2id), e uma unidade só
mostraria `0,0 s` ou `7600,0 ms`; o Base64, mais rápido que uma casa de milissegundo, sairia
`0,0 ms`, que parece erro. Descartar (a): pode andar para trás.

**Trade-off.** O tempo do Base64 não aparece exato, e não precisa: o que importa é que desfazer
não custa nada.

### ADR-11 — Linhas de até 54 colunas

**Decisão.** Os textos do programa cabem em `LARGURA` colunas, com os emojis contando duas, e o
Base64 do nível 2 passa por `cortar`.

**Alternativas.** (a) mostrar o Base64 inteiro.

**Porquê.** É a largura da cifra de César, que cabe num terminal estreito e na animação do README.
O Base64 inteiro, 228 caracteres, quebraria em cinco linhas sem mostrar nada além do começo.

**Trade-off.** Nenhum relevante.

### ADR-12 — `os.system` em vez de `subprocess.run(..., shell=True)`

**Decisão.** `limpar_tela` usa `os.system(comando)` com uma string fixa (`"cls"` ou `"clear"`).

**Alternativas.** (a) `subprocess.run(comando, shell=True)`.

**Porquê.** `comando` nunca vem do usuário: é sempre um literal escolhido pelo `os.name`, como nos
outros mini-projetos.

**Trade-off.** `os.system` não captura a saída do comando, o que não importa aqui.

### ADR-13 — `main()` como função, com reconfiguração do `sys.stdout` no import

**Decisão.** O laço do menu vive em `main()`, chamada pelo `if __name__ == "__main__"`, e o módulo
chama `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` no import, se o atributo
existir.

**Alternativas.** (a) o laço direto no bloco do guard. (b) não reconfigurar a saída.

**Porquê.** Uma função nomeada é importável e testável com um leitor falso (RNF-06). No Windows,
quando a saída não está presa a um console UTF-8, todo `print()` com emoji lançaria
`UnicodeEncodeError` (RNF-05). As duas decisões são as da cifra de César.

**Trade-off.** `errors="replace"` troca um caractere sem suporte por `?`, só num terminal que não
suporta UTF-8.

### ADR-14 — Ctrl+C tratado só em `main()`, também durante o ataque

**Decisão.** Um único `try`/`except (KeyboardInterrupt, EOFError)` envolve o laço de `main()` e
imprime a despedida.

**Alternativas.** (a) capturar o Ctrl+C dentro de `atacar` e voltar ao menu.

**Porquê.** Ctrl+C significa "sair do programa" em qualquer ponto, e o `KeyboardInterrupt` lançado
no meio do ataque sobe até `main()` sem código a mais (RNF-04). Descartar (a): o comportamento
mudaria só no nível 4, e o resultado de um ataque interrompido não teria o que mostrar.

**Trade-off.** Quem quer só cancelar o ataque sai do programa; abrir de novo leva um segundo.

## Impacto no código existente

O projeto é novo: nasce na pasta `mini_projetos/cofre_de_senhas/`, com o mesmo kit dos outros
mini-projetos (listado no `tasks.md`), e os atalhos `.bat` e `.sh` sem o caminho do Python do
sistema (RNF-02). O projeto não tem `.gitignore` próprio: o comum, da raiz, cobre tudo, porque o
programa não cria arquivo. Fora da pasta, ganha uma entrada na matriz `projeto` do `ci.yml` e do
`pip-audit.yml`, uma entrada `uv` no `dependabot.yml`, que passa a propor também as versões do
`cryptography`, e uma linha na tabela do `mini_projetos/README.md` e do `README.en.md`. Nenhum
outro mini-projeto muda.

## Riscos

- **Computador lento:** o ataque ao Argon2id pode passar de 8 segundos para dezenas. Mitigação: o
  contador mostra o ataque andando, e o Ctrl+C sai a qualquer momento.
- **`cryptography` sem Argon2id:** uma instalação compilada contra um OpenSSL antigo, ou contra o
  LibreSSL, lança `UnsupportedAlgorithm` ao derivar. Mitigação: as wheels oficiais, que o `uv`
  instala, trazem o OpenSSL; o README diz para rodar pelo `uv`.

## Estratégia de testes

Pontos de encaixe, a interface pública onde cada teste observa o comportamento:

- **`juntar_contas` e `separar_contas`:** pegam a ida e a volta do texto e o separador; deixam
  passar a apresentação do quadro.
- **As funções de guardar e de abrir de cada nível** (`guardar_texto_puro`, `ler_texto_puro`,
  `guardar_base64`, `desfazer_base64`, `trancar`, `abrir`): pegam o que cada arquivo contém e se
  ele abre sem chave ou só com a senha certa; deixam passar os textos.
- **`derivar_pbkdf2` e `derivar_argon2id`:** pegam a chave determinística para a mesma senha e o
  mesmo sal e diferente para outro sal; os parâmetros reais vêm conferidos pelas constantes.
- **`montar_palpites`, `atacar` e `estimar`:** pegam o tamanho e a ordem da lista, o palpite que
  abre cada cofre, o `avisar` chamado a cada palpite e a conta da estimativa; deixam passar o tempo
  real, que vem do relógio falso.
- **`posicao_da_troca`, `adulterar`, `decifrar_ctr` e `decifrar_gcm`:** pegam a troca do `4` pelo
  `9` no AES-CTR e a recusa do AES-GCM; deixam passar o texto do quadro.
- **`formatar_tempo`, `mostrar_bytes`, `cortar` e as `descrever_*`:** pegam o texto de cada
  resultado, o defeito e a correção no fim e a largura das linhas; são conferidas sem `capsys`,
  porque devolvem o texto.
- **`main(ler, relogio, derivar)`:** pega o menu, a ordem do quadro, a opção inválida, a saída e o
  Ctrl+C, com um leitor falso; deixa passar o efeito de `limpar_tela`.

Nenhum teste chama uma função interna fora dessa lista nem troca um colaborador por `monkeypatch`,
a não ser `limpar_tela`.

A suíte é unitária, com casos parametrizados. O relógio falso devolve instantes de uma lista, para
a conta da estimativa ser exata (500 × o tempo médio dos palpites medidos). O `avisar` falso guarda
as chamadas numa lista. O leitor falso (`LeitorFalso`, uma pequena classe com `__call__`, como na
cifra de César) devolve as respostas de uma lista e guarda os pedidos. O Argon2id de custo mínimo
é uma fixture que devolve uma `Derivar` com `memory_cost=8` e `iterations=1`. Nenhum teste usa a
rede, e nenhum espera: a única derivação com os parâmetros reais é a do teste que abre o cofre do
Argon2id com a senha certa.

Testes negativos e o controle positivo de cada um:

- **"O arquivo do nível 2 não traz senha legível"** tem o controle do nível 1, em que a mesma busca
  acha as quatro senhas.
- **"O arquivo cifrado não contém a senha mestra nem as senhas"** tem o controle de que o mesmo
  arquivo abre com a senha certa e devolve as quatro contas.
- **"Uma senha fora da lista não abre o cofre"** e **"nenhum palpite abre o cofre do Caio"** têm o
  controle de que o mesmo ataque, com a mesma derivação, abre o cofre da Dora no palpite 237.
- **"O AES-GCM recusa o arquivo adulterado"** tem o controle de que o mesmo arquivo, antes da troca,
  abre com a mesma chave.
- **"O `main.py` não importa rede, não abre arquivo, não lê `sys.argv`"** tem o controle de que cada
  forma recusada, num código de exemplo escrito no teste, é acusada.

Cada guarda é vista falhando antes do `[x]` da tarefa, com a linha que ela protege desfeita: o
`;` trocado por `,` em `separar_contas`, o IV fixo em vez de sorteado, os finais por dentro em
`montar_palpites`, o XOR trocado por um valor fixo em `adulterar`, um `import socket` no
`main.py`.

O RNF-07 tem um teste com o módulo `ast`, como o da cifra de César: ele lê o `main.py` e confere a
allow-list dos `import` (`__future__`, `base64`, `collections.abc`, `hashlib`, `os`, `sys`,
`time`, `typing` e os módulos do `cryptography` usados), que nenhuma chamada a `open` aparece, que
do `os` e do `sys` só `os.name`, `os.system`, `os.urandom` e `sys.stdout` são usados e que o
`input` só aparece como padrão do `ler`. Três testes medem a largura das linhas dos textos do
programa, do contador e do quadro inteiro (54 colunas, com os emojis contando duas). Ver
`tests/test_main.py` e a seção "Testes" do `requirements.md`.

## Desvios

1. **RF-06, RF-07:** `descrever_nivel_3` e `descrever_nivel_4` têm uma linha para o `Ataque` que
   não abriu o cofre (`🔒 Nenhum palpite abriu o cofre, em …` e `🔒 Cofre da Dora: nenhum palpite
   abriu, em …`). O programa nunca a mostra, porque a senha da Dora está na lista, mas o tipo do
   `Ataque` admite os campos `None`, e o texto não fica sem resposta para eles.
2. **Estratégia de testes:** `medir_palpite` e `mostrar_progresso` têm testes diretos, fora dos
   pontos de encaixe. O primeiro conta as derivações e confere a média, que o quadro do nível 4
   só mostra arredondada; o segundo confere o `\r` do contador, que em `main()` sai misturado à
   tela.
3. **RF-08:** `descrever_adulteracao` tem uma linha para o arquivo intacto que as cifras não
   abriram (`❌ Arquivo intacto: as cifras não o abriram.`) e outra para o AES-GCM que abre o
   arquivo trocado (`🚨 O AES-GCM também abriu o arquivo trocado.`). O programa nunca as mostra,
   mas a função recebe o resultado das cifras como parâmetro, e o texto não fica sem resposta
   para ele, como no desvio 1.
4. **RNF-11:** o que a criptografia não resolve fica num bloco em destaque no fim do "Guia de
   Implementação" do README, com título próprio em negrito, e não num título `###` à parte: o
   README mantém os mesmos títulos, na mesma ordem, do README da `cifra_de_cesar`, que a Etapa 5
   também pede.

## Notas de implementação

- **Tempos dos níveis 3 e 4,** medidos numa rodada real do `main.py` num notebook com Windows 11
  e o `cryptography` 51.0.1: o ataque ao PBKDF2 abre o cofre no palpite 237 em 78 ms, contando o
  contador; o ataque ao Argon2id, em 7,2 s; um palpite custa 0,3 ms com o PBKDF2 e 28,6 ms com o
  Argon2id (96 vezes mais); a estimativa do cofre do Caio dá 500 × 28,6 ms = 14,3 s.
- **Suíte das etapas 2 e 3:** 96 testes em 1,1 s; o Argon2id de custo mínimo leva 0,05 ms por
  palpite, e a única derivação com os parâmetros reais é a do teste que abre um cofre trancado
  pelo `derivar_argon2id` com um Argon2id montado com os valores escritos no teste.
- **Sabotagem dirigida:** 47 sabotagens no `main.py`, uma por vez, e os 56 testes novos ou
  mudados vistos falhando ao menos uma vez. A sabotagem do `except (KeyboardInterrupt,
  EOFError)` não deixa um teste vermelho: o `KeyboardInterrupt` sobe até o pytest e interrompe a
  suíte, o que também prova que o Ctrl+C no meio do ataque depende dessa linha.
- **Animação do README:** a sessão passa pelas cinco opções dos níveis, na ordem do menu, e sai,
  num ciclo de 17,2 s e 54 colunas; a tela parada, para quem pede movimento reduzido, é a da
  adulteração. Os tempos mostrados são os da gravação (o Argon2id abriu o cofre da Dora em 7,3 s,
  com 29,1 ms por palpite), e o README os cita como medidos ali, porque mudam com a máquina.
