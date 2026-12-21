![Password Vault in Python: animation of a session that goes through the five levels of the menu. The plain text file and the Base64 file show the made-up accounts of Dora, the vault encrypted with AES-GCM opens at guess 237 of the attacker's list, Argon2id makes each guess 96 times slower without saving the weak password, and in the tampering AES-CTR opens the changed password without warning while AES-GCM refuses the file, until it exits](assets/cofre-de-senhas-python-terminal-sessao.svg)

# 🔒 Password Vault

**English** · [Português (Brasil)](README.md)

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
[![CI](https://img.shields.io/github/actions/workflow/status/ryanvmorais/aprenda-com-ryan-morais/ci.yml?label=CI&logo=githubactions&logoColor=white)](https://github.com/ryanvmorais/aprenda-com-ryan-morais/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-MIT-green?logo=opensourceinitiative&logoColor=white)

**Run it now:** with [uv](https://docs.astral.sh/uv/) installed, clone the repository and, inside `mini_projetos/cofre_de_senhas`, run `uv run main.py`; in the menu, type a level from 1 to 5 and Enter, and 6 to exit.

This folder holds the **Password Vault in Python** (Cofre de Senhas), designed as study material for beginner developers. The program stores the passwords of a made-up person, Dora, in a file, and shows level by level how someone who copied that file reads them: level 1 writes the text as it is, level 2 disguises it in Base64, level 3 encrypts it with AES-GCM, with the key derived from the master password by PBKDF2, and falls to a dictionary attack, and level 4 swaps PBKDF2 for Argon2id and shows why the cipher needs to check the file. Each level ends with the flaw that brought it down and the piece the next level swaps in the code. The main goal is the hands-on use of **cryptography fundamentals**: the difference between encoding and encrypting, deriving a key from a password and the cost of each guess for the attacker. The accounts and passwords are made up and fixed in the code: the program asks for no password, does not read or write files and does not use the network. The program's on-screen text is in Brazilian Portuguese, and so are the identifiers in the code.

> ⚠️ **This program is not a password manager:** it shows how a vault is built and why each version falls, with made-up passwords. To store your real passwords, use a well-known, maintained password manager, with a strong master password.

### 🎯 Project goal:

Show the difference between **encoding** (Base64, which is undone without a key) and **encrypting** (**AES-GCM**, which needs the key), how a password becomes a key through **key derivation** (**PBKDF2** and **Argon2id**), how a **dictionary attack** tries the list of common passwords and why the cipher needs an **authentication tag**, in Python, with the **`cryptography`** library. It is a hands-on project for students who want to understand what protects a stored password, what does not, and why a weak master password brings down even the best algorithm.

---

### 📚 What will you learn from this project?

This exercise was designed to consolidate essential security concepts:

- **Bytes and text with `encode` and `decode`:** a file stores bytes, not letters, and in UTF-8 an accented letter takes two bytes.
- **Encoding with the `base64` module:** `b64encode` swaps every 3 bytes for 4 characters, and `b64decode` undoes the swap with no key at all.
- **Key derivation with `hashlib` and `cryptography`:** PBKDF2 and Argon2id turn the master password and a salt into a 32-byte key, each with its own cost per guess.
- **Authenticated encryption with AES-GCM:** the cipher that hides the text and checks, through the authentication tag, whether the key is right and whether the file changed.
- **Dictionary attack:** a list of 500 guesses built with a list comprehension, tried in order until the master password opens the vault.
- **Timing with `time.perf_counter`:** how much a guess costs with each derivation, and the calculation that estimates the whole attack.
- **XOR and tampering:** how a byte changed in AES-CTR, without the key, changes a password without warning, and how AES-GCM refuses it.
- **Cross-platform OS interaction:** using `os.system` to detect the operating system (`cls` on Windows or `clear` on Unix/Mac) and keep the terminal interface clean and professional.

---

### 🧠 Implementation Guide (The Logic behind the Code):

For beginners, the biggest challenge is not the syntax but **building the reasoning**. Here is the step-by-step construction of this program:

1. **Level 1, Plain Text:** the accounts become text, one per line, with the fields separated by `;` (`Banco Girândola;dora.exemplo;Lua-cheia-47`), and `encode("utf-8")` turns the text into the bytes a file would store: 169 bytes, with the "â" in Girândola and the "á" in Tamanduá taking two each. Whoever copies the file reads everything, with no password. The piece level 2 swaps is the file: instead of the bytes of the text, the bytes passed through Base64.
2. **Level 2, Encoding Is Not Encrypting:** `base64.b64encode` swaps every 3 bytes for 4 characters from an alphabet of 64 (letters, digits, `+` and `/`), and the 169 bytes become 228. The result looks scrambled, but the rule is public and has no key: `b64decode` undoes the file in less than a tenth of a millisecond. Base64 exists to carry bytes where only text goes through, such as an email, not to hide anything. The piece level 3 swaps is this one: instead of Base64, a cipher with a key.
3. **Level 3, the Key Comes from the Master Password:** AES needs a 32-byte key that looks random, and a password such as `girassol123` (sunflower123) does not work directly. PBKDF2 (`hashlib.pbkdf2_hmac`) mixes the password with a salt and repeats SHA-256 1,000 times, and the result is the key. The salt is 16 bytes drawn by `os.urandom`: the same master password gives another key in another vault, and the attacker cannot compute a table of keys that works for every vault. AES-GCM encrypts the text with that key and with a 12-byte IV ("initialization vector"), also random, which makes the same text come out different at every encryption. Neither the salt nor the IV is secret: the file is `salt + IV + ciphertext`, 213 bytes, and whoever has the master password rebuilds the key with the salt at the start of the file.
4. **Hexadecimal:** the encrypted bytes do not form text, so the result shows them in hexadecimal, with two digits out of 16 symbols (`0` to `9` and `a` to `f`) per byte: `00` is 0, `1b` is 1 × 16 + 11, or 27, and `ff` is 255. `bytes.hex(" ")` does the conversion, with a space between the bytes. The first 16 bytes of the file, which the result shows, hold the salt; the master password is nowhere in it.
5. **The Attacker's List and Guess 237:** an attacker does not try every possible password, but the most likely ones first. The list has 100 common Portuguese words and 5 endings (none, `1`, `123`, `12` and `1234`), and the list comprehension `[palavra + final for final in FINAIS for palavra in PALAVRAS]` puts the endings on the outside: first the 100 words alone, then the 100 with `1`, then the 100 with `123`, 500 guesses in all. Dora chose `girassol123`: `girassol` is word 37 and `123` is the third ending, so her password is guess 2 × 100 + 37, number 237. Each guess derives a key and tries to open the vault, and with only 1,000 PBKDF2 iterations the attack opens the vault in little more than a tenth of a second.
6. **The AES-GCM Tag:** how does the attack know a guess was wrong? AES-GCM writes a 16-byte authentication tag at the end of the ciphertext, computed from the key and from each encrypted byte. When opening, it computes the tag again: with the wrong key, it does not match, and `decrypt` raises the `InvalidTag` exception instead of returning meaningless bytes. The same tag that protects the file tells the attacker that the guess is wrong, and that is why the cost of each guess matters so much.
7. **Level 4, Argon2id Makes the Guess Expensive:** the piece level 4 swaps is the derivation: `derivar_pbkdf2` goes out and `derivar_argon2id` comes in, with the same attack, the same list and the same cipher. Argon2id takes 19 MiB of memory for each guess, in 2 passes, the minimum values OWASP recommends for it, and the memory removes the advantage of attacking with the thousands of cores of a graphics card. When the animation was recorded, a guess took 0.3 ms with PBKDF2 and 29 ms with Argon2id, almost 100 times more. Even so, Dora's password falls at guess 237, in about 7 seconds: the algorithm slows the attack down, but does not save a password that is on the list. Caio's vault, with five random words (`varanda-tijolo-neblina-garfo-apito`), does not fall: the program measures 10 guesses, multiplies the time by the 500 on the list and shows that none of them opens it.
8. **Tampering and XOR:** AES-CTR, a cipher with no tag, encrypts each byte with an XOR (`^`), the bitwise "exclusive or", between the text and a mask that comes from the key: `ciphertext = text ^ mask`. Whoever knows where a character sits in the file can change it without the key: the `4` in `Lua-cheia-47` is byte 40 of the text (the "â" in Girândola counts as two), and combining the encrypted byte with `ord("4") ^ ord("9")` makes decryption return `9`, because `4 ^ 4 ^ 9` is `9`. AES-CTR opens the tampered file without warning, with the bank password changed to `Lua-cheia-97`; AES-GCM, with the same byte changed, refuses the file, because the tag does not match. That is why the cipher of levels 3 and 4 is AES-GCM.
9. **The Counter and Ctrl+C:** the attacks show the current guess on a single line (`Palpite 75 de 500`, guess 75 of 500), rewritten with `\r`, which moves the cursor back to the start of the line without going down. The tests pass the keyboard, the clock, the derivation and the counter as parameters, and that is why they run in milliseconds. `Ctrl+C` ends the program at any point, even in the middle of an attack, with a goodbye and no stack trace.

> 🛡️ **What cryptography does not solve:** the best vault protects the file, and only the file. It does not help when:
>
> - **The computer is infected:** a spyware program reads the master password while it is typed, or the passwords after the vault opens.
> - **The page is fake:** whoever types the password on a page that imitates the bank's hands it over to whoever made the page, however strong it is.
> - **The master password is forgotten:** without it, not even the vault's owner gets to the key, and no support team can recover it; the same math that stops the attacker stops the owner.
>
> Level 5 of [Cofre de Vidro](https://cofre-de-vidro.ryanmorais.com.br/nivel-5) shows these cases in the browser (in Portuguese).

> 💡 **Study tip:** change Dora's password in `SENHA_DA_DORA` to `cofre1234` (vault1234) and run level 3: the password is now guess 4 × 100 + 80, number 480, and the attack takes twice as long. Then change it to `Girassol123`, with a capital G: no guess on the list opens the vault. Finally, run the tampering and compare the two ciphers: AES-CTR returns `Lua-cheia-97` with no error at all, and only AES-GCM notices the change.

---

### 🛠️ Technologies and Tools:

To give you the best learning experience, the project uses the following technologies:

| Tool | Description |
| :--- | :--- |
| **Python 3.12+** | Main language of the project. From the standard library, the program uses `base64`, `hashlib` (PBKDF2), `os`, `sys` and `time`. |
| **cryptography** | The only external dependency: it brings AES-GCM, AES-CTR and Argon2id, which do not exist in the standard library. |
| **uv** | Dependency and virtual environment manager: creates the environment, installs `cryptography` and runs the program with a single command. |
| **Terminal** | Interface where the result shows up and the user's choices are typed (CMD, PowerShell or the VS Code/PyCharm terminal). |

The quality tools (Ruff, Mypy and Pytest) are in [Quality and tests](#quality-and-tests). For the reasoning behind each choice, see [docs/stack.md](docs/stack.md) (in Portuguese).

---

### ⚙️ How to run the project locally:

**Prerequisites:** [Python 3.12+](https://www.python.org/downloads/) and [uv](https://docs.astral.sh/uv/getting-started/installation/). To check, run `python --version` and `uv --version`.

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/ryanvmorais/aprenda-com-ryan-morais.git
    cd aprenda-com-ryan-morais/mini_projetos/cofre_de_senhas
    ```
2.  **Run the program:** in the terminal (CMD, PowerShell or the VS Code/PyCharm one), inside the project folder. On the first run, `uv` creates the virtual environment and installs `cryptography` by itself.
    ```bash
    uv run main.py
    ```
3.  **Prefer a double click? Use the shortcut:** on Windows, open `iniciar_cofre.bat`; on Linux/macOS, run `iniciar_cofre.sh` in the terminal. The scripts check that `uv` is installed before opening the vault.

> ⚠️ **Note:** always run it through `uv`. The program needs the `cryptography` package, which Python alone does not bring: `python main.py`, outside the `uv` environment, stops with an import error, and the shortcuts warn and show where to install `uv` when it is missing. The program also detects whether you are on Windows, Linux or macOS to clear the screen the right way. To exit, choose option 6 or press `Ctrl+C` at any time.

---

### Quality and tests

The project has an automated test suite (`pytest`) and a quality gate that runs in CI on every push and every PR:

```bash
# Installs the development dependencies
uv sync

# Lint + import order
uv run ruff check .

# Formatting
uv run ruff format --check .

# Type checking
uv run mypy

# Tests
uv run pytest
```

For the map of each technology in the stack (what it is, why it was chosen, what to study), see [docs/stack.md](docs/stack.md). For the expected behavior of the program and the history of decisions, see [specs/](specs/). For the details of the architecture and conventions, see [CLAUDE.md](CLAUDE.md). These three are in Portuguese.

---

### 📋 Practice activities (Evolution Challenges):

To exercise what you learned, try changing the code and implementing these new features:

1. **🔠 The List with Capitals:** add to the attacker's list each word with a capital first letter, with and without the endings, and see at which guess the password `Girassol123` starts to fall.
   - **What you learn:** building the list with one more loop in the list comprehension and `str.capitalize`, and seeing how each variation multiplies the size of the list and the time of the attack.
2. **⏱️ Calibrated PBKDF2:** find out how many PBKDF2 iterations make a guess as slow as the Argon2id one on your machine, using `medir_palpite` with derivations of several iteration counts.
   - **What you learn:** creating a derivation with another number of iterations without changing the signature of `Derivar` (with a `lambda` or `functools.partial`), and understanding why matching the time still does not match the two: PBKDF2 takes no memory.
3. **🔏 The Tag by Hand:** protect the AES-CTR file with an HMAC-SHA-256 from the `hmac` module, computed over the nonce and the ciphertext with a second key, and refuse the file when the HMAC does not match.
   - **What you learn:** doing in two steps what AES-GCM does in one, comparing the HMACs with `hmac.compare_digest` and understanding why the HMAC key cannot be the same as the cipher's.

---

### 🧭 Keep practicing:

This project is part of a trail of programming logic exercises in Python. After this one, try:

- **[Password Generator in Python](../gerador_de_senhas/README.en.md):** `secrets` and entropy in bits, to draw a master password like Caio's.
- **[Password Strength Checker in Python](../verificador_de_forca_de_senha/README.en.md):** rules, regular expressions and estimated entropy, to see why `girassol123` is near the top of the list.
- **[Cofre de Vidro](https://github.com/ryanvmorais/cofre-de-vidro/blob/main/README.en.md):** the same vaults in the browser, in JavaScript, in the attacker's role, up to level 5.

See all the channel's projects and videos at [aprenda-com-ryan-morais](https://github.com/ryanvmorais/aprenda-com-ryan-morais).

---

### 💡 Any questions or suggestions?

Learning something new has its challenges, but I'm here to walk the path with you! If you found a mistake, had trouble running the program, or thought of an improvement that would make this material even more instructive:

- **Open an [Issue](https://github.com/ryanvmorais/aprenda-com-ryan-morais/issues):** describe your question or suggestion. It is the best way for us to exchange knowledge and help other people who have the same question.
- **Contribute code:** want to propose an improvement? See the step-by-step guide in the repository's [CONTRIBUTING.md](../../CONTRIBUTING.md) (in Portuguese). In this project, the cryptography parameters (the PBKDF2 iterations, the Argon2id memory and passes, the key, salt and IV sizes) are the spec's, and a test checks each constant; the order of the attacker's list makes Dora's password guess 237, and moving a word changes the result of levels 3 and 4 (ADR-5 of the spec); the accounts are made up, with the emails in the `example.com` domain, reserved for examples; and `main.py` does not read or write files, does not use the network and takes nothing from the command line, which a test checks.
- **Email me:** if you prefer something more private, write to [**contato@ryanmorais.com.br**](mailto:contato@ryanmorais.com.br).

I will be very happy to see your progress and get your feedback so we can keep improving our study materials! 🤝

---

### ⚖️ License

This project is under the **MIT License**. That means you can use, copy and modify the code freely, including in your own projects. The license details are in the [LICENSE](LICENSE) file.
