from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request


app = Flask(__name__)
DATA_FILE = Path("humidity_data.json")
CONFIG_FILE = Path("config.json")
MAX_RECORDS = 200

DEFAULT_LOWER_THRESHOLD = 30.0
DEFAULT_UPPER_THRESHOLD = 60.0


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


def _read_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return {
            "lower_threshold": DEFAULT_LOWER_THRESHOLD,
            "upper_threshold": DEFAULT_UPPER_THRESHOLD,
        }
    try:
        content = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        if isinstance(content, dict):
            return {
                "lower_threshold": content.get("lower_threshold", DEFAULT_LOWER_THRESHOLD),
                "upper_threshold": content.get("upper_threshold", DEFAULT_UPPER_THRESHOLD),
            }
    except json.JSONDecodeError:
        pass
    return {
        "lower_threshold": DEFAULT_LOWER_THRESHOLD,
        "upper_threshold": DEFAULT_UPPER_THRESHOLD,
    }


def _write_config(config: dict[str, Any]) -> None:
    CONFIG_FILE.write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _humidity_status(value: float, lower_threshold: float, upper_threshold: float) -> str:
    if value < lower_threshold:
        return "偏干"
    if value <= upper_threshold:
        return "正常"
    return "偏湿"


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/humidity")
def get_humidity():
    records = _read_records()
    config = _read_config()
    latest = records[-1] if records else None
    return jsonify(
        {
            "latest": latest,
            "records": records[-100:],
            "config": config,
        }
    )


@app.get("/api/config")
def get_config():
    config = _read_config()
    return jsonify(config)


@app.post("/api/config")
def post_config():
    payload = request.get_json(silent=True) or {}
    lower_threshold = payload.get("lower_threshold")
    upper_threshold = payload.get("upper_threshold")

    if lower_threshold is None or upper_threshold is None:
        return jsonify({"ok": False, "message": "lower_threshold 和 upper_threshold 都不能为空"}), 400

    try:
        lower_threshold = float(lower_threshold)
        upper_threshold = float(upper_threshold)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "message": "阈值必须是数字"}), 400

    if not 0 <= lower_threshold < upper_threshold <= 100:
        return jsonify({"ok": False, "message": "阈值范围应满足 0 ≤ 下限 < 上限 ≤ 100"}), 400

    config = {
        "lower_threshold": lower_threshold,
        "upper_threshold": upper_threshold,
    }
    _write_config(config)
    return jsonify({"ok": True, "config": config})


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

    config = _read_config()
    record = {
        "humidity": humidity_value,
        "status": _humidity_status(humidity_value, config["lower_threshold"], config["upper_threshold"]),
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    records = _read_records()
    records.append(record)
    _write_records(records)
    return jsonify({"ok": True, "record": record, "config": config})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
