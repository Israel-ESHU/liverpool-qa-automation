"""Resumen de estabilidad de ejecuciones consecutivas.

Uso (después de correr las repeticiones):
    python -m utils.stability_report reports/diagnostico.log reports/estabilidad.xml
"""
import pathlib
import re
import statistics
import sys
import xml.etree.ElementTree as ET

TRANSITION = re.compile(r"search: transición completa en ([\d.]+)s")
NO_TRANSITION = re.compile(r"search: sin transición tras ([\d.]+)s")
STABLE = re.compile(r"wait_for_results: listado estable en ([\d.]+)s \| (\d+) productos")
READS = re.compile(r"listado: (\d+) lecturas, (\d+) relocalizaciones por stale")
TIMEOUT = re.compile(r"wait_for_results: TIMEOUT")
CHOSEN = re.compile(r"open_product: elegido (\S+)")


def _stats(values):
    if not values:
        return "sin datos"
    return f"n={len(values)} min={min(values):.2f}s prom={statistics.mean(values):.2f}s max={max(values):.2f}s"


def summarize_log(path):
    if not pathlib.Path(path).exists():
        print(f"No existe {path}: corre primero las pruebas.")
        return
    transitions, no_transitions, renders, stale, timeouts, chosen = [], 0, [], 0, 0, []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if m := TRANSITION.search(line):
                transitions.append(float(m[1]))
            elif NO_TRANSITION.search(line):
                no_transitions += 1
            elif m := STABLE.search(line):
                renders.append(float(m[1]))
            elif m := READS.search(line):
                stale += int(m[2])
            elif TIMEOUT.search(line):
                timeouts += 1
            elif m := CHOSEN.search(line):
                chosen.append(m[1])
    print("== Sincronización (diagnostico.log) ==")
    print(f"Transición home -> resultados : {_stats(transitions)}")
    print(f"Búsquedas sin transición      : {no_transitions}")
    print(f"Render estable del listado    : {_stats(renders)}")
    print(f"Timeouts de listado           : {timeouts}")
    print(f"Relocalizaciones por stale    : {stale}")
    if not chosen and not transitions:
        print("AVISO: el log no contiene búsquedas reales; probablemente es de otra corrida (p. ej. pytest -m unit).")
    elif chosen and not any("liverpool.com.mx/tienda/pdp/" in c for c in chosen):
        print("AVISO: los productos abiertos no son de liverpool.com.mx.")
    bad = [c for c in chosen if "bota" not in c.lower()]
    print(f"Productos abiertos            : {len(chosen)} ({len(bad)} sin 'bota' en la URL)")
    for c in bad:
        print(f"   ! {c}")


def summarize_junit(path):
    if not pathlib.Path(path).exists():
        print(f"No existe {path}: la corrida de pytest no llegó a ejecutarse (revisa el error de pytest arriba).")
        return False
    root = ET.parse(path).getroot()
    cases = root.iter("testcase")
    total = failed = skipped = 0
    for case in cases:
        total += 1
        if case.find("failure") is not None or case.find("error") is not None:
            failed += 1
        elif case.find("skipped") is not None:
            skipped += 1
    passed = total - failed - skipped
    rate = (passed / (total - skipped) * 100) if total - skipped else 0
    print("== Resultados (JUnit) ==")
    print(f"Ejecuciones: {total} | pasaron: {passed} | fallaron: {failed} | omitidas: {skipped} | tasa de éxito: {rate:.1f}%")
    return failed == 0


if __name__ == "__main__":
    log_path = sys.argv[1] if len(sys.argv) > 1 else "reports/diagnostico.log"
    summarize_log(log_path)
    if len(sys.argv) > 2 and not summarize_junit(sys.argv[2]):
        sys.exit(1)
