---
feature: Cofre de senhas via terminal, em quatro níveis, cada um atacado e corrigido pelo seguinte
status: concluído
date: 2026-12-21
related:
  - 001-cofre-de-senhas/requirements.md
  - 001-cofre-de-senhas/design.md
origin: concepção
---

# 001 — Cofre de senhas — Tasks

O portão de qualidade de cada etapa roda, dentro de `mini_projetos/cofre_de_senhas/`, nesta ordem:
`uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy` e `uv run pytest`. Todo teste
novo é visto falhando uma vez, com a linha que ele guarda desfeita, antes do `[x]` da tarefa
(estratégia de testes do `design.md`).

## Etapa 1 — Ambiente, níveis 1 e 2 e o menu

Bloqueada por: nenhuma.
PR: 1 de 4 (#115).

- [x] `pyproject.toml`: manifesto gerenciado pelo `uv`, no formato do manifesto da `cifra_de_cesar`
      (`requires-python = ">=3.12"`, `package = false`, `exclude-newer = "7 days"`), com
      `cryptography>=51.0.1` em `dependencies`, num comentário que diz por que é a única, e o
      grupo `dev` (ruff, mypy, pytest) nos mesmos pisos dela. `uv lock` gera o `uv.lock`. —
      RNF-01, ADR-9
- [x] `tests/__init__.py`: vazio, como nos outros mini-projetos. — RNF-11
- [x] `main.py`: docstring do módulo com a estrutura do código, reconfiguração de `sys.stdout` para
      UTF-8 no import, os apelidos `Leitor`, `Relogio`, `Derivar` e `Avisar`, a `NamedTuple`
      `Conta`, as constantes `CONTAS_DA_DORA`, `SEPARADOR`, `LARGURA` e `OPCOES` (com Nível 1,
      Nível 2 e Sair; as outras opções entram nas etapas delas). — RF-01, RNF-05, RNF-06, RNF-10,
      ADR-1, ADR-13
- [x] `main.py`: `juntar_contas(contas)` e `separar_contas(texto)`. — RF-04, RF-05, ADR-2
- [x] `main.py`: `guardar_texto_puro(contas)`, `ler_texto_puro(arquivo)`, `guardar_base64(contas)`
      e `desfazer_base64(arquivo)`. — RF-04, RF-05
- [x] `main.py`: `formatar_tempo(segundos)`, `cortar(linha)` e `listar_contas(contas)`. — RF-05,
      RNF-09, ADR-10, ADR-11
- [x] `main.py`: `descrever_nivel_1(arquivo)` e `descrever_nivel_2(arquivo, contas, segundos)`,
      terminados pelo defeito e pela correção, e `opcao_nivel_1()` e `opcao_nivel_2(relogio)`. —
      RF-03, RF-04, RF-05, RNF-09
- [x] `main.py`: `limpar_tela()` com `os.system`, `exibir_tela(resultado)` e
      `main(ler, relogio)`, com `ler=input` e `relogio=time.perf_counter` como padrão, o laço do
      menu, a opção inválida, o Sair e o `try`/`except (KeyboardInterrupt, EOFError)` com a
      despedida. Guard `if __name__ == "__main__"` chamando `main()`. — RF-01, RF-02, RF-09,
      RNF-03, RNF-04, RNF-06, ADR-12, ADR-13, ADR-14
- [x] `tests/test_main.py`: fixture `autouse` que substitui `limpar_tela`, o `LeitorFalso` e o
      relógio falso; casos de `juntar_contas` e `separar_contas` (ida e volta, nenhum campo com o
      separador), dos níveis 1 e 2 (o arquivo do 1 com as quatro senhas legíveis, o do 2 sem
      nenhuma, a decodificação sem chave), de `formatar_tempo` (abaixo de 0,1 ms, em ms, em s, a
      vírgula), de `cortar` (no limite de `LARGURA` e um acima), dos textos (o defeito e a correção
      no fim), da largura de 54 colunas, dos e-mails no domínio `example.com` e de `main()` (a
      ordem do quadro, as opções, a opção inválida, a saída pelo menu, por `KeyboardInterrupt` e
      por `EOFError`). Um teste com o módulo `ast` confere a allow-list dos `import`, a ausência de
      `open` e de `sys.argv` e o `input` só como padrão do `ler`, com o controle de cada forma
      recusada. — RF-01 a RF-05, RF-09, RNF-03 a RNF-07, RNF-10
- [x] `iniciar_cofre.bat` e `iniciar_cofre.sh`: no formato dos atalhos da `cifra_de_cesar`,
      rodando `uv run main.py` e, sem o `uv`, terminando com a mensagem de como instalá-lo, sem cair
      no Python do sistema. — RNF-02
- [x] `../../.github/workflows/ci.yml` e `../../.github/workflows/pip-audit.yml`: acrescenta
      `cofre_de_senhas` à matriz `projeto` e atualiza a contagem de projetos citada no comentário
      do cache. `../../.github/dependabot.yml`: entrada `uv` para `/mini_projetos/cofre_de_senhas`,
      no formato das outras, com o comentário de que ela cobre a dependência de execução. — RNF-01,
      RNF-11
- [x] Portão de qualidade. —

## Etapa 2 — Nível 3: AES-GCM e o ataque de dicionário

Bloqueada por: Etapa 1.
PR: 2 de 4, junto com a Etapa 3 (#117).

- [x] `main.py`: as constantes `SENHA_DA_DORA`, `PALAVRAS`, `FINAIS`, `ITERACOES`,
      `TAMANHO_CHAVE`, `TAMANHO_SAL` e `TAMANHO_IV`, as 100 palavras copiadas da lista do
      `design.md`, e a `NamedTuple` `Ataque`. — RF-06, RNF-08, ADR-1, ADR-5
- [x] `main.py`: `derivar_pbkdf2(senha, sal)`, `cifrar_gcm(texto, chave)`,
      `decifrar_gcm(arquivo, chave)`, `trancar(contas, senha, derivar)` e
      `abrir(arquivo, senha, derivar)`. — RF-06, RNF-08, ADR-3, ADR-4
- [x] `main.py`: `montar_palpites()` e `atacar(arquivo, derivar, palpites, relogio, avisar)`. —
      RF-06, ADR-5, ADR-7
- [x] `main.py`: `mostrar_bytes(arquivo)`, `mostrar_progresso(atual, total)`,
      `descrever_nivel_3(arquivo, ataque)` e `opcao_nivel_3(relogio)`; a opção entra em `OPCOES` e
      no `if`/`elif` de `main()`. — RF-01, RF-03, RF-06, ADR-3, ADR-7
- [x] `tests/test_main.py`: casos de `derivar_pbkdf2` (mesma chave para a mesma senha e o mesmo
      sal, outra para outro sal), de `trancar` e `abrir` (o arquivo sem a senha mestra nem as
      senhas e o controle que o abre com a senha certa, sal e IV diferentes a cada cofre, a senha
      errada recusada), de `montar_palpites` (500 palpites, os finais por fora, `girassol123` no
      237), de `atacar` (abre no palpite 237 com o `avisar` chamado 237 vezes; uma senha fora da
      lista não abre, com o controle da Dora), de `mostrar_bytes`, de `descrever_nivel_3` e da
      opção 3 em `main()`; as constantes do PBKDF2 contra o RNF-08; a allow-list do teste do `ast`
      ganha o `hashlib` e o `cryptography`. — RF-03, RF-06, RNF-07, RNF-08
- [x] Portão de qualidade. — rodado junto com o da Etapa 3, no mesmo PR.

## Etapa 3 — Nível 4: o Argon2id e a estimativa

Bloqueada por: Etapa 2.
PR: 2 de 4, junto com a Etapa 2 (#117).

- [x] `main.py`: as constantes `SENHA_DO_CAIO`, `CONTAS_DO_CAIO`, `MEMORIA_KIB`, `PASSADAS`, `VIAS`
      e `PALPITES_MEDIDOS`. — RF-07, RNF-08, RNF-10, ADR-6
- [x] `main.py`: `derivar_argon2id(senha, sal)`, `estimar(arquivo, derivar, palpites, relogio)` e
      `medir_palpite(derivar, relogio)`. — RF-07, RNF-08, RNF-09, ADR-4, ADR-6
- [x] `main.py`: `descrever_nivel_4(...)`, com o palpite que abriu, os tempos de um palpite com o
      PBKDF2 e com o Argon2id, quantas vezes o segundo é mais lento, a memória, a estimativa do
      Caio com a conta à vista e o defeito e a correção; `opcao_nivel_4(relogio, avisar, derivar)`,
      com a opção em `OPCOES` e em `main()`, que ganha o parâmetro `derivar` com
      `derivar_argon2id` como padrão. — RF-01, RF-03, RF-07, RNF-09, ADR-4, ADR-6
- [x] `tests/test_main.py`: a fixture do Argon2id de custo mínimo; casos de `derivar_argon2id` (um
      cofre trancado e aberto com os parâmetros reais e a senha certa), de `atacar` com o Argon2id
      (abre no palpite 237), do cofre do Caio (a lista inteira não o abre, com o controle da Dora),
      de `estimar` (a conta exata com o relógio falso), de `descrever_nivel_4` e da opção 4 em
      `main()`, inclusive o Ctrl+C no meio do ataque; as constantes do Argon2id contra o RNF-08. —
      RF-03, RF-07, RNF-04, RNF-06, RNF-08, RNF-09
- [x] Portão de qualidade. — ruff check, ruff format --check e mypy verdes; 96 passed.

## Etapa 4 — Nível 4: a adulteração

Bloqueada por: Etapa 3.
PR: 3 de 4 (#118).

- [x] `main.py`: as constantes `TAMANHO_NONCE` e `TROCA`, `cifrar_ctr(texto, chave)`,
      `decifrar_ctr(arquivo, chave)`, `posicao_da_troca(cabecalho)` e
      `adulterar(arquivo, posicao)`. — RF-08, RNF-08, ADR-8
- [x] `main.py`: `descrever_adulteracao(...)` e `opcao_adulteracao(derivar)`, com a opção em
      `OPCOES` e em `main()`. — RF-01, RF-03, RF-08, RNF-03
- [x] `tests/test_main.py`: casos de `posicao_da_troca` (o byte do `4` nos dois cabeçalhos), de
      `adulterar` (só aquele byte muda), do AES-CTR (abre o intacto; abre o adulterado com
      `Lua-cheia-97` e as outras contas iguais), do AES-GCM (abre o intacto, que é o controle;
      recusa o adulterado com a chave certa), de `descrever_adulteracao` e da opção 5 em `main()`,
      e a largura de 54 colunas de todos os quadros. — RF-01, RF-03, RF-08, RNF-03
- [x] Conferência manual: uma sessão no terminal que passa pelos cinco níveis, com uma opção
      inválida no meio, e sai; o contador do nível 4 andando; o Ctrl+C no menu e no meio do ataque
      ao Argon2id; a limpeza de tela a cada volta; a saída redirecionada para arquivo sem
      `UnicodeEncodeError`; e o `git status` limpo depois da sessão, sem arquivo criado. — RF-01 a
      RF-09, RNF-02, RNF-04, RNF-05, RNF-07 — a sessão inteira com a saída redirecionada; o
      contador, o Ctrl+C e a limpeza de tela no Windows Terminal, pelo `iniciar_cofre.bat`.
- [x] Portão de qualidade. — ruff check, ruff format --check e mypy verdes; 110 passed.

## Etapa 5 — Documentação do projeto

Bloqueada por: Etapa 4.
PR: 4 de 4, junto com a Etapa 6 (#122).

- [x] `tests/test_readme_en.py`: cópia do arquivo da `cifra_de_cesar`. — RNF-11
- [x] `assets/cofre-de-senhas-python-terminal-sessao.svg`: animação de uma sessão real do
      `main.py`, com as entradas de um roteiro, no visual das outras animações e na largura de 54
      colunas; quem pede movimento reduzido vê a última tela parada. — RNF-11
- [x] `README.md`: mesmas seções e na mesma ordem do `README.md` da `cifra_de_cesar`, abrindo com a
      animação e os badges e com o aviso de que o programa não é um gerenciador de senhas; o "Guia
      de Implementação" mostra, nível a nível, a peça que cada um troca no código, a diferença
      entre codificar e cifrar, o sal e o IV, o custo de um palpite no PBKDF2 e no Argon2id, a lista
      de palpites e a conta do 237, a etiqueta do AES-GCM e o XOR da adulteração, e o hexadecimal;
      uma seção sobre o que a criptografia não resolve (computador infectado, página falsa e senha
      esquecida), com o link para o nível 5 do Cofre de Vidro; o pedido de rodar pelo `uv`;
      "Atividades para praticar" e "Continue praticando"; a linha "Contribua com código" aponta
      para o `CONTRIBUTING.md` da raiz e traz as regras próprias do projeto. — RF-01 a RF-09,
      RNF-01, RNF-02, RNF-07, RNF-08, RNF-10, RNF-11
- [x] `README.en.md`: versão em inglês, com as mesmas seções e na mesma ordem. — RNF-11
- [x] `CLAUDE.md`: mesma estrutura do `CLAUDE.md` da `cifra_de_cesar`, com a dependência de
      execução na gestão de dependências e os cuidados dos parâmetros do RNF-08 (o teste confere as
      constantes), da ordem da lista e do palpite 237 (ADR-5), dos dados inventados no domínio
      `example.com`, da largura de 54 colunas e da lista de `import` que o teste do RNF-07
      confere. — RNF-07, RNF-08, RNF-10, RNF-11, ADR-5
- [x] `docs/stack.md`: mapa da stack (Python, uv, cryptography, ruff, mypy, pytest), no formato dos
      outros mini-projetos. — RNF-11
- [x] `LICENSE`: a licença MIT da `cifra_de_cesar`. — RNF-11
- [x] Portão de qualidade. —

## Etapa 6 — Integração na pasta `mini_projetos/` e fechamento da spec

Bloqueada por: Etapa 5.
PR: 4 de 4, junto com a Etapa 5 (#122).

- [x] `../README.md` e `../README.en.md`: uma linha na tabela de projetos, com o que se pratica
      (codificar e cifrar, derivação de chave, ataque de dicionário, AES-GCM com o
      `cryptography`). — RNF-11
- [x] `specs/001-cofre-de-senhas/`: `Desvios` e `Notas de implementação` no `design.md`, se houver
      o que registrar; `status: concluído` nos três arquivos e na linha do índice do
      `specs/README.md`. — RNF-11
- [x] Portão de qualidade. —
