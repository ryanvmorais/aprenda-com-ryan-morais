# Specs — Cofre de senhas

Este projeto usa spec-driven development: cada feature é documentada em
`specs/NNN-nome/` como três arquivos Markdown agnósticos de ferramenta:
`requirements.md` (o quê/porquê), `design.md` (como) e `tasks.md` (quebra
executável e rastreável). O fluxo de 4 fases (`requirements → design → tasks
→ implementação`), com portão de aprovação humana em cada uma, é
o fluxo de toda spec deste projeto.

## Convenções

- **Numeração:** `NNN` sequencial de 3 dígitos (`001`, `002`, ...), nome
  curto em kebab-case.
- **Frontmatter** (idêntico nos três arquivos de uma spec):
  ```yaml
  ---
  feature: <título legível>
  status: rascunho | aprovado | em andamento | concluído
  date: AAAA-MM-DD
  related:
    - NNN-outra/requirements.md
  origin: concepção | engenharia reversa
  ---
  ```
- **Critério de aceite:** Given/When/Then, um `### RF-NN` (heading, linkável)
  por requisito funcional; `### RNF-NN` para não funcional.
- **Rastreabilidade:** toda tarefa em `tasks.md` cita o(s) requisito(s) e/ou
  ADR que satisfaz (`— RF-01, ADR-6`); a última tarefa de cada etapa é o
  portão de qualidade, com o resultado real anotado ao executar.
- **Idioma:** português, porque o projeto é educacional (ver `CLAUDE.md`).

## Workflow

```text
requirements.md (rascunho) --[aprovação]--> (aprovado)
        |
        v
design.md (aprovado) --[aprovação]--> status dos requirements avança
        |
        v
tasks.md (aprovado) --[aprovação]--> em andamento
        |
        v
implementação, tarefa a tarefa --[portão de qualidade]--> concluído
```

## Índice / Roadmap

| Spec | Escopo | Status |
|---|---|---|
| [001-cofre-de-senhas](001-cofre-de-senhas/requirements.md) | O programa completo: as mesmas contas inventadas guardadas em quatro níveis (texto puro, Base64, AES-GCM com PBKDF2 de 1.000 iterações e AES-GCM com Argon2id), cada um atacado logo depois de guardado, com o ataque de dicionário da lista de 500 palpites, a estimativa do cofre de senha forte com a conta à vista e a adulteração de um byte que o AES-CTR deixa passar e o AES-GCM recusa; `cryptography` como única dependência de execução | em andamento |

## Notas de manutenção

Uma armadilha entre specs: a ordem da lista de palpites. A senha mestra fraca
cai no palpite 237 porque os finais ficam por fora e as palavras por dentro
(ADR-5 de [`001-cofre-de-senhas`](001-cofre-de-senhas/design.md)); uma spec que
mude as palavras, os finais ou a ordem revê o número nos textos, nos testes e
no README junto. Ao adicionar uma feature nova (ver "Atividades para praticar"
no `README.md`), abra uma spec nova em vez de estender `001` diretamente.

Use `001-cofre-de-senhas/` como padrão de formato para as próximas specs deste
projeto.
