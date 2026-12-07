# A stack, e por quê

Cada tecnologia que sustenta o Jogo da Cobrinha: o que faz, por que foi
escolhida contra a alternativa, e os conceitos que valem a pena estudar
primeiro se forem novos para você.

Não é exaustivo — o grafo completo de versões (runtime + grupo de
desenvolvimento) está travado no `uv.lock`. Este doc é o mapa: a *forma* do
projeto e o raciocínio por trás de cada peça.

O projeto é um único programa: um jogo de terminal desenhado com `curses`,
com uma dependência de runtime real (`windows-curses`, só no Windows) e um
grupo de ferramentas de qualidade por fora.

```text
main.py  ──►  curses (stdlib no Linux/macOS; windows-curses no Windows)
         ──►  random, time, sys (biblioteca padrão)
```

---

## Linguagem e empacotamento

### Python 3.12+

A única linguagem do projeto. 3.12 é o piso (`requires-python`): já tem a
sintaxe moderna de tipos (`X | None`, `list[X]`) usada no código.

**Por que este:** o projeto é puramente didático (lógica de movimento,
listas dinâmicas, coordenadas) — qualquer linguagem serviria, mas Python
tem a sintaxe mais direta para quem está aprendendo esses conceitos por
trás de um jogo de terminal.

**Estudar:** `list.insert`/`list.pop`, type hints modernos (`int | None`,
`list[list[int]]`), `if __name__ == "__main__"`.

