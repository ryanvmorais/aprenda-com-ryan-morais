# A stack, e por quê

Cada tecnologia que sustenta o Cofre de Senhas: o que faz, por que foi
escolhida contra a alternativa, e os conceitos que valem a pena estudar
primeiro se forem novos para você.

Não é exaustivo — o grafo completo de versões está travado no `uv.lock`. Este
doc é o mapa: a *forma* do projeto e o raciocínio por trás de cada peça.

O projeto é um único programa: um script de terminal com uma dependência de
runtime, o `cryptography`, e um grupo de ferramentas de qualidade por fora.
Nada sobrevive entre uma execução e outra: o programa não pede senha, não lê
nem grava arquivo e não usa rede. O "arquivo" de cada nível existe só na
memória, enquanto o resultado é montado, e as contas e as senhas mestras são
inventadas e fixas no `main.py`.

```text
main.py  ──►  biblioteca padrão do Python (base64, hashlib, os, sys, time,
              collections.abc, typing)
         ──►  cryptography (AES-GCM, AES-CTR, Argon2id) ──► OpenSSL
```

---

## Linguagem e empacotamento

### Python 3.12+

A linguagem do projeto. 3.12 é o piso (`requires-python`): já tem a sintaxe
moderna de tipos (`X | None`, `list[Conta]`) e a instrução `type` (PEP 695),
usada nos apelidos `Leitor`, `Relogio`, `Derivar` e `Avisar`.

**Por que este:** o projeto é didático (um arquivo em três formas, uma lista de
palpites, um laço de ataque) — qualquer linguagem serviria, mas Python traz na
biblioteca padrão o Base64 (`base64`), o PBKDF2 (`hashlib.pbkdf2_hmac`), os
bytes sorteados (`os.urandom`) e o relógio de alta precisão
(`time.perf_counter`), e o tipo `bytes` mostra o arquivo como ele é, com o
`hex` pronto para exibi-lo.

**Estudar:** `str.encode` e `bytes.decode` (UTF-8), o tipo `bytes` e o
`bytearray`, fatiamento de bytes (`arquivo[:16]`), `bytes.hex(" ")`, o operador
`^` (XOR) e o `ord`, list comprehension com dois `for`, `enumerate(...,
start=1)`, `typing.NamedTuple`, `try`/`except` com uma exceção específica,
funções como parâmetro (`Callable`) e `lambda`, a instrução `type`, f-strings
com casas decimais (`{segundos:.1f}`), `print(..., end="", flush=True)` e o
`\r`, `if __name__ == "__main__"`.

