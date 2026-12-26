"""Построение графика PNG через Matplotlib + BytesIO.

Использование ИИ: код написан с помощью ассистента, проверен и понят автором.
"""

from __future__ import annotations

import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import config


def _aggregate(df: pd.DataFrame) -> pd.DataFrame:
    agg_map = {"sum": "sum", "mean": "mean", "median": "median", "min": "min", "max": "max"}
    func = agg_map.get(config.AGGREGATION, "mean")
    return df.groupby([config.X_COLUMN, config.FILTER_COLUMN], as_index=False)[config.Y_COLUMN].agg(func)


def build_chart(df: pd.DataFrame, filter_value: str) -> bytes:
    subset = df if filter_value == "all" else df[df[config.FILTER_COLUMN] == filter_value]
    if subset.empty:
        raise ValueError(f"Нет данных для фильтра: {filter_value}")

    data = _aggregate(subset)
    fig, ax = plt.subplots(figsize=(10, 5))

    categories = list(data[config.FILTER_COLUMN].unique())
    x_values = sorted(data[config.X_COLUMN].unique())

    if config.CHART_TYPE == "bar":
        width = 0.8 / max(len(categories), 1)
        for i, cat in enumerate(categories):
            cat_data = data[data[config.FILTER_COLUMN] == cat].set_index(config.X_COLUMN)[config.Y_COLUMN]
            values = [cat_data.get(x, 0) for x in x_values]
            offsets = [j + (i - (len(categories) - 1) / 2) * width for j in range(len(x_values))]
            ax.bar(offsets, values, width=width, label=cat)
        ax.set_xticks(range(len(x_values)))
        ax.set_xticklabels(x_values)
    else:
        for cat in categories:
            cat_data = data[data[config.FILTER_COLUMN] == cat].set_index(config.X_COLUMN)[config.Y_COLUMN]
            values = [cat_data.get(x, 0) for x in x_values]
            ax.plot(x_values, values, marker="o", label=cat)

    ax.set_xlabel(config.X_LABEL)
    ax.set_ylabel(config.Y_LABEL)
    ax.set_title(config.PAGE_TITLE)
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)

    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png", dpi=100)
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()