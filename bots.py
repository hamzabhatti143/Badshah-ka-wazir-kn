"""
bots.py
"AI-controlled players when fewer than four players join."

Bots are just regular player entries (so all existing game/scoring logic
works on them unmodified) plus a name tag in room["bots"] so the UI and
the auto-play logic know to act on their behalf.
"""

import random

from utils import now_ts

BOT_NAME_POOL = ["Bot Aria", "Bot Zed", "Bot Nova", "Bot Kai", "Bot Rex", "Bot Luna"]
BOT_AVATAR = "🤖"


def fill_with_bots(room: dict) -> list[str]:
    """
    Fills any empty seats (up to max_players) with AI players.
    Returns the list of bot names that were added.
    """
    existing_names = {p["name"] for p in room["players"]}
    seats_open = room["max_players"] - len(room["players"])
    if seats_open <= 0:
        return []

    available_pool = [n for n in BOT_NAME_POOL if n not in existing_names]
    added = []
    for i in range(seats_open):
        name = available_pool[i] if i < len(available_pool) else f"Bot {random.randint(100, 999)}"
        room["players"].append({"name": name, "role": None, "score": 0, "joined_at": now_ts()})
        room.setdefault("bots", []).append(name)
        room.setdefault("avatars", {})[name] = BOT_AVATAR
        added.append(name)
    return added


def is_bot(room: dict, player_name: str) -> bool:
    return player_name in room.get("bots", [])


def bot_auto_guess(room: dict) -> bool:
    """
    If the current Wazeer is a bot and the room is in the guessing phase,
    auto-submit a random guess immediately. Returns True if it acted.
    Any connected client can trigger this (it's idempotent -- once the
    status flips to "result" the guard at the top of submit_wazeer_guess
    stops a second bot guess from double-firing).
    """
    import game as game_api  # local import avoids a circular import with game.py

    if room["status"] != "guessing":
        return False
    roles = room["round"]["roles"]
    wazeer = next((n for n, r in roles.items() if r == "Wazeer"), None)
    if wazeer is None or not is_bot(room, wazeer):
        return False
    suspect = random.choice(room["round"]["hidden_pair"])
    ok, _ = game_api.submit_wazeer_guess(room, wazeer, suspect)
    return ok
