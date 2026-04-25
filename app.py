from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request


app = Flask(__name__)
DATA_FILE = Path("humidity_data.json")
MAX_RECORDS = 200


def _read_records() -> list[dict[str, Any]]:
    if not DATA_FILE.exists():
        return []
    try:
        content = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if isinstance(content, list):
            return content
    except json.JSONDecodeError:
        return []
    return []


def _write_records(records: list[dict[str, Any]]) -> None:
    DATA_FILE.write_text(
        json.dumps(records[-MAX_RECORDS:], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _humidity_status(value: float) -> str:
    if value < 30:
        return "偏干"
    if value <= 60:
        return "正常"
    return "偏湿"


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/humidity")
def get_humidity():
    records = _read_records()
    latest = records[-1] if records else None
    return jsonify(
        {
            "latest": latest,
            "records": records[-20:],
        }
    )


@app.post("/api/humidity")
def post_humidity():
    payload = request.get_json(silent=True) or {}
    value = payload.get("humidity")
    if value is None:
        return jsonify({"ok": False, "message": "humidity 字段不能为空"}), 400

    try:
        humidity_value = round(float(value), 2)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "message": "humidity 必须是数字"}), 400

    if not 0 <= humidity_value <= 100:
        return jsonify({"ok": False, "message": "humidity 取值应在 0~100"}), 400

    record = {
        "humidity": humidity_value,
        "status": _humidity_status(humidity_value),
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    records = _read_records()
    records.append(record)
    _write_records(records)
    return jsonify({"ok": True, "record": record})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
