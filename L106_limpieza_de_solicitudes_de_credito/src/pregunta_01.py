import re
import unicodedata
from pathlib import Path

import pandas as pd


ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "solicitudes_de_credito.csv.gz"
OUTPUT_FILE = ACTIVITY_DIR / "submission" / "solicitudes_de_credito.csv"
OUTPUT_COLUMNS = [
    "sexo",
    "tipo_de_emprendimiento",
    "idea_negocio",
    "barrio",
    "estrato",
    "comuna_ciudadano",
    "fecha_de_beneficio",
    "monto_del_credito",
    "línea_credito",
]
TEXT_COLUMNS = [
    "sexo",
    "tipo_de_emprendimiento",
    "idea_negocio",
    "barrio",
    "línea_credito",
]


def _replace_missing(value):
    if value.strip().upper() in {"", "N/A"}:
        return pd.NA
    return value


def _normalize_text(value):
    if pd.isna(value):
        return pd.NA

    normalized = unicodedata.normalize("NFKD", value.lower())
    normalized = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )
    normalized = normalized.replace("-", " ")
    return re.sub(r"\s+", " ", normalized).strip()


def _parse_amount(value):
    if pd.isna(value):
        return pd.NA

    normalized = re.sub(r"\.00$", "", value.strip())
    digits = re.sub(r"\D", "", normalized)
    if not digits:
        return pd.NA
    return int(digits)


def pregunta_01():
    """
    El archivo `data/solicitudes_de_credito.csv.gz` contiene las solicitudes de
    un programa de crédito, pero llegó sucio: tiene una columna de índice que
    no pertenece a los datos, registros duplicados, registros incompletos y
    valores que representan lo mismo escritos de formas distintas en los
    campos de texto, las fechas, el estrato y el monto.

    Su tarea es limpiarlo y guardar el resultado en
    `submission/solicitudes_de_credito.csv`, usando punto y coma (`;`) como
    separador y sin el índice de Pandas.

    El archivo limpio debe cumplir lo siguiente:

    - Contiene solamente las nueve columnas `sexo`, `tipo_de_emprendimiento`,
      `idea_negocio`, `barrio`, `estrato`, `comuna_ciudadano`,
      `fecha_de_beneficio`, `monto_del_credito` y `línea_credito`, en ese
      orden.
    - Los campos de texto están en minúsculas y sus palabras separadas por
      espacios.
    - `estrato` y `monto_del_credito` son números enteros, sin símbolos ni
      separadores de miles.
    - Todas las fechas de `fecha_de_beneficio` usan un mismo formato, por
      ejemplo `AAAA-MM-DD`.
    - No hay registros incompletos. La única excepción es
      `comuna_ciudadano`: sus valores faltantes son parte de los datos
      originales y deben conservarse.
    - No hay registros duplicados.

    Ejemplo del formato del archivo:

        sexo;tipo_de_emprendimiento;idea_negocio;barrio;estrato;...
        femenino;comercio;almacen de ropa en;los cerros el vergel;2;...
        ...
    """

    dataframe = pd.read_csv(
        INPUT_FILE,
        sep=";",
        index_col=0,
        dtype=str,
        keep_default_na=False,
        compression="gzip",
    )
    dataframe.columns = (
        dataframe.columns.str.strip().str.lower().str.replace(" ", "_")
    )

    for column in dataframe.columns:
        dataframe[column] = dataframe[column].map(_replace_missing)

    for column in TEXT_COLUMNS:
        dataframe[column] = dataframe[column].map(_normalize_text)

    dataframe["estrato"] = pd.to_numeric(
        dataframe["estrato"].str.strip(),
        errors="coerce",
    ).astype("Int64")
    dataframe["comuna_ciudadano"] = pd.to_numeric(
        dataframe["comuna_ciudadano"].str.strip(),
        errors="coerce",
    ).astype("Int64")
    dataframe["monto_del_credito"] = dataframe["monto_del_credito"].map(
        _parse_amount
    ).astype("Int64")

    date_values = dataframe["fecha_de_beneficio"].str.strip()
    parsed_dates = pd.to_datetime(
        date_values,
        format="%d/%m/%Y",
        errors="coerce",
    )
    for date_format in ("%Y-%m-%d", "%Y/%m/%d"):
        parsed_dates = parsed_dates.fillna(
            pd.to_datetime(date_values, format=date_format, errors="coerce")
        )

    invalid_dates = dataframe["fecha_de_beneficio"].notna() & parsed_dates.isna()
    if invalid_dates.any():
        raise ValueError("Hay fechas de beneficio con un formato no reconocido.")
    dataframe["fecha_de_beneficio"] = parsed_dates.dt.strftime("%Y-%m-%d")

    dataframe = dataframe.dropna(
        subset=[
            column
            for column in OUTPUT_COLUMNS
            if column != "comuna_ciudadano"
        ]
    )
    dataframe = dataframe[OUTPUT_COLUMNS].drop_duplicates().reset_index(drop=True)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(OUTPUT_FILE, sep=";", index=False)
    return dataframe
