# CLAUDE.md

Este arquivo orienta o Claude Code (claude.ai/code) ao trabalhar neste
repositório.

## Visão geral do projeto

Cofre de senhas em Python, via terminal — material de estudo em quatro
níveis, cada um atacado e corrigido pelo seguinte: o nível 1 grava as contas
em texto puro, o nível 2 em Base64 (codificação, que se desfaz sem chave), o
nível 3 as cifra com o AES-GCM, com a chave derivada da senha mestra pelo
PBKDF2, e cai num ataque de dicionário de 500 palpites no palpite 237, e o
nível 4 troca o PBKDF2 pelo Argon2id e mostra, na adulteração, um byte trocado
que o AES-CTR aceita e o AES-GCM recusa. O que a criptografia não resolve fica
no README, com o link para o nível 5 do Cofre de Vidro. Um único arquivo de
código (`main.py`), com uma dependência de runtime (`cryptography`), que não
pede senha, não lê nem grava arquivo e não usa rede: as contas e as senhas
mestras são inventadas e fixas no código. Projeto educacional, público no
GitHub.

## Comandos comuns

```bash
# Sincronizar o ambiente (.venv) a partir do uv.lock
uv sync

# Rodar o programa
uv run main.py

# Rodar a suíte de testes
uv run pytest

# Rodar um teste específico
uv run pytest tests/test_main.py::test_a_senha_da_dora_e_o_palpite_237_e_a_do_caio_nao_esta_na_lista -v

# Lint, formatação e tipos (nesta ordem)
uv run ruff check .          # lint (substitui flake8 + isort)
uv run ruff check --fix .    # corrige automaticamente o que for seguro
uv run ruff format .          # formatação
uv run mypy                  # tipos (arquivos em [tool.mypy] files)

# Gerenciar dependências
uv add <pacote>              # runtime (só o cryptography; outra muda a spec antes)
uv add --dev <pacote>        # desenvolvimento
uv remove --dev <pacote>
uv lock --upgrade-package <pacote>
```

## Arquitetura

O programa inteiro está em `main.py`: as funções do programa e o `main()`, ponto
de entrada. A suíte fica em `tests/test_main.py`, e o `tests/test_readme_en.py`
confere que o `README.en.md` segue as seções do `README.md`, na mesma ordem. Os
atalhos `iniciar_cofre.bat` (Windows) e `iniciar_cofre.sh` (Linux e macOS) rodam
`uv run main.py` e, sem o uv, avisam e param (o Python do sistema não tem o
`cryptography`); a animação do topo do README fica em `assets/`. O `uv.lock`
trava a dependência de runtime e o grupo de desenvolvimento e nunca se edita à
mão.

O que vale para o repositório inteiro fica na raiz, não aqui: o `.gitattributes`
(LF em tudo e CRLF nos `.bat`), o `CONTRIBUTING.md`, o `CODE_OF_CONDUCT.md`, o
`SECURITY.md` e o `.github/` (CI, CodeQL, pip-audit, Dependabot, templates e o
`scripts/conferir_impessoalidade.py`).

### Funções (em `main.py`)

Sem classe de comportamento: a conta (`Conta`) e o resultado de um ataque
(`Ataque`) são `NamedTuple`, e o resto são funções soltas (ADR-1). O cofre
cifrado é `sal + IV + cifrado` (ADR-3). Uma função por responsabilidade:

- **Contas:** `juntar_contas` e `separar_contas` (uma conta por linha, campos
  separados por `SEPARADOR`, o `;`).
- **Cofres:** `guardar_texto_puro` e `ler_texto_puro` (nível 1),
  `guardar_base64` e `desfazer_base64` (nível 2), `derivar_pbkdf2` (nível 3) e
  `derivar_argon2id` (nível 4), `cifrar_gcm` e `decifrar_gcm` (o `InvalidTag`
  vira `None`), `trancar` e `abrir`, que recebem a derivação por parâmetro
  (`Derivar`, ADR-4), e `cifrar_ctr` e `decifrar_ctr` (só na adulteração).
- **Ataques:** `montar_palpites` (os finais por fora, ADR-5), `atacar`,
  `estimar` (os `PALPITES_MEDIDOS` primeiros, ADR-6), `medir_palpite`,
  `posicao_da_troca` (contada em bytes) e `adulterar` (o XOR de `TROCA`,
  ADR-8).
- **Textos:** `formatar_tempo` (ms ou s, com vírgula), `mostrar_bytes` (16
  bytes em hexadecimal), `cortar`, `listar_contas` e as `descrever_*`
  devolvem o texto da próxima tela, sem imprimir.
- **Opções:** `opcao_nivel_1` a `opcao_nivel_4` e `opcao_adulteracao` montam o
  cofre do nível e o atacam.
- **Interface:** `limpar_tela`, `mostrar_progresso` (o contador com `\r`) e
  `exibir_tela`.

`main()` orquestra o menu de seis opções e trata `KeyboardInterrupt`/`EOFError`
num só lugar, também no meio de um ataque (ADR-14). O que vem de fora entra por
parâmetro: o teclado (`ler`, do tipo `Leitor`, que vale `input`), o relógio
(`Relogio`, ADR-10), a derivação (`Derivar`) e o contador (`Avisar`, ADR-7); os
testes passam versões falsas, e um Argon2id de custo mínimo onde o ataque roda
de verdade. Detalhamento completo (RF-NN, ADRs) em
[`specs/001-cofre-de-senhas/`](specs/001-cofre-de-senhas/requirements.md).

