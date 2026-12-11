"""Single-account end-to-end example. Fill config.json first (Lab only)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from musepy.runner import register_one
from musepy.store import Store


def load_config(path="config.json"):
    if not os.path.exists(path):
        raise SystemExit(f"Missing {path}: copy config.example.json first")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    cfg = load_config()
    store = Store(cfg.get("db", "accounts.db"))
    register_one(cfg, store, redeem_code=cfg.get("invite_code", ""))
