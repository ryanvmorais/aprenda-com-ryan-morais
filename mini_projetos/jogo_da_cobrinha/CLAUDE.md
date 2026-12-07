# CLAUDE.md

Este arquivo orienta o Claude Code (claude.ai/code) ao trabalhar neste
repositório.

## Visão geral do projeto

Jogo da Cobrinha (Snake) em Python, via terminal com `curses` — material
de estudo para prática de lógica de movimento, manipulação de listas
dinâmicas e coordenadas. Um único arquivo (`main.py`), com uma dependência
de runtime condicional (`windows-curses`, só no Windows). Projeto
educacional, público no GitHub.

## Comandos comuns

```bash
# Sincronizar o ambiente (.venv) a partir do uv.lock
uv sync

# Rodar o jogo
uv run main.py

# Rodar a suíte de testes
uv run pytest

# Rodar um teste específico
uv run pytest tests/test_main.py::test_verificar_colisoes_sem_colisao -v

# Lint, formatação e tipos (nesta ordem)
uv run ruff check .          # lint (substitui flake8 + isort)
uv run ruff check --fix .    # corrige automaticamente o que for seguro
uv run ruff format .          # formatação
uv run mypy                  # tipos (arquivos em [tool.mypy] files)

# Gerenciar dependências
uv add <pacote>               # runtime
uv add --dev <pacote>         # ferramenta de desenvolvimento
uv remove <pacote>
uv lock --upgrade-package <pacote>
```

## Arquitetura

O programa inteiro está em `main.py`: todas as funções do jogo e o
`ciclo_do_jogo`, ponto de entrada. A suíte fica em `tests/test_main.py`, e o
`tests/test_readme_en.py` confere que o `README.en.md` segue as seções do
`README.md`, na mesma ordem. Os atalhos `iniciar_jogo.bat` (Windows) e
`iniciar_jogo.sh` (Linux e macOS) rodam `uv run main.py` (sem o uv, caem no
Python do sistema); a animação do topo do README fica em `assets/`. O `uv.lock`
trava o grupo de desenvolvimento e nunca se edita à mão. A única dependência de
runtime é o `windows-curses`, só no Windows. O `.python-version` fixa o Python
3.14 no uv, porque o `windows-curses` não tem wheel para o 3.15, e o
`.gitignore` do projeto só abre a exceção para versioná-lo. Os testes usam a
`_FakeJanela`, uma `curses.window` falsa.

O que vale para o repositório inteiro fica na raiz, não aqui: o `.gitattributes`
(LF em tudo e CRLF nos `.bat`), o `CONTRIBUTING.md`, o `CODE_OF_CONDUCT.md`, o
`SECURITY.md` e o `.github/` (CI, CodeQL, pip-audit, Dependabot, templates e o
`scripts/conferir_impessoalidade.py`).

### `main.py`

Sem classe — o estado da partida (cobra, fruta, direção, pontuação) vive
em variáveis locais de `ciclo_do_jogo`, chamada por `curses.wrapper`
(restaura o terminal mesmo se o código quebrar). Cada responsabilidade é
uma função que recebe a `curses.window` como parâmetro: desenho
(`desenhar_tela`, `desenhar_ator`, `desenhar_cobra`), movimento
(`gerar_nova_fruta`, `obter_nova_direcao`, `direcao_e_oposta`,
`mover_cobra`) e fim de jogo (`verificar_colisoes`, `finalizar_jogo`).
Detalhamento completo (RF-NN, ADRs) em
[`specs/001-jogo-da-cobrinha/`](specs/001-jogo-da-cobrinha/requirements.md).

## Convenções

- **Idioma do código:** português — projeto educacional em português do Brasil.
  Exceções: keywords da linguagem, termos técnicos universais (`int`, `str`,
  `bool`).
- **Estilo de código:** docstrings em português nas funções, classes e módulos
  públicos, type hints completos (`mypy` em modo `strict`), comentários que
  explicam o *porquê* e não o *quê*, linhas de até 88
  caracteres (`ruff format`).
- **README bilíngue:** o português fica em `README.md` e o inglês em
  `README.en.md`, com as mesmas seções na mesma ordem. Mudou um, muda o outro
  no mesmo PR; o `tests/test_readme_en.py` pega o desalinhamento de estrutura.

## Qualidade e automação

Sequência do portão, sempre nesta ordem: `ruff check .` →
`ruff format --check .` → `mypy` → `pytest`. O `../../.github/workflows/ci.yml`
roda exatamente essa sequência (Python 3.12, o piso, 3.14 e 3.15,
`ubuntu-26.04`) em todo push na `main` e em todo PR: um check verde no PR
significa o mesmo que um clone limpo passando.

Sem hooks de `.claude/` neste projeto (repositório pequeno demais para
justificar automação por evento); rode o portão manualmente antes de
commitar.

> **Cuidado:** o jogo abre uma janela `curses` de verdade — não tem como
> rodar `uv run main.py` de ponta a ponta num terminal não interativo (CI,
> pipe, um agente automatizado). A suíte cobre cada peça isolada e o
> `ciclo_do_jogo` inteiro contra a `_FakeJanela` (com `curses.curs_set`
> trocado por um registro e um teto de leituras de tecla, para a partida
> sem fim falhar em vez de travar); só o `curses.wrapper` fica de fora.
> Qualquer mudança visual merece um teste manual, rodando `uv run main.py`
> num terminal de verdade.

## Spec-driven development

Specs em `specs/NNN-nome/` (`requirements.md` → `design.md` → `tasks.md`),
com aprovação de cada fase antes da seguinte. A spec `001-jogo-da-cobrinha` foi escrita
por **engenharia reversa** (o jogo já estava pronto) e é o padrão-ouro de
formato para as próximas specs deste projeto — ver
[`specs/README.md`](specs/README.md).

Antes de abrir o PR, atualize o `README.md` (e o `README.en.md`) e a spec se o
comportamento ou a documentação mudou, e rode o portão de qualidade.

## Gestão de dependências (uv)

O projeto tem uma dependência de runtime condicional:
`windows-curses; sys_platform == 'win32'` (supre o módulo `curses`, que
não existe na stdlib do Windows). O `uv` resolve o marcador de plataforma
sozinho: instala só onde faz sentido. O grupo `dev` (`ruff`,
`mypy`, `pytest`) é travado junto no `uv.lock`. Commite `pyproject.toml`
**e** `uv.lock` juntos; nunca edite o lock à mão.

> **Cuidado:** o `.python-version` fixa o Python **3.14** porque o
> `windows-curses` 2.4.2 só publica wheels para o 3.12, o 3.13 e o 3.14.
> Sem ele, o `uv` no Windows escolhe o Python mais novo instalado (3.15) e o
> `uv sync` falha sem wheel compatível. O arquivo é versionado só neste
> mini-projeto (o `.gitignore` reverte o da raiz com `!.python-version`). A
> CI não é afetada: o `setup-uv` recebe a versão da matriz e define
> `UV_PYTHON`, que tem precedência sobre o `.python-version`.

> **Cuidado:** `iniciar_jogo.bat`/`.sh` preferem `uv run main.py`, mas
> caem para `python`/`python3 main.py` puro se o `uv` não estiver
> instalado. Nesse fallback, quem estiver no Windows sem `uv` precisa
> instalar o `windows-curses` manualmente (`pip install windows-curses`)
> — é assim que alguém sem `uv` (o público educacional do README) ainda
> consegue rodar o jogo.
