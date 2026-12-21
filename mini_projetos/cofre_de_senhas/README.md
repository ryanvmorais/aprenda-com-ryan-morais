![Cofre de Senhas em Python: animação de uma sessão que passa pelos cinco níveis do menu. O arquivo em texto puro e o arquivo em Base64 mostram as contas inventadas da Dora, o cofre cifrado com o AES-GCM abre no palpite 237 da lista do atacante, o Argon2id deixa cada palpite 96 vezes mais lento sem salvar a senha fraca, e na adulteração o AES-CTR abre a senha trocada sem aviso enquanto o AES-GCM recusa o arquivo, até sair](assets/cofre-de-senhas-python-terminal-sessao.svg)

# 🔒 Cofre de Senhas

[English](README.en.md) · **Português (Brasil)**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
[![CI](https://img.shields.io/github/actions/workflow/status/ryanvmorais/aprenda-com-ryan-morais/ci.yml?label=CI&logo=githubactions&logoColor=white)](https://github.com/ryanvmorais/aprenda-com-ryan-morais/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-MIT-green?logo=opensourceinitiative&logoColor=white)

**Rodar agora:** com o [uv](https://docs.astral.sh/uv/) instalado, clone o repositório e, dentro de `mini_projetos/cofre_de_senhas`, rode `uv run main.py`; no menu, digite um nível de 1 a 5 e Enter, e 6 para sair.

Esta pasta contém o **Cofre de Senhas em Python**, projetado como material de estudo para desenvolvedores iniciantes. O programa guarda as senhas de uma pessoa inventada, a Dora, num arquivo, e mostra nível a nível como quem copiou esse arquivo as lê: o nível 1 grava o texto como está, o nível 2 o disfarça em Base64, o nível 3 o cifra com o AES-GCM, com a chave derivada da senha mestra pelo PBKDF2, e cai num ataque de dicionário, e o nível 4 troca o PBKDF2 pelo Argon2id e mostra por que a cifra precisa conferir o arquivo. Cada nível termina com o defeito que o derrubou e a peça que o nível seguinte troca no código. O foco principal é a aplicação prática de **fundamentos de criptografia**: a diferença entre codificar e cifrar, a derivação de chave a partir de uma senha e o custo de cada palpite para quem ataca. As contas e as senhas são inventadas e fixas no código: o programa não pede senha, não lê nem grava arquivo e não usa a rede.

> ⚠️ **Este programa não é um gerenciador de senhas:** ele mostra como um cofre é construído e por que cada versão cai, com senhas inventadas. Para guardar as suas senhas de verdade, use um gerenciador de senhas conhecido e mantido, com uma senha mestra forte.

### 🎯 Objetivo do Projeto:

Demonstrar a diferença entre **codificar** (o Base64, que se desfaz sem chave) e **cifrar** (o **AES-GCM**, que pede a chave), como uma senha vira chave pela **derivação de chave** (o **PBKDF2** e o **Argon2id**), como um **ataque de dicionário** testa a lista de senhas comuns e por que a cifra precisa de uma **etiqueta de autenticação**, em Python, com a biblioteca **`cryptography`**. É um projeto prático ideal para estudantes que desejam entender o que protege uma senha guardada, o que não protege e por que a senha mestra fraca derruba até o melhor algoritmo.

---

### 📚 O que você vai aprender com este projeto?

Este exercício foi estruturado para consolidar conceitos essenciais de segurança:

- **Bytes e Texto com `encode` e `decode`:** um arquivo guarda bytes, não letras, e no UTF-8 uma letra acentuada ocupa dois bytes.
- **Codificação com o Módulo `base64`:** o `b64encode` troca cada 3 bytes por 4 caracteres, e o `b64decode` desfaz a troca sem chave nenhuma.
- **Derivação de Chave com `hashlib` e `cryptography`:** o PBKDF2 e o Argon2id transformam a senha mestra e um sal numa chave de 32 bytes, cada um com um custo por palpite.
- **Cifra Autenticada com o AES-GCM:** a cifra que esconde o texto e confere, pela etiqueta de autenticação, se a chave está certa e se o arquivo mudou.
- **Ataque de Dicionário:** uma lista de 500 palpites montada com uma list comprehension, testada em ordem até a senha mestra abrir o cofre.
- **Medição de Tempo com `time.perf_counter`:** quanto custa um palpite em cada derivação, e a conta que estima o ataque inteiro.
- **XOR e Adulteração:** como um byte trocado no AES-CTR, sem a chave, muda uma senha sem aviso, e como o AES-GCM o recusa.
- **Interação Multiplataforma com o SO:** uso de `os.system` para detectar o sistema operacional (`cls` no Windows ou `clear` em Unix/Mac) e manter a interface do terminal limpa e profissional.

---

### 🧠 Guia de Implementação (A Lógica por trás do Código):

Para quem está começando, o maior desafio não é a sintaxe, mas a **montagem do raciocínio**. Confira o passo a passo da construção deste programa:

1. **Nível 1, o Texto Puro:** as contas viram texto, uma por linha, com os campos separados por `;` (`Banco Girândola;dora.exemplo;Lua-cheia-47`), e o `encode("utf-8")` transforma o texto nos bytes que um arquivo guardaria: 169 bytes, com o "â" de Girândola e o "á" de Tamanduá ocupando dois cada. Quem copia o arquivo lê tudo, sem senha. A peça que o nível 2 troca é o arquivo: em vez dos bytes do texto, os bytes passados pelo Base64.
2. **Nível 2, Codificar não é Cifrar:** o `base64.b64encode` troca cada 3 bytes por 4 caracteres de um alfabeto de 64 (letras, algarismos, `+` e `/`), e os 169 bytes viram 228. O resultado parece embaralhado, mas a regra é pública e não tem chave: o `b64decode` desfaz o arquivo em menos de um décimo de milissegundo. O Base64 existe para levar bytes por onde só passa texto, como um e-mail, e não para esconder nada. A peça que o nível 3 troca é essa: em vez do Base64, uma cifra com chave.
3. **Nível 3, a Chave Sai da Senha Mestra:** o AES precisa de uma chave de 32 bytes que pareçam sorteados, e uma senha como `girassol123` não serve direto. O PBKDF2 (`hashlib.pbkdf2_hmac`) mistura a senha com um sal e repete o SHA-256 1.000 vezes, e o resultado é a chave. O sal são 16 bytes sorteados pelo `os.urandom`: a mesma senha mestra dá outra chave em outro cofre, e quem ataca não pode calcular uma tabela de chaves que sirva para todos os cofres. O AES-GCM cifra o texto com essa chave e com um IV ("vetor de inicialização") de 12 bytes, também sorteado, que faz o mesmo texto sair diferente a cada cifragem. Nem o sal nem o IV são segredo: o arquivo é `sal + IV + cifrado`, 213 bytes, e quem tem a senha mestra refaz a chave com o sal do começo do arquivo.
4. **O Hexadecimal:** os bytes cifrados não formam texto, então o resultado os mostra em hexadecimal, com dois algarismos de 16 símbolos (de `0` a `9` e de `a` a `f`) por byte: `00` é 0, `1b` é 1 × 16 + 11, ou 27, e `ff` é 255. O `bytes.hex(" ")` faz a conversão, com um espaço entre os bytes. Nos primeiros 16 bytes do arquivo, que o resultado mostra, está o sal; a senha mestra não está em lugar nenhum dele.
5. **A Lista do Atacante e o Palpite 237:** quem ataca não testa todas as senhas possíveis, testa as mais prováveis primeiro. A lista tem 100 palavras comuns e 5 finais (nenhum, `1`, `123`, `12` e `1234`), e a list comprehension `[palavra + final for final in FINAIS for palavra in PALAVRAS]` põe os finais por fora: primeiro as 100 palavras sozinhas, depois as 100 com `1`, depois as 100 com `123`, 500 palpites ao todo. A Dora escolheu `girassol123`: o `girassol` é a palavra 37 e o `123` é o terceiro final, então a senha dela é o palpite 2 × 100 + 37, o 237. Cada palpite deriva uma chave e tenta abrir o cofre, e com só 1.000 iterações do PBKDF2 o ataque abre o cofre em pouco mais de um décimo de segundo.
6. **A Etiqueta do AES-GCM:** como o ataque sabe que um palpite errou? O AES-GCM grava no fim do cifrado uma etiqueta de autenticação de 16 bytes, calculada a partir da chave e de cada byte cifrado. Ao abrir, ele calcula a etiqueta de novo: com a chave errada, ela não bate, e o `decrypt` lança a exceção `InvalidTag` em vez de devolver bytes sem sentido. A mesma etiqueta que protege o arquivo avisa o atacante de que o palpite está errado, e é por isso que o custo de cada palpite importa tanto.
7. **Nível 4, o Argon2id Encarece o Palpite:** a peça que o nível 4 troca é a derivação: o `derivar_pbkdf2` sai e o `derivar_argon2id` entra, com o mesmo ataque, a mesma lista e a mesma cifra. O Argon2id ocupa 19 MiB de memória a cada palpite, em 2 passadas, os valores mínimos que a OWASP recomenda para ele, e a memória tira a vantagem de quem ataca com os milhares de núcleos de uma placa de vídeo. Na gravação da animação, um palpite com o PBKDF2 levou 0,3 ms, e com o Argon2id, 29 ms, quase 100 vezes mais. Mesmo assim, a senha da Dora cai no palpite 237, em cerca de 7 segundos: o algoritmo atrasa o ataque, mas não salva uma senha que está na lista. O cofre do Caio, de cinco palavras sorteadas (`varanda-tijolo-neblina-garfo-apito`), não cai: o programa mede 10 palpites, multiplica o tempo pelos 500 da lista e mostra que nenhum o abre.
8. **A Adulteração e o XOR:** o AES-CTR, uma cifra sem etiqueta, cifra cada byte com um XOR (`^`), o "ou exclusivo" bit a bit, entre o texto e uma máscara que sai da chave: `cifrado = texto ^ máscara`. Quem sabe onde fica um caractere no arquivo pode trocá-lo sem a chave: o `4` de `Lua-cheia-47` é o byte 40 do texto (o "â" de Girândola conta dois), e combinar o byte cifrado com `ord("4") ^ ord("9")` faz a decifragem devolver `9`, porque `4 ^ 4 ^ 9` é `9`. O AES-CTR abre o arquivo adulterado sem aviso, com a senha do banco trocada para `Lua-cheia-97`; o AES-GCM, com o mesmo byte trocado, recusa o arquivo, porque a etiqueta não bate. A cifra dos níveis 3 e 4 é o AES-GCM por isso.
9. **O Contador e o Ctrl+C:** os ataques mostram o palpite atual numa linha só (`Palpite 75 de 500`), reescrita com o `\r`, que volta o cursor ao começo da linha sem descer. Os testes passam o teclado, o relógio, a derivação e o contador como parâmetros, e por isso rodam em milissegundos. `Ctrl+C` encerra o programa em qualquer ponto, inclusive no meio de um ataque, com uma despedida e sem stack trace.

> 🛡️ **O que a criptografia não resolve:** o melhor cofre protege o arquivo, e só o arquivo. Ele não ajuda quando:
>
> - **O computador está infectado:** um programa espião lê a senha mestra enquanto ela é digitada, ou as senhas depois que o cofre abre.
> - **A página é falsa:** quem digita a senha numa página que imita a do banco a entrega a quem fez a página, por mais forte que ela seja.
> - **A senha mestra é esquecida:** sem ela, nem a dona do cofre chega à chave, e nenhum suporte a recupera; a mesma matemática que barra o atacante barra a dona.
>
> O nível 5 do [Cofre de Vidro](https://cofre-de-vidro.ryanmorais.com.br/nivel-5) mostra esses casos no navegador.

> 💡 **Dica de estudo:** troque a senha da Dora em `SENHA_DA_DORA` por `cofre1234` e rode o nível 3: a senha agora é o palpite 4 × 100 + 80, o 480, e o ataque leva o dobro do tempo. Depois, troque por `Girassol123`, com o G maiúsculo: nenhum palpite da lista abre o cofre. Por fim, rode a adulteração e compare as duas cifras: o AES-CTR devolve `Lua-cheia-97` sem erro nenhum, e só o AES-GCM percebe a troca.

---

### 🛠️ Tecnologias e Ferramentas:

Para garantir a melhor experiência de aprendizado, o projeto utiliza as seguintes tecnologias:

| Ferramenta | Descrição |
| :--- | :--- |
| **Python 3.12+** | Linguagem principal do projeto. Da biblioteca padrão, o programa usa o `base64`, o `hashlib` (o PBKDF2), o `os`, o `sys` e o `time`. |
| **cryptography** | A única dependência externa: traz o AES-GCM, o AES-CTR e o Argon2id, que não existem na biblioteca padrão. |
| **uv** | Gerenciador de dependências e ambientes virtuais: cria o ambiente, instala o `cryptography` e roda o programa com um único comando. |
| **Terminal** | Interface onde o resultado aparece e recebe as escolhas do usuário (CMD, PowerShell ou o terminal do VS Code/PyCharm). |

As ferramentas de qualidade (Ruff, Mypy e Pytest) estão em [Qualidade e testes](#qualidade-e-testes). Para o porquê de cada escolha, veja [docs/stack.md](docs/stack.md).

---

### ⚙️ Como rodar o projeto localmente:

**Pré-requisitos:** [Python 3.12+](https://www.python.org/downloads/) e [uv](https://docs.astral.sh/uv/getting-started/installation/). Para conferir, rode `python --version` e `uv --version`.

1.  **Clone o repositório:**
    ```bash
    git clone https://github.com/ryanvmorais/aprenda-com-ryan-morais.git
    cd aprenda-com-ryan-morais/mini_projetos/cofre_de_senhas
    ```
2.  **Execute o programa:** no terminal (CMD, PowerShell ou o do VS Code/PyCharm), dentro da pasta do projeto. Na primeira execução, o `uv` cria o ambiente virtual e instala o `cryptography` sozinho.
    ```bash
    uv run main.py
    ```
3.  **Prefere dois cliques? Use o atalho:** no Windows, abra o `iniciar_cofre.bat`; no Linux/macOS, execute o `iniciar_cofre.sh` no terminal. Os scripts conferem se o `uv` está instalado antes de abrir o cofre.

> ⚠️ **Nota:** rode sempre pelo `uv`. O programa precisa do pacote `cryptography`, que o Python sozinho não traz: `python main.py`, fora do ambiente do `uv`, para com um erro de importação, e os atalhos avisam e mostram onde instalar o `uv` quando ele falta. O programa também detecta se você está no Windows, Linux ou macOS para limpar a tela do jeito certo. Para sair, escolha a opção 6 ou aperte `Ctrl+C` a qualquer momento.

---

### Qualidade e testes

O projeto tem uma suíte de testes automatizados (`pytest`) e um portão de qualidade que roda no CI a cada push e a cada PR:

```bash
# Instala as dependências de desenvolvimento
uv sync

# Lint + ordem de imports
uv run ruff check .

# Formatação
uv run ruff format --check .

# Checagem de tipos
uv run mypy

# Testes
uv run pytest
```

Para o mapa de cada tecnologia da stack (o que é, por que foi escolhida, o que estudar), veja [docs/stack.md](docs/stack.md). Para o comportamento esperado do programa e o histórico de decisões, veja [specs/](specs/). Para o detalhamento de arquitetura e convenções, veja [CLAUDE.md](CLAUDE.md).

---

### 📋 Atividades para praticar (Desafios de Evolução):

Para exercitar o que aprendeu, tente modificar o código e implementar estas novas funcionalidades:

1. **🔠 A Lista com Maiúscula:** acrescente à lista do atacante cada palavra com a primeira letra maiúscula, com e sem os finais, e veja em que palpite a senha `Girassol123` passa a cair.
   - **O Aprendizado:** montar a lista com mais um laço na list comprehension e o `str.capitalize`, e ver como cada variação multiplica o tamanho da lista e o tempo do ataque.
2. **⏱️ O PBKDF2 Calibrado:** descubra quantas iterações do PBKDF2 deixam um palpite tão lento quanto o do Argon2id na sua máquina, usando a `medir_palpite` com derivações de várias iterações.
   - **O Aprendizado:** criar uma derivação com outro número de iterações sem mudar a assinatura do `Derivar` (com um `lambda` ou o `functools.partial`), e entender por que o tempo igualado ainda não iguala as duas: o PBKDF2 não ocupa memória.
3. **🔏 A Etiqueta à Mão:** proteja o arquivo do AES-CTR com um HMAC-SHA-256 do módulo `hmac`, calculado sobre o nonce e o cifrado com uma segunda chave, e recuse o arquivo quando o HMAC não bater.
   - **O Aprendizado:** fazer em dois passos o que o AES-GCM faz num só, comparar os HMACs com o `hmac.compare_digest` e entender por que a chave do HMAC não pode ser a mesma da cifra.

---

### 🧭 Continue praticando:

Este projeto faz parte de uma trilha de exercícios de lógica de programação em Python. Depois deste, experimente:

- **[Gerador de Senhas em Python](../gerador_de_senhas/):** o `secrets` e a entropia em bits, para sortear uma senha mestra como a do Caio.
- **[Verificador de Força de Senha em Python](../verificador_de_forca_de_senha/):** as regras, as expressões regulares e a entropia estimada, para ver por que `girassol123` está entre as primeiras da lista.
- **[Cofre de Vidro](https://github.com/ryanvmorais/cofre-de-vidro):** os mesmos cofres no navegador, em JavaScript, no papel de quem ataca, até o nível 5.

Veja todos os projetos e vídeos do canal em [aprenda-com-ryan-morais](https://github.com/ryanvmorais/aprenda-com-ryan-morais).

---

### 💡 Ficou com alguma dúvida ou tem sugestões?

Aprender algo novo tem seus desafios, mas estou aqui para caminharmos juntos! Se você encontrou algum erro, teve dificuldade em rodar o programa ou pensou numa melhoria que tornaria este material ainda mais didático:

- **Abra uma [Issue](https://github.com/ryanvmorais/aprenda-com-ryan-morais/issues):** descreva sua dúvida ou sugestão. É a melhor forma de trocarmos conhecimento e ajudarmos outras pessoas que tenham a mesma dúvida.
- **Contribua com código:** quer propor uma melhoria? Veja o passo a passo no [CONTRIBUTING.md](../../CONTRIBUTING.md) do repositório. Neste projeto, os parâmetros da criptografia (as iterações do PBKDF2, a memória e as passadas do Argon2id, os tamanhos da chave, do sal e do IV) são os da spec, e um teste confere cada constante; a ordem da lista do atacante faz da senha da Dora o palpite 237, e trocar uma palavra de lugar muda o resultado dos níveis 3 e 4 (ADR-5 da spec); as contas são inventadas, com os e-mails no domínio `example.com`, reservado para exemplos; e o `main.py` não lê nem grava arquivo, não usa a rede e não recebe nada pela linha de comando, o que um teste confere.
- **Me mande um e-mail:** se preferir algo mais privado, escreva para [**contato@ryanmorais.com.br**](mailto:contato@ryanmorais.com.br).

Ficarei muito feliz em ver seu progresso e receber seu feedback para melhorar cada vez mais nossos materiais de estudo! 🤝

---

### ⚖️ Licença

Este projeto está sob a **Licença MIT**. Isso significa que você pode usar, copiar e modificar o código à vontade, inclusive nos seus projetos. Os detalhes da licença estão no arquivo [LICENSE](LICENSE).
