from pathlib import Path

import pandas as pd


ACTIVITY_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = ACTIVITY_DIR / "data" / "superstore_orders.csv.gz"
SUBMISSION_DIR = ACTIVITY_DIR / "submission"
DISCOUNT_BANDS = ["0%", "1%-5%", "6%-10%", "más de 10%"]


def _group_profitability(dataframe, group_columns):
    summary = (
        dataframe.groupby(group_columns, sort=True, observed=True)
        .agg(
            lines=("Profit", "size"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            loss_lines=("Profit", lambda values: values.lt(0).sum()),
            lost_profit=(
                "Profit",
                lambda values: -values[values < 0].sum(),
            ),
        )
        .reset_index()
    )
    summary["profit_margin"] = summary["profit"] / summary["sales"]
    summary["loss_line_rate"] = summary["loss_lines"] / summary["lines"]
    return summary


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Una cadena de suministros de oficina vende mucho, pero la gerencia
    sospecha que parte de esas ventas no deja utilidad. El archivo
    `data/superstore_orders.csv.gz` tiene una fila por línea de pedido, con
    el número de pedido (`Order ID`), las ventas (`Sales`), la utilidad
    (`Profit`), el descuento aplicado (`Discount`, como proporción), el
    segmento del cliente (`Customer Segment`) y la categoría del producto
    (`Product Category`). Una utilidad negativa significa que la línea se
    vendió con pérdida.

    Use estas definiciones:

    - Margen (`profit_margin`): utilidad sobre ventas.
    - Línea con pérdida: una línea cuya utilidad es negativa.
    - `loss_line_rate`: la proporción de líneas con pérdida.
    - `lost_profit`: la suma de las pérdidas de las líneas con pérdida,
      escrita como número positivo.
    - Rango de descuento (`discount_band`): `0%` si no hubo descuento,
      `1%-5%` si fue mayor que 0 y hasta 5 %, `6%-10%` si fue mayor que 5 % y
      hasta 10 %, y `más de 10%` en otro caso.

    Genere tres archivos en `submission/`, sin el índice de Pandas y con las
    columnas en el orden indicado:

    1. `profitability_summary.csv`, con una sola fila: `lines` (cantidad de
       líneas), `orders` (pedidos distintos), `sales`, `profit`,
       `profit_margin`, `loss_lines` (cantidad de líneas con pérdida),
       `loss_line_rate` y `lost_profit`.

    2. `discount_summary.csv`, con una fila por rango de descuento, en el
       orden en que se definieron arriba: `discount_band`, `lines`, `sales`,
       `profit`, `profit_margin`, `loss_line_rate` y `lost_profit`.

    3. `priority_segments.csv`, con los cinco segmentos segmento–categoría
       que más utilidad pierden: `Customer Segment`, `Product Category`,
       `lines`, `sales`, `profit`, `profit_margin` y `lost_profit`. Considere
       solamente segmentos con al menos 100 líneas y ordénelos por
       `lost_profit` de mayor a menor.

    La función también debe retornar las tres tablas, en el mismo orden.

    Ejemplo del formato de `discount_summary.csv`:

        discount_band,lines,sales,profit,profit_margin,loss_line_rate,...
        0%,166,170539.05,29472.3789,0.1728,0.488,...
        ...
    """

    dataframe = pd.read_csv(
        INPUT_FILE,
        sep=";",
        decimal=",",
        compression="gzip",
    )

    discounts = dataframe["Discount"]
    discount_bands = pd.Series("más de 10%", index=dataframe.index)
    discount_bands.loc[discounts.eq(0)] = "0%"
    discount_bands.loc[(discounts > 0) & (discounts <= 0.05)] = "1%-5%"
    discount_bands.loc[(discounts > 0.05) & (discounts <= 0.10)] = "6%-10%"
    dataframe["discount_band"] = pd.Categorical(
        discount_bands,
        categories=DISCOUNT_BANDS,
        ordered=True,
    )

    lines = len(dataframe)
    sales = dataframe["Sales"].sum()
    profit = dataframe["Profit"].sum()
    loss_lines = int(dataframe["Profit"].lt(0).sum())
    profitability_summary = pd.DataFrame(
        [
            {
                "lines": lines,
                "orders": dataframe["Order ID"].nunique(),
                "sales": sales,
                "profit": profit,
                "profit_margin": profit / sales,
                "loss_lines": loss_lines,
                "loss_line_rate": loss_lines / lines,
                "lost_profit": -dataframe.loc[
                    dataframe["Profit"] < 0, "Profit"
                ].sum(),
            }
        ]
    )

    discount_summary = _group_profitability(
        dataframe,
        ["discount_band"],
    )[
        [
            "discount_band",
            "lines",
            "sales",
            "profit",
            "profit_margin",
            "loss_line_rate",
            "lost_profit",
        ]
    ]

    priority_segments = _group_profitability(
        dataframe,
        ["Customer Segment", "Product Category"],
    )
    priority_segments = (
        priority_segments.loc[priority_segments["lines"] >= 100]
        .sort_values("lost_profit", ascending=False, kind="stable")
        .head(5)[
            [
                "Customer Segment",
                "Product Category",
                "lines",
                "sales",
                "profit",
                "profit_margin",
                "lost_profit",
            ]
        ]
        .reset_index(drop=True)
    )

    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    profitability_summary.to_csv(
        SUBMISSION_DIR / "profitability_summary.csv",
        index=False,
    )
    discount_summary.to_csv(
        SUBMISSION_DIR / "discount_summary.csv",
        index=False,
    )
    priority_segments.to_csv(
        SUBMISSION_DIR / "priority_segments.csv",
        index=False,
    )

    return profitability_summary, discount_summary, priority_segments
