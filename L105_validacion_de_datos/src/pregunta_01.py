import csv
import gzip
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path


ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "ventas.csv.gz"
REPORT_FILE = ACTIVITY_DIR / "submission" / "data_quality_report.json"
REQUIRED_COLUMNS = {
    "supplier_id",
    "supplier",
    "country",
    "city",
    "purchase_date",
    "amount",
    "discount",
    "weight",
    "units",
    "unit_price",
    "contact_email",
}
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+")


def _normalize_header(header):
    return header.strip().lstrip("\ufeff").strip().lower().replace(" ", "_")


def _is_missing(value):
    stripped = value.strip()
    return not stripped or stripped.upper() == "N/A"


def _is_positive_integer(value):
    try:
        number = Decimal(value)
    except InvalidOperation:
        return False
    return number.is_finite() and number > 0 and number == number.to_integral_value()


def main():
    """
    Antes de limpiar o analizar un conjunto de datos, un analista debe
    documentar qué problemas tiene. En este laboratorio usted no va a limpiar
    `data/ventas.csv.gz`: va a construir un reporte de calidad que deje evidencia
    de sus problemas, tal como están en el archivo.

    Lea `data/ventas.csv.gz` sin modificar sus valores. Para trabajar con los
    encabezados, normalícelos: páselos a minúsculas, elimine los espacios al
    inicio y al final (y cualquier marca BOM) y reemplace los espacios
    internos por `_`. Las columnas requeridas son `supplier_id`, `supplier`,
    `country`, `city`, `purchase_date`, `amount`, `discount`, `weight`,
    `units`, `unit_price` y `contact_email`.

    Escriba el reporte en `submission/data_quality_report.json` con estas
    claves:

    - `row_count`: cantidad de filas de datos.
    - `column_count`: cantidad de columnas.
    - `missing_required_columns`: lista ordenada de columnas requeridas que no
      están en el archivo.
    - `unexpected_columns`: lista ordenada de columnas del archivo que no son
      requeridas.
    - `duplicate_row_count`: cantidad de filas idénticas a una fila anterior.
    - `duplicate_supplier_id_row_count`: cantidad de filas cuyo `supplier_id`
      aparece más de una vez (cuente todas esas filas, no solo las
      repetidas).
    - `missing_value_count_by_column`: diccionario con la cantidad de valores
      faltantes de cada columna. Considere faltantes las celdas vacías y las
      que contienen `N/A`.
    - `invalid_email_count`: cantidad de valores de `contact_email` que no
      tienen la forma `usuario@dominio.extension`.
    - `invalid_unit_count`: cantidad de valores numéricos de `units` que no son
      enteros positivos. Los valores faltantes no se cuentan aquí.
    - `country_values`: lista ordenada de los valores distintos de `country`,
      escritos exactamente como aparecen en el archivo.

    La función también debe retornar el reporte como un diccionario.

    Ejemplo del formato del reporte:

        {
          "row_count": 103,
          "column_count": 11,
          "missing_required_columns": [],
          ...
          "country_values": [" Colombia ", "CO", ...]
        }
    """

    with gzip.open(INPUT_FILE, "rt", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        original_headers = next(reader)
        headers = [_normalize_header(header) for header in original_headers]
        rows = list(reader)

    column_indexes = {column: index for index, column in enumerate(headers)}
    for row_number, row in enumerate(rows, start=2):
        if len(row) != len(headers):
            raise ValueError(
                f"Fila {row_number}: se esperaban {len(headers)} columnas, "
                f"se encontraron {len(row)}."
            )

    seen_rows = set()
    duplicate_row_count = 0
    for row in rows:
        raw_row = tuple(row)
        if raw_row in seen_rows:
            duplicate_row_count += 1
        else:
            seen_rows.add(raw_row)

    if "supplier_id" in column_indexes:
        supplier_ids = [
            row[column_indexes["supplier_id"]]
            for row in rows
        ]
        supplier_id_counts = Counter(supplier_ids)
        duplicate_supplier_id_row_count = sum(
            count for count in supplier_id_counts.values() if count > 1
        )
    else:
        duplicate_supplier_id_row_count = 0

    missing_value_count_by_column = {
        column: sum(_is_missing(row[index]) for row in rows)
        for index, column in enumerate(headers)
    }

    if "contact_email" in column_indexes:
        email_index = column_indexes["contact_email"]
        invalid_email_count = sum(
            not _is_missing(row[email_index])
            and EMAIL_PATTERN.fullmatch(row[email_index]) is None
            for row in rows
        )
    else:
        invalid_email_count = 0

    if "units" in column_indexes:
        units_index = column_indexes["units"]
        invalid_unit_count = sum(
            not _is_missing(row[units_index])
            and not _is_positive_integer(row[units_index])
            for row in rows
        )
    else:
        invalid_unit_count = 0

    if "country" in column_indexes:
        country_values = sorted(
            {row[column_indexes["country"]] for row in rows}
        )
    else:
        country_values = []

    report = {
        "row_count": len(rows),
        "column_count": len(headers),
        "missing_required_columns": sorted(REQUIRED_COLUMNS - set(headers)),
        "unexpected_columns": sorted(set(headers) - REQUIRED_COLUMNS),
        "duplicate_row_count": duplicate_row_count,
        "duplicate_supplier_id_row_count": duplicate_supplier_id_row_count,
        "missing_value_count_by_column": missing_value_count_by_column,
        "invalid_email_count": invalid_email_count,
        "invalid_unit_count": invalid_unit_count,
        "country_values": country_values,
    }

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    return report
