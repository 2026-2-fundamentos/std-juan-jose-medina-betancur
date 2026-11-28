import csv
import gzip
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Record:
    letter: str
    value: int
    date: str
    codes: tuple[str, ...]
    metrics: tuple[tuple[str, int], ...]


def read_records() -> list[Record]:
    data_file = Path(__file__).resolve().parents[1] / "data" / "data.csv.gz"
    records = []

    with gzip.open(data_file, "rt", encoding="utf-8", newline="") as file:
        for line_number, row in enumerate(csv.reader(file, delimiter="\t"), start=1):
            if len(row) != 5:
                raise ValueError(
                    f"Se esperaban 5 columnas en la línea {line_number}; "
                    f"se encontraron {len(row)}."
                )

            letter, value, date, raw_codes, raw_metrics = row
            metrics = []
            for pair in raw_metrics.split(","):
                try:
                    key, metric_value = pair.split(":", 1)
                except ValueError as error:
                    raise ValueError(
                        f"Métrica inválida en la línea {line_number}: {pair!r}"
                    ) from error
                metrics.append((key, int(metric_value)))

            codes = tuple(raw_codes.split(",")) if raw_codes else ()
            records.append(
                Record(
                    letter=letter,
                    value=int(value),
                    date=date,
                    codes=codes,
                    metrics=tuple(metrics),
                )
            )

    return records
