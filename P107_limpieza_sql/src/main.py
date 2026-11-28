import csv
import re
import sqlite3
from datetime import datetime
from pathlib import Path

ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "ventas.csv"
OUTPUT_FILE = ACTIVITY_DIR / "submission" / "ventas.csv"

COLUMNS = [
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
]

DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d.%m.%Y",
    "%m.%d.%Y",
    "%d-%m-%y",
    "%m-%d-%y",
)


def normalize_date(value):
    if value is None or not value.strip():
        raise ValueError("La fecha de compra está vacía.")

    value = value.strip()
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Formato de fecha no reconocido: {value!r}")


def normalize_discount(value):
    if value is None:
        return None

    value = value.strip()
    if not value or value.upper() == "N/A":
        return None

    is_percentage = value.endswith("%")
    if is_percentage:
        value = value[:-1].strip()

    try:
        discount = float(value)
    except ValueError as error:
        raise ValueError(f"Descuento no reconocido: {value!r}") from error

    if is_percentage or discount > 1:
        discount /= 100
    return discount


def normalize_weight(value):
    if value is None or not value.strip() or value.strip().upper() == "N/A":
        return None

    match = re.fullmatch(
        r"([-+]?(?:\d+(?:[.,]\d*)?|[.,]\d+))\s*(g|kg|ton)?",
        value.strip().lower(),
    )
    if match is None:
        raise ValueError(f"Peso no reconocido: {value!r}")

    weight = float(match.group(1).replace(",", "."))
    unit = match.group(2)
    if unit == "g":
        return weight / 1000
    if unit == "ton":
        return weight * 1000
    return weight


def clean_header(value):
    return value.strip().lower().replace(" ", "_")


def main():
    with INPUT_FILE.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        input_headers = reader.fieldnames or []
        normalized_headers = [clean_header(header) for header in input_headers]
        if normalized_headers != COLUMNS:
            raise ValueError(
                f"Columnas de entrada inesperadas: {normalized_headers!r}"
            )
        rows = [
            tuple(row[header] for header in input_headers)
            for row in reader
        ]

    connection = sqlite3.connect(":memory:")
    try:
        connection.create_function("normalize_date", 1, normalize_date)
        connection.create_function("normalize_discount", 1, normalize_discount)
        connection.create_function("normalize_weight", 1, normalize_weight)
        connection.execute(
            """
            CREATE TABLE sales (
                supplier_id TEXT,
                supplier TEXT,
                country TEXT,
                city TEXT,
                purchase_date TEXT,
                amount TEXT,
                discount TEXT,
                weight TEXT,
                units TEXT,
                unit_price TEXT,
                contact_email TEXT
            )
            """
        )
        placeholders = ", ".join("?" for _ in COLUMNS)
        connection.executemany(
            f"INSERT INTO sales VALUES ({placeholders})",
            rows,
        )

        cleaned_rows = connection.execute(
            """
            SELECT
                TRIM(supplier_id),
                TRIM(REPLACE(REPLACE(REPLACE(supplier, '  ', ' '), '  ', ' '), '  ', ' ')),
                CASE UPPER(TRIM(country))
                    WHEN 'CO' THEN 'COL'
                    WHEN 'COLOMBIA' THEN 'COL'
                    ELSE UPPER(TRIM(country))
                END,
                CASE TRIM(city)
                    WHEN 'bogotá' THEN 'Bogotá'
                    WHEN 'BOGOTÁ' THEN 'Bogotá'
                    WHEN 'Bogotá' THEN 'Bogotá'
                    WHEN 'Medellin' THEN 'Medellín'
                    WHEN 'medellín' THEN 'Medellín'
                    WHEN 'MEDELLÍN' THEN 'Medellín'
                    ELSE TRIM(city)
                END,
                normalize_date(purchase_date),
                amount,
                normalize_discount(discount),
                normalize_weight(weight),
                units,
                unit_price,
                contact_email
            FROM sales
            ORDER BY rowid
            """
        ).fetchall()
    finally:
        connection.close()

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(COLUMNS)
        writer.writerows(cleaned_rows)


if __name__ == "__main__":
    main()
