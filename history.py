"""
history.py
Persists finished games to data/history.json (separate from rooms.json,
which only holds *active* rooms) and computes aggregate stats from it.
This powers: Leaderboard History, Match History, and the Statistics Dashboard.
"""

import os

from utils import DATA_DIR, load_json, save_json, now_ts

HISTORY_PATH = os.path.join(DATA_DIR, "history.json")


def record_match(room: dict) -> None:
    """
    Archives a finished room's result. Safe to call multiple times --
    room["history_recorded"] guards against duplicate entries across reruns.
    """
    if room.get("history_recorded") or room["status"] != "finished":
        return

    db = load_json(HISTORY_PATH, {})
    entry_id = f"{room['room_code']}_{int(now_ts())}"
    db[entry_id] = {
        "room_code": room["room_code"],
        "finished_at": now_ts(),
        "game_mode": room.get("game_mode", "classic"),
        "total_rounds": room["total_rounds"],
        "winner": room["winner"],
        "players": [{"name": p["name"], "score": p["score"]} for p in room["players"]],
    }
    save_json(HISTORY_PATH, db)
    room["history_recorded"] = True


def all_matches(limit: int = 30) -> list[dict]:
    """Most recent finished matches first."""
    db = load_json(HISTORY_PATH, {})
    matches = sorted(db.values(), key=lambda m: m["finished_at"], reverse=True)
    return matches[:limit]


def player_stats() -> dict:
    """
    Returns {player_name: {games, wins, total_score, avg_score, win_rate}}
    computed across every recorded match. Used by the Statistics Dashboard.
    """
    db = load_json(HISTORY_PATH, {})
    stats: dict[str, dict] = {}

    for match in db.values():
        for p in match["players"]:
            s = stats.setdefault(p["name"], {"games": 0, "wins": 0, "total_score": 0})
            s["games"] += 1
            s["total_score"] += p["score"]
            if p["name"] == match["winner"]:
                s["wins"] += 1

    for s in stats.values():
        s["avg_score"] = round(s["total_score"] / s["games"], 1) if s["games"] else 0
        s["win_rate"] = round(100 * s["wins"] / s["games"], 1) if s["games"] else 0

    return stats
