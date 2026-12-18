"""Reporte de enlaces del listado que llevan a una ficha inexistente, listo para importar a Jira como Bug.

Cada hallazgo agrega una fila a reports/enlaces_rotos.csv (Summary, Issue Type, Priority, Labels, Description),
el formato del importador CSV de Jira. Un mismo enlace se reporta una sola vez por archivo.
"""
import csv
import datetime
import pathlib

REPORT = pathlib.Path(__file__).resolve().parent.parent / "reports" / "enlaces_rotos.csv"
COLUMNS = ["Summary", "Issue Type", "Priority", "Labels", "Description"]


def record(search: str, kind: str, text: str, url: str, evidence: str, detected_by: str,
           path: pathlib.Path | None = None) -> bool:
    """Agrega el enlace roto al reporte. Devuelve False si ese enlace ya estaba reportado."""
    path = path or REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        with open(path, encoding="utf-8", newline="") as fh:
            if any(url in row["Description"] for row in csv.DictReader(fh)):
                return False
    product_id = url.rstrip("/").rsplit("/", 1)[-1]
    when = datetime.datetime.now().strftime("%d-%m-%Y %H:%M")
    description = (
        f"Ambiente: producción, https://www.liverpool.com.mx · Chrome · {when}\n"
        f"Pasos: 1) Buscar \"{search}\". 2) Abrir el resultado {kind} \"{text}\".\n"
        f"Resultado esperado: se abre la ficha del producto.\n"
        f"Resultado obtenido: {url} muestra \"Página no encontrada\".\n"
        f"Evidencia: {evidence}\n"
        f"Detectado por: {detected_by}"
    )
    new_file = not path.exists()
    with open(path, "a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        writer.writerow({
            "Summary": f"Búsqueda \"{search}\": el resultado {kind} {product_id} lleva a \"Página no encontrada\"",
            "Issue Type": "Bug",
            "Priority": "High",
            "Labels": "busqueda 404 enlace-roto",
            "Description": description,
        })
    return True
