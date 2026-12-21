---
feature: Cofre de senhas via terminal, em quatro níveis, cada um atacado e corrigido pelo seguinte
status: em andamento
date: 2026-12-21
related: []
origin: concepção
---

# 001 — Cofre de senhas

## Contexto e problema

Este mini-projeto é material de estudo para quem já viu o básico de Python e quer entender como
um cofre de senhas protege o que guarda. O programa guarda as mesmas contas inventadas de quatro
jeitos, um por nível, e ataca cada versão logo depois de guardá-la, mostrando o que o atacante
consegue e o que o nível seguinte troca para impedir: no nível 1, o texto puro, que quem copia o
arquivo lê; no nível 2, o Base64, que se desfaz sem chave; no nível 3, o AES-GCM com a chave
derivada da senha mestra pelo PBKDF2 de 1.000 iterações, que cai num ataque de dicionário porque
a senha mestra é fraca; no nível 4, o Argon2id no lugar do PBKDF2, que torna cada palpite caro
mas não salva a senha fraca, e a adulteração do arquivo, que o AES-CTR não percebe e o AES-GCM
recusa. Os níveis seguem os do site [Cofre de Vidro](https://cofre-de-vidro.ryanmorais.com.br),
em que se ataca no navegador o que este programa constrói no terminal.

É o quarto mini-projeto do grupo de segurança da série, depois do `gerador_de_senhas`, do
`verificador_de_forca_de_senha` e da `cifra_de_cesar`. Exercita a diferença entre codificar e
cifrar, a derivação de chave a partir de uma senha, o custo de cada palpite num ataque de
dicionário e a cifra autenticada. A criptografia vem toda de biblioteca: o programa escolhe as
peças e os parâmetros, nunca escreve um algoritmo. O resto (menu em laço, validação da entrada)
fica no nível dos outros mini-projetos, para o código se ler de cima para baixo.

O programa não é um gerenciador de senhas: as contas, os usuários e as senhas são inventados e
fixos no código, ele nunca pede uma senha e os ataques só rodam contra os cofres que ele mesmo
monta.

## Objetivos

- Guardar as mesmas contas inventadas em quatro níveis, do texto puro ao AES-GCM com Argon2id.
- Atacar cada nível logo depois de guardá-lo e mostrar o que o atacante obtém, com o tempo
  medido no computador de quem roda.
- Encerrar cada resultado dizendo o que falhou e o que o nível seguinte troca.
- Mostrar o ataque de dicionário abrindo o cofre de senha mestra fraca, com a conta do número de
  palpites à vista.
- Mostrar quanto o Argon2id encarece cada palpite em relação ao PBKDF2 de 1.000 iterações, e que
  só a senha mestra forte resiste à lista.
- Mostrar a adulteração de um byte passando pelo AES-CTR e sendo recusada pelo AES-GCM.
- Validar toda entrada do teclado sem que o programa quebre.
- Funcionar em Windows, Linux e macOS sem alteração de código.

## Não objetivos

- Ser um gerenciador de senhas: guardar, editar ou consultar contas de verdade.
- Pedir, ler ou guardar qualquer senha digitada, inclusive a senha mestra.
- Atacar arquivo, cofre ou serviço que não seja um dos cofres montados pelo próprio programa.
- Escrever algoritmo de criptografia próprio.
- O nível 5 do site (computador infectado, página falsa, senha esquecida): o que a criptografia
  não resolve fica numa seção do README, não no programa.
- Ler ou gravar arquivos, ou receber qualquer coisa pela linha de comando.
- Usar a rede.
- Interface gráfica ou web.

## Personas

- **Aprendiz de Python:** acabou de estudar os mini-projetos anteriores e quer ler, nível a
  nível, o que muda no código para o cofre resistir ao ataque anterior.
- **Quem veio do Cofre de Vidro:** atacou os cofres no navegador e quer ver, em Python, como cada
  versão é construída e por que a seguinte resiste.
- **Curioso por criptografia:** quer ver com os próprios olhos a diferença entre codificar e
  cifrar e entre uma cifra que confere a integridade e outra que não confere.

## Requisitos funcionais

### RF-01 — Mostrar o resultado e o menu a cada volta

- **Given** o programa está aberto
  **When** o menu vai ser mostrado
  **Then** a tela é limpa (`cls` no Windows, `clear` no Linux e no macOS) e mostra, nesta ordem, o
  título, o resultado da ação anterior, quando houver, e o menu numerado (Nível 1: texto puro,
  Nível 2: Base64, Nível 3: senha mestra fraca, Nível 4: Argon2id, Nível 4: adulteração e Sair).

### RF-02 — Validar a escolha do menu

- **Given** o menu está na tela
  **When** o usuário digita um número de 1 a 6
  **Then** o programa segue para a opção correspondente.
- **Given** o menu está na tela
  **When** o usuário digita outra coisa (nada, `0`, `9` ou `abc`)
  **Then** o menu volta com uma mensagem de opção inválida, sem stack trace.

### RF-03 — Encerrar cada nível com o defeito e a correção

- **Given** o resultado de um dos níveis está na tela
  **When** o usuário o lê até o fim
  **Then** a última parte diz, em uma ou duas linhas, o que falhou naquele nível e o que o nível
  seguinte troca para impedir; no resultado da adulteração, diz que o AES-GCM é a cifra que os
  níveis 3 e 4 usam e que o que a criptografia não resolve está no README.

### RF-04 — Nível 1: ler o cofre em texto puro

- **Given** o usuário escolheu o Nível 1
  **When** o programa guarda as contas em texto puro
  **Then** o resultado mostra o arquivo como quem o copiou o veria: as quatro contas, com conta,
  usuário e senha legíveis, sem que nenhuma senha tenha sido pedida.

### RF-05 — Nível 2: desfazer o Base64

- **Given** o usuário escolheu o Nível 2
  **When** o programa guarda as contas em Base64
  **Then** o resultado mostra o arquivo em Base64, ilegível à primeira vista.
- **Given** o arquivo em Base64
  **When** o atacante o decodifica
  **Then** o resultado mostra as quatro contas legíveis, diz que nenhuma senha nem chave foi
  usada e mostra o tempo da decodificação, medido.

### RF-06 — Nível 3: atacar a senha mestra fraca

- **Given** o usuário escolheu o Nível 3
  **When** o programa guarda as contas com AES-GCM e a chave derivada da senha mestra fraca pelo
  PBKDF2-SHA-256 com 1.000 iterações, com sal e IV sorteados
  **Then** o resultado mostra o começo do arquivo cifrado, ilegível, e diz que a senha mestra não
  está nele.
- **Given** o cofre cifrado e a lista fixa de palpites
  **When** o ataque de dicionário roda
  **Then** o resultado mostra a conta do tamanho da lista (palavras × finais = palpites), a senha
  mestra descoberta, o número do palpite que abriu o cofre, o tempo do ataque, medido, e as
  quatro contas abertas.

### RF-07 — Nível 4: atacar o Argon2id

- **Given** o usuário escolheu o Nível 4: Argon2id
  **When** o programa guarda as contas com AES-GCM e a chave derivada pelo Argon2id (19 MiB de
  memória, 2 passadas, 1 via), com a mesma senha mestra fraca do nível 3
  **Then** o ataque roda com a mesma lista do nível 3, palpite a palpite, até abrir o cofre, com um
  contador na tela que mostra o palpite atual e o total.
- **Given** o cofre de senha fraca aberto
  **When** o resultado é mostrado
  **Then** ele traz o número do palpite que abriu, o tempo do ataque, medido, e o tempo de um
  palpite com o PBKDF2 de 1.000 iterações e com o Argon2id, medidos nesta volta, com quantas vezes
  o segundo é mais lento e a memória que cada palpite do Argon2id ocupa.
- **Given** um segundo cofre, com o mesmo Argon2id e uma senha mestra de cinco palavras sorteadas
  **When** o programa o ataca
  **Then** ele mede o tempo de alguns palpites, estima o tempo da lista inteira com a conta à
  vista (palpites × tempo medido por palpite) e diz que nenhum palpite da lista abre esse cofre.

### RF-08 — Nível 4: adulterar o arquivo cifrado

- **Given** o usuário escolheu o Nível 4: adulteração
  **When** o programa cifra as contas com AES-CTR e com AES-GCM, com a mesma chave
  **Then** o resultado mostra que as duas cifras abrem o arquivo intacto.
- **Given** um byte fixo trocado no arquivo, na posição da senha do banco
  **When** o arquivo do AES-CTR é aberto com a chave certa
  **Then** ele abre sem aviso e mostra a senha do banco diferente da guardada, em destaque.
- **Given** o mesmo byte trocado no arquivo do AES-GCM
  **When** o arquivo é aberto com a chave certa
  **Then** ele não abre, e o resultado diz quantos bytes mudaram e que a etiqueta de autenticação
  não bateu, sem stack trace.

### RF-09 — Sair pelo menu

- **Given** o menu está na tela
  **When** o usuário escolhe Sair
  **Then** o programa se despede com uma linha e termina.

## Requisitos não funcionais

### RNF-01 — Uma dependência, de biblioteca consolidada

O programa tem uma única dependência de execução, o pacote `cryptography`, que traz o AES-GCM, o
AES-CTR e o Argon2id, ausentes da biblioteca padrão. O PBKDF2 vem do `hashlib`, o Base64 do
`base64` e os bytes sorteados do `os` ou do `secrets`. As ferramentas de desenvolvimento (ruff,
mypy, pytest) ficam no grupo `dev` do `pyproject.toml`, gerenciado pelo `uv`.

### RNF-02 — Portabilidade

O mesmo `main.py` funciona, sem alteração, nos terminais do Windows, do Linux e do macOS. Os
atalhos `.bat` e `.sh` rodam o programa com o `uv`; sem ele, terminam com uma mensagem que diz
como instalá-lo, em vez de cair no Python do sistema, que não teria o `cryptography`.

### RNF-03 — Feedback nunca deixa o usuário travado

Nenhuma entrada do teclado no menu, de qualquer tamanho e com qualquer caractere, lança exceção não
tratada: o programa sempre mostra o resultado ou explica o erro e volta ao menu. A recusa do
AES-GCM no RF-08 é um resultado, não um erro do programa.

### RNF-04 — Sair com Ctrl+C sem stack trace

- **Given** o programa está esperando a escolha do menu ou rodando um ataque
  **When** o usuário aperta Ctrl+C (ou o terminal fecha a entrada, como no Ctrl+D do Linux)
  **Then** o programa se despede com uma linha e termina, sem stack trace.

### RNF-05 — Saída não crasha por codificação

A impressão no terminal, inclusive das letras acentuadas e dos emojis das mensagens, não lança
`UnicodeEncodeError`, nem quando a saída padrão não está presa a um console UTF-8 (saída
redirecionada para arquivo, pipe ou executor de CI).

### RNF-06 — Testável sem teclado real nem espera real

A leitura do teclado entra nas funções do programa por parâmetro, para a suíte de testes ser
determinística: o teste escolhe as entradas, sem `monkeypatch` em `input`. As funções que guardam,
abrem, atacam e montam os textos dos resultados são puras: recebem os valores e devolvem o
resultado, sem ler o teclado nem imprimir. O relógio e o que torna o ataque ao Argon2id demorado
entram por parâmetro, para a suíte conferir os ataques sem esperar o tempo real deles.

### RNF-07 — Nada sai do computador

O programa não grava nem lê arquivo, não usa rede, não recebe nada pela linha de comando, não pede
senha e não guarda os cofres entre uma volta do menu e outra. O "arquivo" de cada nível existe só
na memória, enquanto o resultado é montado.

### RNF-08 — Criptografia só de biblioteca, com os parâmetros à vista

Nenhum algoritmo de codificação, cifra ou derivação de chave é escrito no projeto: o programa só
chama o `cryptography`, o `hashlib` e o `base64`. Os parâmetros ficam em constantes nomeadas no
`main.py`: PBKDF2-SHA-256 com 1.000 iterações; Argon2id com 19.456 KiB (19 MiB) de memória, 2
passadas, 1 via e chave de 32 bytes; IV de 12 bytes sorteado a cada cifragem.

### RNF-09 — Tempo medido ou com a conta à vista

Todo tempo que o programa mostra é medido no computador de quem roda, na mesma volta do menu. A
única estimativa, a do cofre de senha forte no RF-07, mostra a conta que a produz (palpites ×
tempo medido por palpite). Nenhum tempo é escrito fixo no código.

### RNF-10 — Dados inventados

As contas, os usuários, as senhas e as senhas mestras são inventados e fixos no `main.py`, com
endereços de e-mail no domínio reservado para exemplos. Nenhum dado de pessoa real entra no
programa, nos testes nem na documentação.

### RNF-11 — Projeto pronto para estudo

Quem abre o projeto o encontra documentado e conferido: o `README.md` e o `README.en.md`, com as
mesmas seções e abertos por uma animação de uma sessão no terminal, que fica parada na última tela
para quem pede movimento reduzido, com o aviso de que o programa não é um gerenciador de senhas e
uma seção sobre o que a criptografia não resolve (computador infectado, página falsa e senha
esquecida), com o link para o nível 5 do Cofre de Vidro; o `CLAUDE.md`, com os comandos e a
arquitetura; o `docs/stack.md`, com o mapa da stack; e o `LICENSE`. O `CONTRIBUTING.md`, o
`CODE_OF_CONDUCT.md` e o `SECURITY.md` são os da raiz do repositório, que valem para todos os
mini-projetos, e as regras de contribuição próprias deste projeto ficam na seção de dúvidas e
sugestões do README. O portão de qualidade (ruff, mypy strict e pytest) roda no CI, junto da
conferência de impessoalidade da raiz, e o Dependabot propõe as atualizações da dependência de
execução e das ferramentas de desenvolvimento.

## Perguntas em aberto / decisões resolvidas

Nenhuma pergunta em aberto. Decisões tomadas na revisão dos requisitos:

1. **O `cryptography` é a única dependência de execução,** uma exceção à regra de Python puro dos
   outros mini-projetos: o AES-GCM, o AES-CTR e o Argon2id não existem na biblioteca padrão, e só
   com ela o programa pararia no nível 2. É a biblioteca de criptografia mais usada em Python,
   mantida pela Python Cryptographic Authority.
2. **Os atalhos não caem no Python do sistema quando falta o `uv`:** o Python do sistema não tem o
   `cryptography`, e o erro de importação confundiria quem está começando. A mensagem diz como
   instalar o `uv`, que instala a dependência sozinho.
3. **Um `main.py` com menu, não um arquivo por nível:** cada nível é um grupo de funções no mesmo
   arquivo, lido de cima para baixo, como nos outros mini-projetos. As funções do nível seguinte
   trocam uma peça das do anterior, e essa troca é o que o README aponta.
4. **O cofre fica na memória, sem gravar arquivo:** o resultado mostra os bytes como estariam no
   disco. Gravar deixaria senhas, mesmo inventadas, espalhadas pela pasta, e quebraria a regra do
   grupo de segurança de não gravar nem ler arquivo.
5. **As contas e as senhas mestras são fixas no código, e o programa nunca pede senha:** quem
   digitasse a senha mestra de verdade num programa de estudo a deixaria no terminal. As contas
   inventadas são de duas pessoas, uma de senha mestra fraca (uma palavra comum com final
   numérico) e outra de senha mestra forte (cinco palavras sorteadas); os valores ficam no design.
6. **O nível 5 fica no README, não no programa:** computador infectado, página falsa e senha
   esquecida são o que a criptografia não resolve, e quase nada deles se constrói no terminal.
7. **Seis opções no menu, com o nível 4 em duas:** o ataque ao Argon2id e a adulteração são lições
   diferentes, e juntas passariam do tamanho de uma tela.
8. **A lista de palpites é fixa: 100 palavras comuns, cada uma sozinha e com os finais `1`,
   `123`, `12` e `1234`, 500 palpites ao todo,** a mesma do Cofre de Vidro, em que a senha mestra
   fraca cai no mesmo palpite. As palavras ficam no design.
9. **O cofre de senha fraca do nível 4 é atacado de verdade; o de senha forte, por estimativa:** o
   que cai, cai diante de quem roda, e o tempo do palpite que abriu é real. Rodar a lista inteira
   contra o cofre que resiste levaria perto de meio minuto para mostrar só que nada abriu; medir
   alguns palpites e mostrar a conta ensina o mesmo.
10. **A adulteração troca um byte fixo, na posição da senha do banco:** o resultado sai sempre
    igual e mostra o ponto da cifra sem integridade, que é deixar trocar um caractere escolhido
    sem que ninguém perceba. A posição exata fica no design.
11. **O resultado aparece acima do menu, depois de limpar a tela,** sem pausa de "aperte Enter",
    como nos outros mini-projetos.
12. **Nada entra pela linha de comando,** como no resto do grupo de segurança.

## Testes

### RF-04, RF-05 — Níveis 1 e 2

`tests/test_main.py` confere que o arquivo do nível 1 traz as quatro contas legíveis, que o do
nível 2 não traz nenhuma senha legível e que a decodificação devolve as quatro contas sem chave.

### RF-06 — Nível 3

A suíte confere que o arquivo cifrado não contém nenhuma senha nem a senha mestra, que dois
cofres guardados em seguida têm sal e IV diferentes, que a lista tem 500 palpites com a conta
certa, que o ataque abre o cofre no palpite da senha mestra fraca e devolve as quatro contas e que
uma senha fora da lista não abre o cofre.

### RF-07 — Nível 4: Argon2id

A suíte confere que o cofre do Argon2id abre com a senha mestra certa e com os parâmetros do
RNF-08, que o ataque o abre no mesmo palpite do nível 3, que o contador recebe cada palpite, que
o cofre de senha forte não abre com nenhum palpite da lista e que a estimativa é o número de
palpites vezes o tempo medido, com o relógio entrando por parâmetro (RNF-06).

### RF-08 — Adulteração

A suíte confere que as duas cifras abrem o arquivo intacto, que o AES-CTR abre o arquivo
adulterado com a senha do banco trocada e as outras contas iguais, e que o AES-GCM recusa o mesmo
arquivo adulterado com a chave certa.

### RF-01, RF-02, RF-03, RF-09 — Menu e resultados

A suíte cobre a escolha válida e as inválidas do menu, a ordem da tela (título, resultado e menu),
a saída pelo menu e que cada resultado termina com o defeito e a correção. As entradas são
simuladas por sequências passadas por parâmetro (RNF-06).

### RNF-04, RNF-05 — Saída do programa

Um teste confere que Ctrl+C (`KeyboardInterrupt`) e o fim da entrada (`EOFError`) encerram o
programa sem stack trace, no menu e durante um ataque. A codificação da saída é conferida rodando
o programa com a saída redirecionada.

### RNF-07, RNF-08 — Nada sai do computador e criptografia de biblioteca

Um teste lê o `main.py` e confere que ele só importa os módulos previstos no design, nenhum de
rede, que não abre arquivo, que não lê `sys.argv` e que não chama `input` fora do leitor do menu.
Outro confere as constantes dos parâmetros contra os valores do RNF-08.

### RNF-10 — Dados inventados

A suíte confere que todo e-mail das contas usa o domínio reservado para exemplos.

### RF-01 — Limpeza de tela

A limpeza em si não tem teste automatizado direto: `limpar_tela()` chama `os.system`, um efeito de
terminal, e não devolve nada. Fica coberta pela verificação manual ao rodar o programa e é
substituída nos testes dos outros requisitos.

### RNF-11 — Projeto conferido

`tests/test_readme_en.py` confere que o `README.en.md` acompanha a estrutura do `README.md`
(títulos, tabelas, blocos de código e links). A conferência de impessoalidade é a da raiz
(`.github/scripts/conferir_impessoalidade.py`), que o CI roda a cada pull request. A animação é
conferida à mão, antes de cada pull request.
