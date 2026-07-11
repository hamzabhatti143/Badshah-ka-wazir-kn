"""
chat.py
Lightweight in-game chat. Messages live inside room["chat"] so they sync
through the same JSON file + auto-refresh mechanism as everything else.
"""

from utils import now_ts

MAX_MESSAGES = 50


def send_message(room: dict, player_name: str, text: str) -> None:
    text = text.strip()
    if not text:
        return
    room.setdefault("chat", []).append(
        {"name": player_name, "text": text[:300], "ts": now_ts()}
    )
    room["chat"] = room["chat"][-MAX_MESSAGES:]


def get_messages(room: dict) -> list[dict]:
    return room.get("chat", [])
