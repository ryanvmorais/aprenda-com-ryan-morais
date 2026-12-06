# Specs — Verificador de Força de Senha

Este projeto usa spec-driven development: cada feature é documentada em
`specs/NNN-nome/` como três arquivos Markdown agnósticos de ferramenta —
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
  ADR que satisfaz (`— RF-01, ADR-2`); a última tarefa de cada etapa é o
  portão de qualidade, com o resultado real anotado ao executar.
- **Idioma:** português — projeto educacional (ver `CLAUDE.md`).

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

| Spec | Escopo | Entrega | Status |
|---|---|---|---|
| [001-verificador-de-forca-de-senha](001-verificador-de-forca-de-senha/requirements.md) | O programa completo: senha lida com o `getpass`, tipos de caractere com `any()`, repetições e sequências descontadas, comparação com a lista portuguesa de senhas comuns do SecLists, nota de 0 a 4 pela entropia estimada com a conta, sugestões do que melhorar sem mostrar a senha, exemplos comentados, limpeza de tela multiplataforma | — | concluído |

## Notas de manutenção

Uma armadilha entre specs: a senha digitada. Ela só passa por
`opcao_verificar` e `analisar`, e a `Analise` não a guarda, então nenhum texto
do programa consegue mostrá-la (RF-08 e ADR-8 de
[`001-verificador-de-forca-de-senha`](001-verificador-de-forca-de-senha/requirements.md)).
Uma spec que acrescente outra regra devolve o que achou como número ou
verdadeiro ou falso na `Analise`, nunca o trecho da senha. Ao adicionar uma
feature nova (ver "Atividades para praticar" no `README.md`), abra uma spec
nova em vez de estender `001` diretamente.

Use `001-verificador-de-forca-de-senha/` como padrão de formato para as
próximas specs deste projeto.
