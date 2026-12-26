"""Проверка корректности настроек config.py и CSV."""

import sys
from pathlib import Path

import pandas as pd

import config


def check():
    errors = []
    if not Path(config.CSV_PATH).exists():
        errors.append(f"CSV не найден: {config.CSV_PATH}")
    else:
        df = pd.read_csv(config.CSV_PATH)
        for col in [config.X_COLUMN, config.Y_COLUMN, config.FILTER_COLUMN]:
            if col not in df.columns:
                errors.append(f"Нет колонки: {col}")
        if config.FILTER_COLUMN in df.columns:
            actual = set(df[config.FILTER_COLUMN].unique())
            allowed = set(config.FILTER_OPTIONS.keys()) - {"all"}
            if not actual.issubset(allowed):
                errors.append(f"Значения фильтра {actual} не все в FILTER_OPTIONS: {allowed}")
        if config.DEFAULT_FILTER not in config.FILTER_OPTIONS:
            errors.append("DEFAULT_FILTER отсутствует в FILTER_OPTIONS")
    if errors:
        print("Ошибки:")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("OK: настройки и CSV корректны.")


if __name__ == "__main__":
    check()