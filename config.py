import os

CSV_PATH = os.getenv("DATA_FILE", "data/dostoevsky_flask.csv")

X_COLUMN = "decade"
Y_COLUMN = "mean_editions"
FILTER_COLUMN = "year_group"

FILTER_OPTIONS = {
    "all": "Обе группы",
    "before_1865": "До 1865 года",
    "after_1865": "1865 год и позже",
}
DEFAULT_FILTER = "all"

CHART_TYPE = "bar"
AGGREGATION = "mean"
X_IS_DATE = False

PAGE_TITLE = "Книги Достоевского: издания по десятилетиям"
PAGE_SUBTITLE = "Open Library · 487 записей после очистки"
FILTER_LABEL = "Выберите период"
X_LABEL = "Десятилетие первой публикации"
Y_LABEL = "Среднее число изданий"
SOURCE_NOTE = "Источник: Open Library Search API (openlibrary.org)"