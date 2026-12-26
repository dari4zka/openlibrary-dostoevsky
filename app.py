"""Flask-приложение: одна страница с графиком и одним фильтром."""

from __future__ import annotations

from flask import Flask, Response, abort, render_template, request
import pandas as pd

import config
from myplot import build_chart

app = Flask(__name__)


def load_data() -> pd.DataFrame:
    return pd.read_csv(config.CSV_PATH)


@app.route("/")
def index():
    filter_value = request.args.get("filter", config.DEFAULT_FILTER)
    if filter_value not in config.FILTER_OPTIONS:
        abort(400, description=f"Неизвестный фильтр: {filter_value}")
    html = render_template(
        "index.html",
        page_title=config.PAGE_TITLE,
        page_subtitle=config.PAGE_SUBTITLE,
        filter_label=config.FILTER_LABEL,
        filter_options=config.FILTER_OPTIONS,
        selected=filter_value,
        selected_label=config.FILTER_OPTIONS[filter_value],
        chart_url=f"/chart.png?filter={filter_value}",
        source_note=config.SOURCE_NOTE,
    )
    return Response(html, mimetype="text/html")


@app.route("/chart.png")
def chart():
    filter_value = request.args.get("filter", config.DEFAULT_FILTER)
    if filter_value not in config.FILTER_OPTIONS:
        abort(400, description=f"Неизвестный фильтр: {filter_value}")
    try:
        df = load_data()
        png = build_chart(df, filter_value)
    except Exception as e:
        abort(500, description=str(e))
    return Response(png, mimetype="image/png")


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", status=400, message=getattr(e, "description", "Ошибка запроса")), 400


@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", status=500, message=getattr(e, "description", "Ошибка сервера")), 500


if __name__ == "__main__":
    import os
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)