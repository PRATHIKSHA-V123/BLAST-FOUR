"""Saves scores and settings to a JSON file (replaces the browser's localStorage)."""
import json
import os
from datetime import date

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blast4_save.json")


def _load():
    try:
        with open(_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


class Store:
    @staticmethod
    def get(key, fallback):
        value = _load().get("b4_" + key)
        return fallback if value is None else value

    @staticmethod
    def set(key, value):
        data = _load()
        data["b4_" + key] = value
        try:
            with open(_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass  # storage blocked: the game still works, scores just aren't saved


def today_key():
    return date.today().isoformat()  # YYYY-MM-DD