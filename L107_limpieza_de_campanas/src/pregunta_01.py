from pathlib import Path

import pandas as pd


ACTIVITY_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ACTIVITY_DIR / "data"
SUBMISSION_DIR = ACTIVITY_DIR / "submission"
MONTH_NUMBERS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def clean_campaign_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Los datos de una campaña de mercadeo bancario llegaron repartidos en diez
    archivos comprimidos, `data/bank-marketing-campaing-*.csv.gz`, con
    información mezclada del cliente, de la campaña y del contexto económico.
    Su tarea es leerlos directamente desde los archivos comprimidos, sin
    descomprimirlos a mano, y separarlos en tres tablas limpias.

    Guarde cada tabla como un CSV sin comprimir en `submission/`, sin el índice
    de Pandas y con las columnas en el orden indicado:

    1. `client.csv`: `client_id`, `age`, `job`, `marital`, `education`,
       `credit_default` y `mortgage`.
       - En `job`, elimine los puntos y cambie los guiones por guiones bajos.
       - En `education`, cambie los puntos por guiones bajos y deje el valor
         `unknown` como faltante.
       - En `credit_default` y `mortgage`, escriba 1 si el valor es `yes` y 0
         en cualquier otro caso.

    2. `campaign.csv`: `client_id`, `number_contacts`, `contact_duration`,
       `previous_campaign_contacts`, `previous_outcome`, `campaign_outcome` y
       `last_contact_date`.
       - En `previous_outcome`, escriba 1 si el valor es `success` y 0 en
         cualquier otro caso.
       - En `campaign_outcome`, escriba 1 si el valor es `yes` y 0 en
         cualquier otro caso.
       - Construya `last_contact_date` a partir de las columnas `month` y
         `day`, usando el año 2022 y el formato `AAAA-MM-DD`.

    3. `economics.csv`: `client_id`, `cons_price_idx` y
       `euribor_three_months`.

    La función también debe retornar las tres tablas, en el orden `client`,
    `campaign` y `economics`.

    Ejemplo del formato de `campaign.csv`:

        client_id,number_contacts,contact_duration,...,last_contact_date
        0,1,261,...,2022-05-13
        ...
    """

    input_files = sorted(DATA_DIR.glob("bank-marketing-campaing-*.csv.gz"))
    if not input_files:
        raise FileNotFoundError(
            f"No se encontraron archivos de campaña en {DATA_DIR}."
        )

    frames = [
        pd.read_csv(path, index_col=0, compression="gzip")
        for path in input_files
    ]
    dataframe = pd.concat(frames, ignore_index=True)
    dataframe = dataframe.sort_values("client_id").reset_index(drop=True)

    client = dataframe[
        [
            "client_id",
            "age",
            "job",
            "marital",
            "education",
            "credit_default",
            "mortgage",
        ]
    ].copy()
    client["job"] = (
        client["job"]
        .str.replace(".", "", regex=False)
        .str.replace("-", "_", regex=False)
    )
    education = client["education"].str.replace(".", "_", regex=False)
    client["education"] = education.mask(education == "unknown", pd.NA)
    client["credit_default"] = client["credit_default"].eq("yes").astype(int)
    client["mortgage"] = client["mortgage"].eq("yes").astype(int)

    month_numbers = dataframe["month"].map(MONTH_NUMBERS)
    if month_numbers.isna().any():
        unknown_months = dataframe.loc[month_numbers.isna(), "month"].unique()
        raise ValueError(f"Meses de contacto no reconocidos: {unknown_months!r}")

    date_parts = pd.DataFrame(
        {
            "year": 2022,
            "month": month_numbers,
            "day": pd.to_numeric(dataframe["day"], errors="raise"),
        }
    )
    contact_dates = pd.to_datetime(date_parts, errors="raise").dt.strftime(
        "%Y-%m-%d"
    )

    campaign = dataframe[
        [
            "client_id",
            "number_contacts",
            "contact_duration",
            "previous_campaign_contacts",
        ]
    ].copy()
    campaign["previous_outcome"] = (
        dataframe["previous_outcome"].eq("success").astype(int)
    )
    campaign["campaign_outcome"] = (
        dataframe["campaign_outcome"].eq("yes").astype(int)
    )
    campaign["last_contact_date"] = contact_dates

    economics = dataframe[
        ["client_id", "cons_price_idx", "euribor_three_months"]
    ].copy()

    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    client.to_csv(SUBMISSION_DIR / "client.csv", index=False)
    campaign.to_csv(SUBMISSION_DIR / "campaign.csv", index=False)
    economics.to_csv(SUBMISSION_DIR / "economics.csv", index=False)

    return client, campaign, economics
