from pathlib import Path

import numpy as np
import pandas as pd


ACTIVITY_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ACTIVITY_DIR / "data"
SUBMISSION_DIR = ACTIVITY_DIR / "submission"
CHANNEL_FILES = {
    "letter": DATA_DIR / "historical_requests_letter.csv.gz",
    "web": DATA_DIR / "historical_requests_web.csv.gz",
}
DAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Una entidad pública recibe peticiones, quejas, reclamos y sugerencias
    (PQRS) por dos canales, la página web y las cartas, y la ley le da 15 días
    hábiles para responder cada una. Su tarea es medir si la entidad cumple
    ese plazo.

    Los archivos `data/historical_requests_web.csv.gz` y
    `data/historical_requests_letter.csv.gz` tienen una fila por solicitud
    recibida entre 2016 y 2021 por cada canal, con su identificador
    (`record_id`), la fecha de entrada (`in_date`), el día de la semana de
    entrada (`day_name`) y la fecha de respuesta (`out_date`). Si `out_date`
    está vacía, la solicitud todavía no ha sido respondida.

    Tenga en cuenta lo siguiente:

    - Algunas solicitudes aparecen repetidas: elimine las filas idénticas
      dentro de cada canal, para contar cada solicitud una sola vez. Las
      filas sin `record_id` son solicitudes válidas.
    - Llame `letter` al canal de las cartas y `web` al de la página web.
    - Los días hábiles de respuesta son los días de lunes a viernes
      posteriores a la fecha de entrada, hasta la fecha de respuesta
      incluida. Por ejemplo, una solicitud que entra un viernes y se responde
      el lunes siguiente tardó 1 día hábil. No considere los festivos.
    - Los días calendario de respuesta son la diferencia entre la fecha de
      respuesta y la de entrada.
    - Una solicitud cumple el plazo si fue respondida en 15 días hábiles o
      menos. Una solicitud pendiente no ha cumplido el plazo.
    - `on_time_rate` es la proporción de solicitudes que cumplen el plazo,
      sobre el total de solicitudes, incluidas las pendientes.
    - Las medianas de días se calculan solamente con las solicitudes
      respondidas.

    Genere tres archivos en `submission/`, sin el índice de Pandas y con las
    columnas en el orden indicado:

    1. `channel_summary.csv`, con una fila por canal, en orden alfabético:
       `channel`, `requests`, `answered`, `pending`,
       `median_business_days` y `on_time_rate`.

    2. `yearly_summary.csv`, con una fila por año de entrada y canal,
       ordenada por año y luego por canal: `year`, `channel`, `requests`,
       `pending` y `on_time_rate`.

    3. `entry_day_summary.csv`, con una fila por día de entrada, de lunes a
       domingo, con los dos canales juntos: `day_name`, `requests`,
       `median_calendar_days` y `median_business_days`.

    Observe en el tercer archivo cómo cambia la lectura del tiempo de
    respuesta según se cuenten días calendario o días hábiles.

    La función también debe retornar las tres tablas, en el mismo orden.

    Ejemplo del formato de `channel_summary.csv`:

        channel,requests,answered,pending,median_business_days,on_time_rate
        letter,28138,...
        ...
    """

    channel_frames = []
    for channel, input_file in CHANNEL_FILES.items():
        channel_data = pd.read_csv(input_file, compression="gzip").drop_duplicates()
        channel_data["channel"] = channel
        channel_frames.append(channel_data)

    dataframe = pd.concat(channel_frames, ignore_index=True)
    dataframe["in_date"] = pd.to_datetime(
        dataframe["in_date"],
        format="%Y-%m-%d",
        errors="raise",
    )
    dataframe["out_date"] = pd.to_datetime(
        dataframe["out_date"],
        format="%Y-%m-%d",
        errors="coerce",
    )
    dataframe["year"] = dataframe["in_date"].dt.year
    dataframe["calendar_days"] = (
        dataframe["out_date"] - dataframe["in_date"]
    ).dt.days

    answered = dataframe["out_date"].notna()
    business_days = pd.Series(pd.NA, index=dataframe.index, dtype="Int64")
    entry_days = dataframe.loc[answered, "in_date"].to_numpy(
        dtype="datetime64[D]"
    )
    response_days = dataframe.loc[answered, "out_date"].to_numpy(
        dtype="datetime64[D]"
    )
    business_days.loc[answered] = np.busday_count(
        entry_days + np.timedelta64(1, "D"),
        response_days + np.timedelta64(1, "D"),
    )
    dataframe["business_days"] = business_days
    dataframe["on_time"] = dataframe["business_days"].le(15).fillna(False)

    channel_summary = (
        dataframe.groupby("channel", as_index=False, sort=True)
        .agg(
            requests=("in_date", "size"),
            answered=("out_date", "count"),
            pending=("out_date", lambda values: values.isna().sum()),
            median_business_days=("business_days", "median"),
            on_time_rate=("on_time", "mean"),
        )[
            [
                "channel",
                "requests",
                "answered",
                "pending",
                "median_business_days",
                "on_time_rate",
            ]
        ]
    )

    yearly_summary = (
        dataframe.groupby(["year", "channel"], as_index=False, sort=True)
        .agg(
            requests=("in_date", "size"),
            pending=("out_date", lambda values: values.isna().sum()),
            on_time_rate=("on_time", "mean"),
        )
        [["year", "channel", "requests", "pending", "on_time_rate"]]
    )

    entry_day_summary = (
        dataframe.groupby("day_name", sort=True)
        .agg(
            requests=("in_date", "size"),
            median_calendar_days=("calendar_days", "median"),
            median_business_days=("business_days", "median"),
        )
        .reindex(DAY_ORDER)
        .rename_axis("day_name")
        .reset_index()
    )

    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    channel_summary.to_csv(
        SUBMISSION_DIR / "channel_summary.csv",
        index=False,
    )
    yearly_summary.to_csv(
        SUBMISSION_DIR / "yearly_summary.csv",
        index=False,
    )
    entry_day_summary.to_csv(
        SUBMISSION_DIR / "entry_day_summary.csv",
        index=False,
    )

    return channel_summary, yearly_summary, entry_day_summary