**Docs:** [documentação do Python](https://docs.python.org/3/)

### uv

O gerenciador de pacotes e ambientes virtuais do Python (da Astral, o time
do Ruff). Substitui `pip` + `venv` manual. `uv sync` instala a dependência
de runtime e o grupo de desenvolvimento a partir do `uv.lock`; `uv run
<comando>` executa dentro do ambiente sem precisar ativá-lo.

**Por que este:** o projeto tem uma dependência de runtime condicional por
plataforma (`windows-curses`) além das ferramentas de qualidade — `uv`
resolve o marcador `sys_platform` automaticamente, é uma ordem de magnitude
mais rápido que `pip`/`venv`, usa o `pyproject.toml` padrão (PEP 621) e
gera um lockfile real (`uv.lock`) — hoje o fluxo padrão em projetos Python novos.

**Estudar:** `uv sync`, `uv run <comando>`, `uv add <pacote>`, `uv lock`, a
sintaxe de marcador de ambiente (`; sys_platform == 'win32'`) no
`pyproject.toml`.

---

**Docs:** [documentação do uv](https://docs.astral.sh/uv/)

## Interface de terminal

### curses (stdlib) + windows-curses

`curses` é o módulo da biblioteca padrão para desenhar em terminais
(janelas, bordas, captura de tecla sem bloquear) — já vem pronto em
Linux/macOS. No Windows ele não existe na stdlib; `windows-curses` (um
pacote de terceiros que empacota o PDCurses) supre exatamente a mesma API,
por isso o `pyproject.toml` marca a dependência com `; sys_platform ==
'win32'` — em Linux/macOS ela nem é instalada.

**Por que estes:** é a forma clássica de fazer um jogo de terminal em tempo
real em Python sem framework de jogo — desenha caracteres em coordenadas
`(y, x)`, lê teclas com timeout (o "relógio" do jogo) e cobre os três
sistemas operacionais com o mesmo código.

**Estudar:** `curses.wrapper` (restaura o terminal mesmo se o código
quebrar), `janela.getmaxyx()`, `janela.addch(y, x, char)`,
`janela.timeout(ms)` + `janela.getch()` (captura de tecla não bloqueante),
as constantes `curses.KEY_*`.

---

**Docs:** [documentação do curses](https://docs.python.org/3/library/curses.html) e
[repositório do windows-curses](https://github.com/zephyrproject-rtos/windows-curses)

## Ferramentas de qualidade

### Ruff

O linter e o formatador: substitui Flake8 + isort + pyupgrade + Black num
binário só, quase instantâneo. Como linter, verifica erros óbvios (`F`),
estilo `pycodestyle` (`E`/`W`), ordena imports (`I`) e sugere sintaxe moderna
(`UP`). Como formatador, reescreve o arquivo no estilo canônico; ninguém
revisa espaçamento em code review.

**Por que este:** é um dos linters Python mais usados hoje; um só
comando (`ruff check .`) substitui o que antes precisava de 3-4 ferramentas
separadas. O formatador vem na mesma ferramenta: uma configuração só no
`pyproject.toml`, uma dependência a menos para atualizar e um portão mais
rápido.

**Estudar:** `uv run ruff check .`, `uv run ruff check --fix .` (corrige o que
for seguro), a tabela `select` no `pyproject.toml` (cada letra é uma família
de regra), `uv run ruff format .` (reformata) e `uv run ruff format --check .`
(só confere, usado no CI).

**Docs:** [documentação do Ruff](https://docs.astral.sh/ruff/) e
[do formatador](https://docs.astral.sh/ruff/formatter/)

### Mypy

O verificador de tipos estáticos, em modo `strict`. Lê as anotações de
tipo (`-> None`, `list[list[int]]`, `int | None`) e garante que elas sejam
consistentes antes mesmo de rodar o código.

**Por que este:** o projeto é pequeno, mas tipar tudo desde o início é uma boa
prática — evita o hábito de "só ligo o mypy quando o projeto crescer" (nunca
liga). `curses.window`, o tipo da janela, existe na stdlib e é anotável
normalmente.

**Estudar:** sintaxe `X | None` / `list[X]` (não `Optional`/`List`),
`-> None` explícito em função que não retorna nada, `uv run mypy`.

**Docs:** [documentação do mypy](https://mypy.readthedocs.io/)

### pytest

O executor de testes. `tests/test_main.py` cobre a lógica do jogo (regras
de movimento, colisão, direção oposta, sorteio de fruta) sem depender de
um terminal real, através de uma `curses.window` falsa
(`_FakeJanela`) que só registra chamadas.

**Por que este:** padrão de-facto de testes em Python; a fixture
`monkeypatch` (nativa do pytest) permite simular `input()`, `random.randint`
e `time.sleep` sem I/O real — essencial para testar um jogo de terminal em
tempo real sem esperar segundos de verdade nem abrir uma janela.

**Estudar:** `@pytest.fixture`, `@pytest.mark.parametrize` (testar as
quatro direções e os quatro lados da borda sem repetir código),
`monkeypatch.setattr` (substituir `input`/`random.randint`/`time.sleep`
durante o teste), `capsys` (capturar o que foi impresso no terminal antes
do curses assumir a tela).

---

**Docs:** [documentação do pytest](https://docs.pytest.org/)

## Automação (GitHub)

Nada disso entra no jogo: são os serviços do GitHub que conferem o
repositório sozinhos, sem ninguém precisar lembrar de rodar.

### GitHub Actions (CI)

O servidor que roda o portão de qualidade (`ruff` → `ruff format --check` →
`mypy` → `pytest`) em todo push na `main` e em todo PR, em três versões do
Python: 3.12 (o piso), 3.14 e 3.15. As Actions ficam fixadas pelo SHA do
commit, com a versão no comentário.

**Por que este:** o repositório já está no GitHub, então o CI não precisa de
conta nem serviço extra, e um check verde no PR significa o mesmo que um
clone limpo passando. O SHA no lugar da tag existe porque uma tag pode ser
movida depois de publicada e o SHA não.

**Estudar:** `../../.github/workflows/ci.yml`, `strategy.matrix`, `uses:` com SHA
fixo, `runs-on: ubuntu-26.04` (rótulo fixo, nunca `ubuntu-latest`).

**Docs:** [documentação do GitHub Actions](https://docs.github.com/actions)

### CodeQL

O code scanning do GitHub: lê o código Python procurando padrões de
vulnerabilidade. Roda em push/PR na `main` e uma vez por semana.

**Por que este:** está como workflow do repositório e não como o "default
setup" do GitHub, porque o runner fica fixo e um job travado pode ser
re-executado.

**Estudar:** `../../.github/workflows/codeql.yml`, a aba Security → Code scanning
do repositório.

**Docs:** [documentação do CodeQL](https://codeql.github.com/docs/)

### pip-audit

Confere o `uv.lock` contra a base de CVEs conhecidas toda segunda, às 09:00
(São Paulo), e também à mão (`workflow_dispatch`).

**Por que este:** o CI só roda em PR e o Dependabot nem sempre abre PR de
correção, então uma CVE publicada depois do último PR passaria despercebida.
Run vermelho = vulnerabilidade de severidade alta, crítica ou desconhecida no lock.

**Estudar:** `../../.github/workflows/pip-audit.yml`, `uv export` (gera a lista que
o `pip-audit` lê).

**Docs:** [repositório do pip-audit](https://github.com/pypa/pip-audit)

### Dependabot

Abre PRs de atualização das dependências (`uv`) e das Actions
(`github-actions`) aos domingos, com cooldown de 7 dias: não propõe uma
versão recém-publicada.

**Por que este:** mantém o lock e o CI em dia sem depender de lembrar; o
cooldown dá tempo para uma versão publicada com problema ser retirada antes
de chegar ao repositório.

**Estudar:** `../../.github/dependabot.yml`, `groups` (junta minor e patch do `uv`
num PR só), `cooldown`.

---

**Docs:** [documentação do Dependabot](https://docs.github.com/code-security/dependabot)

## Peças menores

| Peça | Papel |
|---|---|
| `random.randint` (stdlib) | sorteia a posição da fruta a cada rodada |
| `time.sleep` (stdlib) | pausa de 3s na tela de "Fim de Jogo" antes de fechar |
| `sys.stdout.reconfigure` (stdlib) | força UTF-8 na saída da seleção de dificuldade, evitando `UnicodeEncodeError` com stdout redirecionado no Windows |

---

## O que deliberadamente não está na stack

- **Um framework de jogo (Pygame, Arcade)** — o objetivo pedagógico é
  entender o game loop e a manipulação de coordenadas "na mão"; um
  framework esconderia exatamente o que o projeto ensina.
- **`colorama`/`rich`** — o jogo usa só os caracteres ASCII (`@`, `#`,
  `*`) e o `curses.A_REVERSE` nativo para o destaque final; cor colorida
  não agrega ao objetivo didático e adicionaria uma dependência de
  runtime extra além do `windows-curses` já necessário.
- **Persistência de recorde (arquivo/banco)** — fica como atividade
  proposta no README para quem quiser praticar, não como parte do jogo
  base.
