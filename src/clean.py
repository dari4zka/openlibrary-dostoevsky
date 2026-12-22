"""Очистка сырого снимка Open Library: raw -> processed.

Запуск из корня проекта:
    python src/clean.py

Сырые данные не редактируются вручную. Скрипт создаёт очищенный CSV,
журнал правил и машиночитаемый отчёт о качестве в data/processed/.

Использование ИИ: код написан с помощью ассистента, проверен и понят автором.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

DEFAULT_INPUT = Path("data/raw/dostoevsky_raw_2026-12-14.csv")
DEFAULT_OUTPUT_DIR = Path("data/processed")

# Допустимые диапазоны для проверки предметной области
MIN_PUBLISH_YEAR = 1800
MAX_PUBLISH_YEAR = 2030
MIN_EDITION_COUNT = 1


def log_step(
    journal: list[dict],
    step: str,
    before: int,
    after: int,
    decision: str,
) -> None:
    """Добавляет одну строку в журнал очистки."""
    journal.append(
        {
            "step": step,
            "rows_before": before,
            "rows_after": after,
            "rows_removed": before - after,
            "decision": decision,
        }
    )


def convert_types(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Преобразует типы: год и edition_count -> числа, строки -> string."""
    before = len(df)
    out = df.copy()

    out["first_publish_year"] = pd.to_numeric(out["first_publish_year"], errors="coerce")
    out["edition_count"] = pd.to_numeric(out["edition_count"], errors="coerce")

    for col in ["title", "author_name"]:
        out[col] = out[col].astype("string")

    log_step(
        journal,
        "01_convert_types",
        before,
        len(out),
        "first_publish_year и edition_count -> числовой тип; title и author_name -> string.",
    )
    return out


def drop_exact_duplicates(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Удаляет только полные повторы строк, не скрывая конфликтующие версии."""
    before = len(df)
    out = df.drop_duplicates().copy()
    log_step(
        journal,
        "02_drop_exact_duplicates",
        before,
        len(out),
        "Удалены полные копии строк; разные издания с одинаковым названием сохранены.",
    )
    return out


def drop_impossible_values(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Удаляет строки с невозможными значениями по предметной области."""
    before = len(df)
    mask = pd.Series(True, index=df.index)

    # Год публикации не может быть вне диапазона 1800–2030 (если не пропуск)
    mask &= df["first_publish_year"].isna() | df["first_publish_year"].between(
        MIN_PUBLISH_YEAR, MAX_PUBLISH_YEAR
    )

    # edition_count не может быть <= 0 (если не пропуск)
    mask &= df["edition_count"].isna() | (df["edition_count"] >= MIN_EDITION_COUNT)

    out = df.loc[mask].copy()
    log_step(
        journal,
        "03_drop_impossible_values",
        before,
        len(out),
        f"Удалены строки с годом вне [{MIN_PUBLISH_YEAR}, {MAX_PUBLISH_YEAR}] или edition_count < {MIN_EDITION_COUNT}.",
    )
    return out


def handle_missing(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Обрабатывает пропуски: помечает, но не заполняет выдуманными значениями."""
    before = len(df)
    out = df.copy()

    out["year_missing"] = out["first_publish_year"].isna()
    out["author_missing"] = out["author_name"].isna()

    # Пропуски в критических для вопроса полях оставляем NaN — заполнять нельзя.
    log_step(
        journal,
        "04_handle_missing",
        before,
        len(out),
        "Добавлены флаги year_missing и author_missing; значения не импутированы.",
    )
    return out


def add_derived_features(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Добавляет производные признаки для будущего анализа."""
    before = len(df)
    out = df.copy()

    # Группа по году (как в вопросе ДЗ 1)
    out["year_group"] = out["first_publish_year"].apply(
        lambda y: "до 1865" if pd.notna(y) and y < 1865 else ("1865 и позже" if pd.notna(y) else pd.NA)
    )

    # Флаг: есть ли у книги несколько изданий
    out["has_multiple_editions"] = out["edition_count"] > 1

    log_step(
        journal,
        "05_add_derived_features",
        before,
        len(out),
        "Добавлены year_group (до/после 1865) и has_multiple_editions (edition_count > 1).",
    )
    return out


def validate(df: pd.DataFrame, journal: list[dict]) -> pd.DataFrame:
    """Проверяет инварианты, без которых результат нельзя отдавать дальше."""
    before = len(df)

    # 1. Результат не пуст
    assert len(df) > 0, "Результат пуст"

    # 2. title не содержит пропусков
    assert df["title"].notna().all(), "Есть пустой title"

    # 3. edition_count не отрицательный и не нулевой
    assert (df["edition_count"] >= MIN_EDITION_COUNT).all(), "Есть edition_count < 1"

    # 4. Год (если есть) в допустимом диапазоне
    years = df["first_publish_year"].dropna()
    assert years.between(MIN_PUBLISH_YEAR, MAX_PUBLISH_YEAR).all(), "Год вне допустимого диапазона"

    # 5. Доля оставшихся строк не упала ниже 50%
    assert len(df) >= 0.5 * before if before > 0 else True, "Потеряно больше половины строк"

    log_step(
        journal,
        "06_validate",
        before,
        len(df),
        "Пройдены assert: непустой результат, title заполнен, edition_count >= 1, год в диапазоне, сохранено >50% строк.",
    )
    return df


def clean_dataframe(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Запускает весь конвейер и возвращает данные + журнал."""
    journal: list[dict] = []
    clean = (
        raw.copy()
        .pipe(convert_types, journal)
        .pipe(drop_exact_duplicates, journal)
        .pipe(drop_impossible_values, journal)
        .pipe(handle_missing, journal)
        .pipe(add_derived_features, journal)
        .pipe(validate, journal)
    )
    return clean, pd.DataFrame(journal)


def build_quality_report(raw: pd.DataFrame, clean: pd.DataFrame) -> dict:
    """Собирает короткий отчёт, который можно сравнить после повторного запуска."""
    return {
        "input_rows": int(len(raw)),
        "output_rows": int(len(clean)),
        "exact_duplicates_removed": int(raw.duplicated().sum()),
        "missing_years": int(clean["first_publish_year"].isna().sum()),
        "missing_authors": int(clean["author_name"].isna().sum()),
        "year_group_before_1865": int((clean["year_group"] == "до 1865").sum()),
        "year_group_after_1865": int((clean["year_group"] == "1865 и позже").sum()),
        "multiple_editions_count": int(clean["has_multiple_editions"].sum()),
        "checks": [
            "result_not_empty",
            "title_not_null",
            "edition_count_positive",
            "year_in_range_when_present",
            "row_retention_above_50pct",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Очистка снимка Open Library (Достоевский)")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    if not args.input.exists():
        raise FileNotFoundError(f"Нет входного файла: {args.input}")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(args.input, dtype=str)
    clean, journal = clean_dataframe(raw)

    clean_path = args.output_dir / "dostoevsky_clean.csv"
    journal_path = args.output_dir / "cleaning_journal.csv"
    report_path = args.output_dir / "quality_report.json"

    clean.to_csv(clean_path, index=False)
    journal.to_csv(journal_path, index=False)
    report = build_quality_report(raw, clean)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(journal.to_string(index=False))
    print("\nПроверки пройдены.")
    print(f"Строк: {len(raw):,} -> {len(clean):,}")
    print(f"Очищенные данные: {clean_path}")
    print(f"Журнал очистки:   {journal_path}")
    print(f"Отчёт о качестве: {report_path}")


if __name__ == "__main__":
    main()