import re
from pathlib import Path

import pandas as pd


REPORT_FILE = Path(__file__).resolve().parents[1] / "data" / "clusters_report.txt"
CLUSTER_ROW = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(\d+,\d+)\s+%\s+(.*?)\s*$"
)


def pregunta_01():
    """
    El archivo `data/clusters_report.txt` es un reporte de clústeres de
    palabras clave pensado para ser leído por una persona, no por un programa:
    los encabezados ocupan varias líneas, las columnas están alineadas con
    espacios y la lista de palabras clave de un clúster continúa en las líneas
    siguientes.

    Su tarea es convertir ese reporte en un DataFrame de Pandas con una fila
    por clúster y las columnas:

    - `cluster`: número del clúster, como entero.
    - `cantidad_de_palabras_clave`: como entero.
    - `porcentaje_de_palabras_clave`: como número decimal; por ejemplo, el
      texto `15,9 %` debe quedar como `15.9`.
    - `principales_palabras_clave`: todas las palabras clave del clúster en un
      solo texto, separadas por una coma y un único espacio.

    Retorne el DataFrame.

    Ejemplo del formato de la respuesta (se omite la última columna):

           cluster  cantidad_de_palabras_clave  porcentaje_de_palabras_clave
        0        1                         105                          15.9
        1        2                         102                          15.4
        ...
    """

    clusters = []
    current_cluster = None

    with REPORT_FILE.open(encoding="utf-8") as report:
        for line in report:
            match = CLUSTER_ROW.match(line)
            if match:
                if current_cluster is not None:
                    clusters.append(current_cluster)
                cluster, count, percentage, keywords = match.groups()
                current_cluster = {
                    "cluster": int(cluster),
                    "cantidad_de_palabras_clave": int(count),
                    "porcentaje_de_palabras_clave": float(
                        percentage.replace(",", ".")
                    ),
                    "keyword_lines": [keywords],
                }
            elif current_cluster is not None and line.strip():
                current_cluster["keyword_lines"].append(line)

    if current_cluster is not None:
        clusters.append(current_cluster)

    rows = []
    for cluster in clusters:
        keywords = re.sub(
            r"\s+",
            " ",
            " ".join(cluster.pop("keyword_lines")),
        ).strip()
        if keywords.endswith("."):
            keywords = keywords[:-1]
        rows.append({**cluster, "principales_palabras_clave": keywords})

    return pd.DataFrame(
        rows,
        columns=[
            "cluster",
            "cantidad_de_palabras_clave",
            "porcentaje_de_palabras_clave",
            "principales_palabras_clave",
        ],
    )
