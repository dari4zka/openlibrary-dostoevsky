"""
Сборщик данных из Open Library Search API.
ДЗ 2: собирает сырой снимок книг Достоевского и сохраняет в CSV.
Использование ИИ: код написан с помощью ассистента, проверен и понят автором.
"""

import time
from pathlib import Path

import pandas as pd
import requests

# === НАСТРОЙКИ ===
API_URL = "https://openlibrary.org/search.json"
QUERY = "Dostoevsky"
LIMIT = 100          # записей на страницу
MAX_PAGES = 5        # максимум страниц (500 записей)
SLEEP_SECONDS = 1.5  # пауза между запросами
TIMEOUT = 10         # таймаут на запрос, сек
FIELDS = "title,first_publish_year,edition_count,author_name"

# Папка для сохранения (data/raw относительно корня проекта)
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "raw"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_json(url, params=None):
    """
    Делает GET-запрос, проверяет HTTP-ответ и возвращает JSON.
    timeout защищает от зависания, raise_for_status ловит 4xx/5xx.
    """
    response = requests.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def collect_pages(max_pages=MAX_PAGES, limit=LIMIT):
    """
    Собирает данные постранично из Open Library Search API.
    Каждая страница — offset + limit записей.
    Между запросами делает паузу time.sleep.
    """
    all_docs = []
    for page in range(max_pages):
        offset = page * limit
        params = {
            "q": QUERY,
            "limit": limit,
            "offset": offset,
            "fields": FIELDS,
        }
        print(f"Запрашиваю страницу {page + 1}/{max_pages} (offset={offset})...")
        try:
            data = get_json(API_URL, params=params)
        except requests.exceptions.RequestException as e:
            print(f"  Ошибка сети на странице {page + 1}: {e}. Останавливаю сбор.")
            break

        docs = data.get("docs", [])
        if not docs:
            print("  Записей больше нет, останавливаю.")
            break

        all_docs.extend(docs)
        print(f"  Получено {len(docs)} записей, всего: {len(all_docs)}")

        # Пауза между запросами, чтобы не нагружать API
        if page < max_pages - 1:
            time.sleep(SLEEP_SECONDS)

    return all_docs


def save_raw(docs):
    """
    Сохраняет сырой снимок в CSV с датой в имени файла.
    Повторный запуск создаст новый файл с новой датой.
    """
    df = pd.DataFrame(docs)
    date_str = time.strftime("%Y-%m-%d")
    output_path = OUTPUT_DIR / f"dostoevsky_raw_{date_str}.csv"
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Снимок сохранён: {output_path} ({len(df)} строк)")
    return output_path


if __name__ == "__main__":
    print("Начинаю сбор данных из Open Library...")
    docs = collect_pages()
    if docs:
        save_raw(docs)
    else:
        print("Данные не собраны.")