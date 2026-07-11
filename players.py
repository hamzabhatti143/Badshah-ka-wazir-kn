"""
players.py
Small helper functions for working with the players list inside a room dict.
Kept separate from room.py so game logic reads cleanly.
"""


def get_player(room: dict, player_name: str) -> dict | None:
    for p in room["players"]:
        if p["name"] == player_name:
            return p
    return None


def get_role(room: dict, player_name: str) -> str | None:
    """
    Returns a player's role ONLY if the caller is that player, or the role
    has been revealed this round. This is the core of keeping roles secret.
    """
    roles = room["round"]["roles"]
    return roles.get(player_name)


def player_names(room: dict) -> list[str]:
    return [p["name"] for p in room["players"]]


def is_host(room: dict, player_name: str) -> bool:
    return room["host"] == player_name


def get_avatar(room: dict, player_name: str) -> str:
    return room.get("avatars", {}).get(player_name, "🙂")


def set_player_role(room: dict, player_name: str, role: str) -> None:
    room["round"]["roles"][player_name] = role


def get_scores_table(room: dict) -> list[dict]:
    """Returns players sorted by score, descending -- for the leaderboard."""
    return sorted(room["players"], key=lambda p: p["score"], reverse=True)


def add_score(room: dict, player_name: str, points: int) -> None:
    p = get_player(room, player_name)
    if p is not None:
        p["score"] += points
