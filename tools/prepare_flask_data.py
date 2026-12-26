"""Подготовка агрегированного CSV для Flask-шаблона (ДЗ 4).

Читает data/processed/dostoevsky_clean.csv, группирует по десятилетиям
и year_group, считает среднее edition_count и количество книг.
Сохраняет data/dostoevsky_flask.csv для отображения в Flask.

Запуск из корня проекта:
    python tools/prepare_flask_data.py
"""

from pathlib import Path

import pandas as pd

INPUT = Path("data/processed/dostoevsky_clean.csv")
OUTPUT = Path("data/dostoevsky_flask.csv")


def prepare(input_path: Path = INPUT, output_path: Path = OUTPUT) -> None:
    df = pd.read_csv(input_path)

    # Оставляем только строки с известным годом и edition_count
    df = df.dropna(subset=["first_publish_year", "edition_count"]).copy()
    df["first_publish_year"] = df["first_publish_year"].astype(int)

    # Десятилетие: 1859 -> 1850, 1865 -> 1860
    df["decade"] = (df["first_publish_year"] // 10) * 10

    # Категория фильтра
    df["year_group"] = df["first_publish_year"].apply(
        lambda y: "before_1865" if y < 1865 else "after_1865"
    )

    # Агрегация: среднее edition_count и число книг
    agg = (
        df.groupby(["decade", "year_group"], as_index=False)
        .agg(
            mean_editions=("edition_count", "mean"),
            books_count=("edition_count", "count"),
        )
        .sort_values(["decade", "year_group"])
    )
    agg["mean_editions"] = agg["mean_editions"].round(2)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    agg.to_csv(output_path, index=False)
    print(f"Сохранено: {output_path} ({len(agg)} строк)")
    print(agg.head(10).to_string(index=False))


if __name__ == "__main__":
    prepare()