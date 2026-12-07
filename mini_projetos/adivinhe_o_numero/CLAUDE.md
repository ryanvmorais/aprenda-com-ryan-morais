# CLAUDE.md

Este arquivo orienta o Claude Code (claude.ai/code) ao trabalhar neste
repositório.

## Visão geral do projeto

Jogo Adivinhe o Número em Python, via terminal — material de estudo para
prática do sorteio com `random`, do laço `while` e da validação da entrada com
`int()` dentro de `try`/`except`. Um único arquivo (`main.py`), sem dependência
de runtime (só a biblioteca padrão). Projeto educacional, público no GitHub.

## Comandos comuns

```bash
# Sincronizar o ambiente (.venv) a partir do uv.lock
uv sync

# Rodar o jogo
uv run main.py

# Rodar a suíte de testes
uv run pytest

# Rodar um teste específico
uv run pytest tests/test_main.py::test_ler_palpite_aceita_inteiro_na_faixa -v

# Lint, formatação e tipos (nesta ordem)
uv run ruff check .          # lint (substitui flake8 + isort)
uv run ruff check --fix .    # corrige automaticamente o que for seguro
uv run ruff format .          # formatação
uv run mypy                  # tipos (arquivos em [tool.mypy] files)

# Gerenciar dependências de desenvolvimento (não há dependências de runtime)
uv add --dev <pacote>
uv remove --dev <pacote>
uv lock --upgrade-package <pacote>
```

## Arquitetura

O programa inteiro está em `main.py`: as funções do jogo e o `main()`, ponto de
entrada. A suíte fica em `tests/test_main.py`, e o `tests/test_readme_en.py`
confere que o `README.en.md` segue as seções do `README.md`, na mesma ordem. Os
atalhos `iniciar_jogo.bat` (Windows) e `iniciar_jogo.sh` (Linux e macOS) rodam
`uv run main.py` (sem o uv, caem no Python do sistema); a animação do topo do
README fica em `assets/`. O `uv.lock` trava o grupo de desenvolvimento e nunca
se edita à mão.

O que vale para o repositório inteiro fica na raiz, não aqui: o `.gitattributes`
(LF em tudo e CRLF nos `.bat`), o `CONTRIBUTING.md`, o `CODE_OF_CONDUCT.md`, o
`SECURITY.md` e o `.github/` (CI, CodeQL, pip-audit, Dependabot, templates e o
`scripts/conferir_impessoalidade.py`).

### Funções (em `main.py`)

Sem classe: o estado da sessão (o dicionário de recordes) vive em `main()`.
Os níveis ficam na constante `NIVEIS` (`dict[str, Nivel]`, com a tecla do menu
como chave; `Nivel` é uma `NamedTuple` com faixa e limite). Uma função por
responsabilidade — `limpar_tela`, `escolher_nivel`, `ler_palpite` (`int()` em
`try`/`except` e conferência da faixa), `jogar_partida` (sorteio e laço
`while`), `atualizar_recorde`, `exibir_recordes` e `perguntar_jogar_de_novo`.
`main()` orquestra as partidas e trata `KeyboardInterrupt`/`EOFError` num só
lugar. O teclado (`ler`, tipo `Leitor`) e o sorteio (`sortear`, tipo
`Sorteador`) entram por parâmetro, com `input` e `random.randint` como padrão:
os testes passam versões falsas em vez de `monkeypatch`. Detalhamento completo
(RF-NN, ADRs) em
[`specs/001-adivinhe-o-numero/`](specs/001-adivinhe-o-numero/requirements.md).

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
roda exatamente essa sequência (Python 3.12, o piso, 3.14 e 3.15) em todo push
na `main` e em todo PR: um check verde no PR significa o mesmo que um clone
limpo passando.

Sem hooks de `.claude/` neste projeto (repositório pequeno demais para
justificar automação por evento); rode o portão manualmente antes de
commitar.

## Spec-driven development

Specs em `specs/NNN-nome/` (`requirements.md` → `design.md` → `tasks.md`),
com aprovação de cada fase antes da seguinte. A spec `001-adivinhe-o-numero`
foi escrita **antes do código** (concepção), no formato da spec
`001-jogo-pedra-papel-tesoura` do `pedra_papel_tesoura` — ver
[`specs/README.md`](specs/README.md).

Antes de abrir o PR, atualize o `README.md` (e o `README.en.md`) e a spec se o
comportamento ou a documentação mudou, e rode o portão de qualidade.

## Gestão de dependências (uv)

O projeto **não tem dependência de runtime** — só a biblioteca padrão do
Python. O `uv` gerencia apenas o grupo `dev` (`ruff`, `mypy`,
`pytest`), travado em `uv.lock`. Commite `pyproject.toml` **e** `uv.lock`
juntos; nunca edite o lock à mão.

> **Cuidado:** `iniciar_jogo.bat`/`.sh` preferem `uv run main.py`, mas caem
> para `python`/`python3 main.py` puro se o `uv` não estiver instalado — é
> assim que alguém sem `uv` (o público educacional do README) ainda consegue
> rodar o jogo.
