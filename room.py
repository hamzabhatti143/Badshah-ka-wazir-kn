"""
room.py
Everything related to creating and joining rooms.
A "room" is a dict stored inside data/rooms.json, keyed by room code.
"""

from utils import load_db, save_db, generate_room_code, now_ts

MAX_PLAYERS = 4
DEFAULT_TOTAL_ROUNDS = 5
DEFAULT_AVATAR = "🙂"

GAME_MODES = {
    "classic": {"label": "Classic", "timer_seconds": None},
    "blitz": {"label": "Blitz (20s timer)", "timer_seconds": 20},
    "custom": {"label": "Custom", "timer_seconds": None},  # host configures manually
}


def create_room(
    host_name: str,
    total_rounds: int = DEFAULT_TOTAL_ROUNDS,
    game_mode: str = "classic",
    timer_seconds: int | None = None,
    custom_scoring: dict | None = None,
    avatar: str = DEFAULT_AVATAR,
    tournament_code: str | None = None,
) -> str:
    """
    Create a new room hosted by host_name.
    Returns the generated room code.
    """
    host_name = host_name.strip()
    code = generate_room_code()

    # Blitz mode forces a timer unless the host already set a custom one.
    if game_mode == "blitz" and timer_seconds is None:
        timer_seconds = GAME_MODES["blitz"]["timer_seconds"]

    room = {
        "room_code": code,
        "host": host_name,
        "created_at": now_ts(),
        "max_players": MAX_PLAYERS,
        "total_rounds": total_rounds,
        "current_round": 1,
        "game_mode": game_mode,
        "timer_seconds": timer_seconds,       # seconds allowed for the guess, or None
        "custom_scoring": custom_scoring,      # {"correct": {...}, "wrong": {...}} or None
        "tournament_code": tournament_code,    # links this match to a tournament, or None
        # waiting -> reveal -> guessing -> result -> finished
        "status": "waiting",
        "players": [
            {
                "name": host_name,
                "role": None,
                "score": 0,
                "joined_at": now_ts(),
            }
        ],
        "avatars": {host_name: avatar},
        "bots": [],
        "chat": [],
        "round": {
            "roles": {},
            "revealed_roles": [],
            "chor": None,
            "hidden_pair": [],
            "wazeer_guess": None,
            "guess_correct": None,
            "guess_deadline": None,
        },
        "history": [],
        "winner": None,
        "history_recorded": False,
    }

    db = load_db()
    db[code] = room
    save_db(db)
    return code


def join_room(room_code: str, player_name: str, avatar: str = DEFAULT_AVATAR) -> tuple[bool, str]:
    """
    Attempt to add player_name to room_code.
    Returns (success, message).
    """
    room_code = room_code.strip().upper()
    player_name = player_name.strip()

    if not player_name:
        return False, "Player name can't be empty."

    db = load_db()
    room = db.get(room_code)
    if room is None:
        return False, "Room not found. Double-check the room code."

    if room["status"] != "waiting":
        return False, "This game has already started."

    existing_names = [p["name"].lower() for p in room["players"]]
    if player_name.lower() in existing_names:
        return False, "That name is already taken in this room, pick another."

    if len(room["players"]) >= room["max_players"]:
        return False, "Room is full (4/4 players already joined)."

    room["players"].append(
        {
            "name": player_name,
            "role": None,
            "score": 0,
            "joined_at": now_ts(),
        }
    )
    room.setdefault("avatars", {})[player_name] = avatar
    db[room_code] = room
    save_db(db)
    return True, "Joined successfully!"


def get_room(room_code: str) -> dict | None:
    """Fetch the latest state of a room."""
    if not room_code:
        return None
    db = load_db()
    return db.get(room_code.strip().upper())


def update_room(room_code: str, room: dict) -> None:
    """Persist changes made to a room dict back to disk."""
    db = load_db()
    db[room_code.strip().upper()] = room
    save_db(db)


def is_room_full(room: dict) -> bool:
    return len(room["players"]) >= room["max_players"]


def leave_room(room_code: str, player_name: str) -> None:
    """Optional helper: remove a player before the game has started."""
    db = load_db()
    room = db.get(room_code.strip().upper())
    if not room or room["status"] != "waiting":
        return
    room["players"] = [p for p in room["players"] if p["name"] != player_name]
    db[room_code.strip().upper()] = room
    save_db(db)


def all_rooms() -> dict:
    """Used by the admin dashboard to list every active room."""
    return load_db()


def delete_room(room_code: str) -> None:
    """Used by the admin dashboard to force-remove a room."""
    db = load_db()
    db.pop(room_code.strip().upper(), None)
    save_db(db)