> **Cuidado:** os parâmetros da criptografia ficam à vista em constantes
> (RNF-08): `ITERACOES = 1_000` (o defeito do nível 3, de propósito),
> `MEMORIA_KIB = 19_456`, `PASSADAS = 2` e `VIAS = 1` (o mínimo da OWASP para o
> Argon2id), `TAMANHO_CHAVE = 32`, `TAMANHO_SAL = 16`, `TAMANHO_IV = 12` e
> `TAMANHO_NONCE = 16`. Os testes
> `test_os_parametros_do_pbkdf2_e_do_aes_gcm_sao_os_do_rnf_08` e
> `test_os_parametros_do_argon2id_sao_os_do_rnf_08` conferem cada valor, e os
> `test_derivar_*_usa_os_parametros_do_rnf_08` conferem que as funções os
> usam. Nenhum algoritmo é escrito no projeto: só se chama o `cryptography`, o
> `hashlib` e o `base64`.

> **Cuidado:** a ordem de `PALAVRAS` e de `FINAIS` faz da `SENHA_DA_DORA`
> (`girassol123`) o palpite 237 (2 × 100 + 37), o mesmo do Cofre de Vidro, e a
> `SENHA_DO_CAIO` fica fora da lista (ADR-5). Trocar uma palavra de lugar, um
> final ou a list comprehension de `montar_palpites` muda o resultado dos
> níveis 3 e 4, a animação e o README;
> `test_a_senha_da_dora_e_o_palpite_237_e_a_do_caio_nao_esta_na_lista` pega a
> mudança.

> **Cuidado:** as contas, os usuários e as senhas são inventados (RNF-10), e
> todo e-mail usa o domínio `example.com`, reservado para exemplos pela RFC
> 2606; `test_todo_email_das_contas_usa_o_dominio_de_exemplo` confere. Nenhum
> campo tem o `SEPARADOR` nem quebra de linha
> (`test_nenhum_campo_das_contas_tem_o_separador_nem_quebra_de_linha`). A
> adulteração troca o `4` da senha do banco da Dora: mudar essa senha muda a
> `posicao_da_troca` e o texto da adulteração.

> **Cuidado:** o `main.py` só importa os módulos de `MODULOS_PREVISTOS` no
> teste (`__future__`, `base64`, `collections.abc`, `hashlib`, `os`, `sys`,
> `time`, `typing` e os seis do `cryptography` que os cofres e a adulteração
> usam), não chama `open` e, do `os` e do `sys`, só usa os atributos de
> `ATRIBUTOS_PREVISTOS` (nada de `os.open`, `os.remove`, `os.popen` nem
> `sys.argv`): é o que garante que nada sai do computador (RNF-07). O teste
> `test_main_py_so_importa_os_modulos_previstos_e_nao_le_nem_grava_arquivo`
> confere as listas com o módulo `ast`, e
> `test_main_py_so_usa_o_input_como_padrao_do_ler` confere que o `input` só
> aparece como padrão do `ler`. Um `import` ou um atributo novo muda o teste
> junto, e um módulo de rede ou de arquivo muda a spec antes.

> **Cuidado:** nenhuma linha que o programa escreve passa de 54 colunas
> (`LARGURA`, ADR-11), com os emojis contando duas; os testes medem os textos,
> o pedido, o contador e o quadro inteiro. Texto novo cabe nessa largura. O
> Base64 do nível 2 passa por `cortar`, e o hexadecimal mostra só os 16
> primeiros bytes.

## Convenções

- **Idioma do código:** português — projeto educacional em português do Brasil.
  Exceções: keywords da linguagem, nomes impostos pelo `cryptography`
  (`salt`, `length`, `memory_cost`, `InvalidTag`) e termos técnicos
  universais (`AES`, `GCM`, `CTR`, `IV`, `XOR`, `UTF-8`).
- **Estilo de código:** docstrings em português nas funções e módulos
  públicos, type hints completos (`mypy` em modo `strict`), comentários que
  explicam o *porquê* e não o *quê*, linhas de até 88
  caracteres (`ruff format`).
- **Funções puras:** contas, cofres, ataques, textos e opções devolvem o
  resultado sem imprimir; só `mostrar_progresso`, `exibir_tela` e `main`
  imprimem no terminal.
- **Testes:** o único `monkeypatch` da suíte troca `limpar_tela`; o leitor, o
  relógio, a derivação e o contador entram por parâmetro.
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
com aprovação de cada fase antes da seguinte. A spec `001-cofre-de-senhas` foi
escrita **antes do código** (concepção) — ver
[`specs/README.md`](specs/README.md).

Antes de abrir o PR, atualize o `README.md` (e o `README.en.md`) e a spec se o
comportamento ou a documentação mudou, e rode o portão de qualidade.

## Gestão de dependências (uv)

O projeto tem **uma dependência de runtime**, o `cryptography` (ADR-9): o
AES-GCM, o AES-CTR e o Argon2id não existem na biblioteca padrão, e as wheels
trazem o OpenSSL. O PBKDF2 e o Base64 vêm da biblioteca padrão. O `uv`
gerencia o `cryptography` e o grupo `dev` (`ruff`, `mypy`, `pytest`),
travados em `uv.lock`, com carência de 7 dias para versões novas
(`exclude-newer`). Commite `pyproject.toml` **e** `uv.lock` juntos; nunca
edite o lock à mão.

> **Cuidado:** `iniciar_cofre.bat`/`.sh` rodam só `uv run main.py` e, sem o
> `uv`, mostram onde instalá-lo e param, sem cair no `python main.py`: o Python
> do sistema não tem o `cryptography`, e o erro de importação confundiria quem
> está começando.