**Docs:** [documentação do Python](https://docs.python.org/3/)

### uv

O gerenciador de pacotes e ambientes virtuais do Python (da Astral, o time do
Ruff). Substitui `pip` + `venv` manual. `uv sync` instala o `cryptography` e o
grupo de desenvolvimento a partir do `uv.lock`; `uv run <comando>` executa
dentro do ambiente sem precisar ativá-lo.

**Por que este:** o programa precisa do `cryptography`, e quem está começando
não deveria ter de criar e ativar um ambiente virtual antes de rodá-lo: o
`uv run main.py` faz tudo na primeira execução. O `uv` usa o `pyproject.toml`
padrão (PEP 621), gera um lockfile real (`uv.lock`) e, com o `exclude-newer`,
ignora versões publicadas há menos de 7 dias. Por isso os atalhos rodam só
pelo `uv`, sem cair no Python do sistema, que não tem o `cryptography`.

**Estudar:** `uv sync`, `uv run <comando>`, `uv add <pacote>` e
`uv add --dev <pacote>`, `uv lock`, a diferença entre
`[project.dependencies]` (runtime, só o `cryptography`) e
`[dependency-groups] dev` (ferramentas), o `exclude-newer` em `[tool.uv]`.

**Docs:** [documentação do uv](https://docs.astral.sh/uv/)

---

## Criptografia

### cryptography

A biblioteca de criptografia mais usada em Python, mantida pela Python
Cryptographic Authority (PyCA). O projeto usa quatro peças dela: o `AESGCM`
(a cifra autenticada dos níveis 3 e 4), o `Cipher` com `AES` e `CTR` (a cifra
sem etiqueta da adulteração), o `Argon2id` (a derivação de chave do nível 4) e
a exceção `InvalidTag` (o AES-GCM recusando a chave ou o arquivo).

**Por que este:** o AES-GCM, o AES-CTR e o Argon2id não existem na biblioteca
padrão, e sem eles o programa pararia no nível 2. Escrever um algoritmo de
criptografia à mão é o erro que o projeto ensina a evitar: o `main.py` só
chama a biblioteca, e os parâmetros ficam em constantes à vista (RNF-08). As
wheels do `cryptography` já trazem o OpenSSL compilado, então o `uv` o instala
sem compilador no Windows, no Linux e no macOS.

**Estudar:** a diferença entre codificar, cifrar e derivar uma chave; o
`AESGCM(chave).encrypt(iv, dados, None)` e o `decrypt`; o que são o IV e a
etiqueta de autenticação (AEAD); o `Cipher(AES(chave), CTR(nonce))` com o
`encryptor()` e o `decryptor()`; os parâmetros do `Argon2id` (`memory_cost`,
`iterations`, `lanes`) e por que um objeto deriva uma chave só; o módulo
`hazmat` e por que ele tem esse nome.

**Docs:** [documentação do cryptography](https://cryptography.io/)

### hashlib e base64 (biblioteca padrão)

O `hashlib.pbkdf2_hmac` deriva a chave do nível 3 (PBKDF2 com SHA-256), e o
`base64.b64encode` e o `b64decode` fazem o nível 2.

**Por que este:** os dois estão na biblioteca padrão e fazem exatamente o que
o nível pede; o PBKDF2 do `hashlib` é o mesmo algoritmo que o `cryptography`
oferece, sem um `import` a mais. O número baixo de iterações (1.000) é o
defeito do nível 3, de propósito.

**Estudar:** `hashlib.pbkdf2_hmac` (algoritmo, senha, sal, iterações,
tamanho), o que é um sal, o alfabeto do Base64 e por que ele aumenta o
tamanho em um terço.

**Docs:** [documentação do hashlib](https://docs.python.org/3/library/hashlib.html)
e [do base64](https://docs.python.org/3/library/base64.html)

---

## Ferramentas de qualidade

### Ruff

O linter e o formatador: substitui Flake8 + isort + pyupgrade + Black num
binário só, quase instantâneo. Como linter, verifica erros óbvios (`F`),
estilo `pycodestyle` (`E`/`W`), ordena imports (`I`) e sugere sintaxe moderna
(`UP`). Como formatador, reescreve o arquivo no estilo canônico; ninguém
revisa espaçamento em code review.

**Por que este:** é um dos linters Python mais usados hoje; um só comando
(`ruff check .`) substitui o que antes precisava de 3-4 ferramentas separadas.
O formatador vem na mesma ferramenta: uma configuração só no
`pyproject.toml`, uma dependência a menos para atualizar e um portão mais
rápido.

**Estudar:** `uv run ruff check .`, `uv run ruff check --fix .` (corrige o que
for seguro), a tabela `select` no `pyproject.toml` (cada letra é uma família
de regra), `uv run ruff format .` (reformata) e `uv run ruff format --check .`
(só confere, usado no CI).

**Docs:** [documentação do Ruff](https://docs.astral.sh/ruff/) e
[do formatador](https://docs.astral.sh/ruff/formatter/)

### Mypy

O verificador de tipos estáticos, em modo `strict`. Lê as anotações de tipo
(`-> bytes`, `list[Conta] | None`, `Callable[[str, bytes], bytes]`) e garante
que elas sejam consistentes antes mesmo de rodar o código. Aqui ele também
confere que toda derivação passada a `trancar`, `abrir` e `atacar` tem a forma
do `Derivar`, e que o `None` de um cofre que não abriu é tratado antes de usar
as contas.

**Por que este:** o projeto é pequeno, mas tipar tudo desde o início é uma boa
prática — evita o hábito de "só ligo o mypy quando o projeto crescer" (nunca
liga). Com `bytes` e `str` circulando lado a lado, o mypy pega a troca de um
pelo outro antes de o programa rodar.

**Estudar:** sintaxe `X | None` / `list[X]` (não `Optional`/`List`),
`collections.abc.Callable`, `typing.NamedTuple`, a diferença entre `bytes` e
`str` nos tipos, `-> None` explícito em função que não retorna nada,
`uv run mypy`.

**Docs:** [documentação do mypy](https://mypy.readthedocs.io/)

### pytest

O executor de testes. `tests/test_main.py` cobre a lógica do programa (as
contas que vão e voltam do texto, os arquivos de cada nível, as derivações com
os parâmetros do RNF-08, a etiqueta que recusa a chave errada, a lista de 500
palpites com a senha da Dora no 237, os ataques e a estimativa com um relógio
falso, a troca de um byte que o AES-CTR aceita e o AES-GCM recusa, os textos de
cada nível, a largura das linhas, o menu e a saída por Ctrl+C) sem depender de
um terminal real. `tests/test_readme_en.py` confere que o `README.en.md` segue
a estrutura do `README.md`.

**Por que este:** padrão de-facto de testes em Python. Como o teclado, o
relógio, a derivação e o contador entram por parâmetro, os testes passam
versões falsas, sem `monkeypatch` em `input` nem em `time`. Os ataques do
nível 4 rodam de verdade com um Argon2id de custo mínimo (uma fixture), para a
suíte não levar minutos. O único `monkeypatch` da suíte troca a limpeza de
tela, para os testes não chamarem `os.system`. Um teste com o módulo `ast` lê
o `main.py` e confere os `import` e a ausência de leitura e gravação de
arquivo.

**Estudar:** `@pytest.fixture` (inclusive `autouse=True`),
`@pytest.mark.parametrize`, um relógio falso que devolve os instantes de uma
lista, um leitor falso que devolve as respostas de uma lista, `capsys`
(capturar o que foi impresso no terminal), o módulo `ast` (ler código sem
executá-lo).

**Docs:** [documentação do pytest](https://docs.pytest.org/)

---

## Automação no GitHub

Tudo roda em `ubuntu-26.04` (rótulo fixo, nunca `ubuntu-latest`) e as Actions
ficam fixadas pelo SHA do commit, com a versão no comentário: uma tag pode ser
movida depois de publicada, o SHA não.

### GitHub Actions (CI)

Roda o mesmo portão que você roda local (`ruff` → `ruff format --check` → `mypy`
→ `pytest`) em todo push na `main` e em todo PR, numa matriz de Python 3.12 (o
piso), 3.14 e 3.15. Um check verde no PR significa o mesmo que um clone limpo
passando.

**Por que este:** o repositório já está no GitHub e o CI é grátis para repo
público; a matriz testa o piso de verdade, em vez de só declarar `>=3.12`, e
confere que o `cryptography` tem wheel para cada versão.

**Estudar:** `on:` (gatilhos), `strategy.matrix`, `permissions: contents: read`
(o mínimo necessário), fixar `uses:` por SHA.

**Docs:** [documentação do GitHub Actions](https://docs.github.com/actions)

### CodeQL

Análise estática de segurança (code scanning) do código Python, em push/PR na
`main` e uma vez por semana (domingo) para pegar consultas novas sem mudança no
repositório.

**Por que este:** é o scanner nativo do GitHub e grátis para repo público. Roda
como workflow do repositório, não como o "default setup", porque o default usa
um rótulo de runner que o repo não controla e seus runs não podem ser
re-executados.

**Estudar:** `github/codeql-action` (`init` + `analyze`), `build-mode: none`
(Python não precisa de build), a aba Security → Code scanning.

**Docs:** [documentação do CodeQL](https://codeql.github.com/docs/)

### Dependabot

Abre PRs de atualização de `uv` (o `cryptography` e as ferramentas) e de
`github-actions` aos domingos, um PR agrupado por ecossistema (minor e patch
juntos; major em PR próprio). Uma versão nova espera 7 dias (`cooldown`) antes
de virar PR.

**Por que este:** é integrado ao GitHub e entende o `uv.lock`. O cooldown evita
adotar uma release que quebrou no dia da publicação. Com uma dependência de
runtime que é de criptografia, um alerta de segurança do `cryptography` vira
PR sem esperar ninguém lembrar de olhar.

**Estudar:** `../../.github/dependabot.yml` (`groups`, `cooldown`,
`schedule`), e como revisar um PR de bump (changelog, CI verde).

**Docs:** [documentação do Dependabot](https://docs.github.com/code-security/dependabot)

### pip-audit (semanal)

Toda segunda, 09:00 de São Paulo, exporta o `uv.lock` e procura CVEs conhecidas
nas dependências travadas. Run vermelho = vulnerabilidade de severidade alta,
crítica ou desconhecida no lock (baixa e moderada saem no log).

**Por que este:** o CI só roda em PR e o Dependabot nem sempre abre PR de
correção; sem esta auditoria, uma CVE nova no `cryptography` passaria
despercebida até o PR seguinte. Roda via `uvx`, sem ser dependência do
projeto.

**Estudar:** `uv export` (lock → requirements), `uvx` (rodar ferramenta sem
instalar), `--no-deps` (auditar exatamente o conjunto travado).

**Docs:** [repositório do pip-audit](https://github.com/pypa/pip-audit)

---

## Peças menores

| Peça | Papel |
|---|---|
| `os.urandom` (stdlib) | sorteia o sal, o IV e o nonce na fonte de bytes aleatórios do sistema |
| `time.perf_counter` (stdlib) | o relógio padrão dos ataques e das medidas, com precisão de microssegundos |
| `typing.NamedTuple` (stdlib) | a `Conta` e o `Ataque`, tuplas com nome em cada campo |
| `collections.abc.Callable` (stdlib) | tipa o leitor, o relógio, a derivação e o contador que entram por parâmetro |
| `PALAVRAS` e `FINAIS` | a lista do atacante, 100 palavras e 5 finais, na ordem que põe a senha da Dora no palpite 237 |
| `os.system` (stdlib) | limpa o terminal (`cls` no Windows, `clear` no Unix/Mac) |
| `sys.stdout.reconfigure` (stdlib) | força UTF-8 na saída, evitando `UnicodeEncodeError` com stdout redirecionado no Windows (os emojis e os acentos das mensagens) |

---

## O que deliberadamente não está na stack

- **Um algoritmo de criptografia escrito à mão** — o AES, o GCM, o PBKDF2 e o
  Argon2id vêm de biblioteca (RNF-08); o projeto mostra como usá-los e por
  que os parâmetros importam, não como implementá-los.
- **O `pycryptodome` ou o `argon2-cffi`** — o `cryptography` sozinho traz as
  três peças que faltam na biblioteca padrão, com o OpenSSL nas wheels; duas
  bibliotecas fariam o mesmo com uma dependência a mais.
- **O bcrypt e o scrypt** — o nível 4 compara o PBKDF2 com o Argon2id, da
  família que venceu a Password Hashing Competition e a primeira recomendação
  da OWASP;
  um terceiro algoritmo não mudaria a lição.
- **Um arquivo de verdade no disco** — o cofre fica na memória, e o resultado
  mostra os bytes como estariam no disco; gravar deixaria senhas, mesmo
  inventadas, espalhadas pela pasta (RNF-07).
- **O `getpass` ou qualquer pedido de senha** — quem digitasse a sua senha
  mestra de verdade num programa de estudo a deixaria no terminal; as senhas
  são fixas no código.
- **Um framework de CLI (Typer/Click)** — o menu é numerado e lido com
  `input()`, e o programa não recebe nada pela linha de comando.
- **`subprocess`** — a limpeza de tela usa `os.system(comando)` com uma string
  fixa (`"cls"`/`"clear"`, nunca entrada do usuário); `subprocess.run(...,
  shell=True)` faria o mesmo com mais código e é o padrão que ferramentas de
  segurança sinalizam por hábito (mesmo sem risco real aqui).
