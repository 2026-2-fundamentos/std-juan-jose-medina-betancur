import pandas as pd


from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import PercentFormatter


ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "sales.csv.gz"
SUBMISSION_DIR = ACTIVITY_DIR / "submission"


def build_cohort_analysis() -> pd.DataFrame:
    """
    Una tienda quiere saber si sus clientes vuelven a comprar después de su
    primera compra. Para responder, agrupe a los clientes en cohortes según
    el mes de su primera compra y mida, mes a mes, qué proporción de cada
    cohorte vuelve a comprar. Use `data/sales.csv.gz`, que tiene una fila por
    orden con su cliente (`CustomerID`) y su fecha (`OrderDate`).

    Use estas definiciones:

    - `cohort_month`: el mes de la primera compra del cliente, escrito como
      `AAAA-MM`.
    - `period_index`: los meses transcurridos desde `cohort_month`; es 0 en el
      mes de la primera compra, 1 en el mes siguiente, y así sucesivamente.
    - `active_customers`: la cantidad de clientes distintos de la cohorte que
      compraron en ese período.
    - `cohort_size`: la cantidad de clientes de la cohorte, es decir, sus
      clientes activos en el período 0.
    - `retention_rate`: `active_customers` sobre `cohort_size`.

    Genere dos archivos en `submission/`:

    1. `cohort_retention.csv`, sin el índice de Pandas, con las columnas
       `cohort_month`, `period_index`, `active_customers`, `cohort_size` y
       `retention_rate`, y una fila por cada combinación cohorte–período
       observada, ordenadas por cohorte y período.

    2. `cohort_retention_heatmap.png`, un mapa de calor de `retention_rate`
       con una fila por cohorte (eje vertical) y una columna por período
       (eje horizontal). Muestre los valores como porcentajes. Los períodos
       que todavía no se pueden observar para una cohorte no significan
       retención cero: déjelos vacíos en el mapa.

    La función también debe retornar la tabla de retención.

    Ejemplo del formato de `cohort_retention.csv`:

        cohort_month,period_index,active_customers,cohort_size,retention_rate
        2022-01,0,100,100,1.0
        2022-01,1,26,100,0.26
        ...
    """

    dataframe = pd.read_csv(INPUT_FILE, compression="gzip")
    dataframe["order_month"] = pd.to_datetime(
        dataframe["OrderDate"],
        errors="raise",
    ).dt.to_period("M")
    dataframe["cohort_month"] = dataframe.groupby("CustomerID")[
        "order_month"
    ].transform("min")
    dataframe["period_index"] = (
        (dataframe["order_month"].dt.year - dataframe["cohort_month"].dt.year)
        * 12
        + dataframe["order_month"].dt.month
        - dataframe["cohort_month"].dt.month
    )

    cohort_sizes = dataframe.groupby("cohort_month")["CustomerID"].nunique()
    retention = (
        dataframe.groupby(["cohort_month", "period_index"])["CustomerID"]
        .nunique()
        .rename("active_customers")
        .reset_index()
        .sort_values(["cohort_month", "period_index"])
        .reset_index(drop=True)
    )
    retention["cohort_size"] = retention["cohort_month"].map(cohort_sizes)
    retention["retention_rate"] = (
        retention["active_customers"] / retention["cohort_size"]
    )
    retention["cohort_month"] = retention["cohort_month"].astype(str)
    retention = retention[
        [
            "cohort_month",
            "period_index",
            "active_customers",
            "cohort_size",
            "retention_rate",
        ]
    ]

    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    retention.to_csv(SUBMISSION_DIR / "cohort_retention.csv", index=False)

    heatmap_data = retention.pivot(
        index="cohort_month",
        columns="period_index",
        values="retention_rate",
    ).sort_index()
    figure, axis = plt.subplots(
        figsize=(max(8, len(heatmap_data.columns) * 1.15), 5)
    )
    sns.heatmap(
        heatmap_data,
        annot=True,
        fmt=".0%",
        mask=heatmap_data.isna(),
        vmin=0,
        vmax=1,
        cmap="YlGnBu",
        linewidths=0.5,
        cbar_kws={"format": PercentFormatter(1)},
        ax=axis,
    )
    axis.set_title("Retención de clientes por cohorte")
    axis.set_xlabel("Meses desde la primera compra")
    axis.set_ylabel("Cohorte de primera compra")
    figure.tight_layout()
    figure.savefig(
        SUBMISSION_DIR / "cohort_retention_heatmap.png",
        bbox_inches="tight",
        dpi=150,
    )
    plt.close(figure)

    return retention
