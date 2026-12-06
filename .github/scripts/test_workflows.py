"""
Testes do que os workflows prometem sobre a auditoria de dependências.

A promessa: a auditoria semanal de cada mini projeto passa pelo filtro que só reprova em
severidade alta, crítica ou desconhecida, e os testes destes scripts entram no check exigido.
Isolamento: os workflows são lidos como texto (sem biblioteca de YAML); nada é executado nem fala
com a rede.
"""

from __future__ import annotations

import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

# A pasta dos workflows, ao lado desta (os testes moram em .github/scripts/).
_WORKFLOWS = Path(__file__).resolve().parents[1] / "workflows"

# ---------------------------------------------------------------------------
# Testes
# ---------------------------------------------------------------------------


def test_a_auditoria_do_lock_passa_pelo_filtro_de_severidade() -> None:
    # O comando longo vem quebrado com `\` no fim da linha; junta antes de procurar.
    texto = re.sub(r" \\\n\s+", " ", (_WORKFLOWS / "pip-audit.yml").read_text(encoding="utf-8"))
    auditorias = [linha for linha in texto.splitlines() if "pip-audit --requirement" in linha]

    # O pip-audit grava o JSON e o filtro decide; sem o filtro, qualquer aviso reprovaria.
    assert len(auditorias) == 1
    assert "--format json --output auditoria.json" in auditorias[0]
    assert (
        'run: uv run --no-project "$GITHUB_WORKSPACE/.github/scripts/auditoria_severidade.py"'
        " auditoria.json" in texto
    )


def test_os_testes_dos_scripts_entram_no_check_exigido() -> None:
    texto = re.sub(r" \\\n\s+", " ", (_WORKFLOWS / "ci.yml").read_text(encoding="utf-8"))

    # O job roda os testes desta pasta, e o "CI concluída" só passa com ele verde.
    assert "pytest -q -p no:cacheprovider .github/scripts" in texto
    assert "needs: [qualidade, impessoalidade, scripts]" in texto
    assert 'test "$SCRIPTS" = "success"' in texto
