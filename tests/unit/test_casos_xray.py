"""El CSV de casos para Jira/Xray debe corresponder a las pruebas que existen."""
import csv
import pathlib
import re

import pytest

pytestmark = pytest.mark.unit

ROOT = pathlib.Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "docs" / "jira" / "casos_xray.csv"


def _csv_rows():
    with open(CSV_PATH, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _test_ids():
    ids = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        ids |= {m.upper() for m in re.findall(r"^def test_([a-z]{2}\d{2})_", path.read_text(encoding="utf-8"), re.M)}
    return ids


def test_csv_y_pruebas_tienen_los_mismos_casos():
    assert {r["TCID"] for r in _csv_rows()} == _test_ids()


def test_cada_caso_tiene_resumen_y_cada_paso_resultado_esperado():
    rows = _csv_rows()
    first = {}
    for r in rows:
        first.setdefault(r["TCID"], r)
        assert r["Action"] and r["Expected Result"], f"Paso incompleto en {r['TCID']}"
    assert all(r["Summary"] for r in first.values())
