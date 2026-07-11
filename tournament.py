"""
tournament.py
"Tournament Mode" -- simplified for a Streamlit + JSON-file architecture.

A tournament links together N matches (rooms). After each match finishes,
its players' scores are added to a running cumulative total. Once
`num_matches` matches have been recorded, the tournament ends and the
player with the highest cumulative score is the champion.

The host creates the tournament, plays a match under it, then uses
"Start Next Match" to spin up a new room linked to the same tournament
code -- players rejoin with the new room code between matches.
"""

import os

from utils import DATA_DIR, load_json, save_json, generate_room_code, now_ts

TOURN_PATH = os.path.join(DATA_DIR, "tournaments.json")


def create_tournament(host_name: str, num_matches: int = 3) -> str:
    db = load_json(TOURN_PATH, {})
    code = generate_room_code(length=4, existing=db)
    db[code] = {
        "tournament_code": code,
        "host": host_name,
        "created_at": now_ts(),
        "num_matches": num_matches,
        "matches_played": 0,
        "cumulative_scores": {},   # player name -> total points across matches
        "room_codes": [],          # every room that has been played under this tournament
        "status": "active",        # active | finished
        "champion": None,
    }
    save_json(TOURN_PATH, db)
    return code


def get_tournament(tournament_code: str) -> dict | None:
    db = load_json(TOURN_PATH, {})
    return db.get(tournament_code.strip().upper())


def link_room(tournament_code: str, room_code: str) -> None:
    db = load_json(TOURN_PATH, {})
    t = db.get(tournament_code.strip().upper())
    if t:
        t["room_codes"].append(room_code)
        save_json(TOURN_PATH, db)


def record_match_result(tournament_code: str, room: dict) -> dict | None:
    """Call once a room's game has finished, to fold its scores into the tournament."""
    db = load_json(TOURN_PATH, {})
    t = db.get(tournament_code.strip().upper())
    if t is None:
        return None

    for p in room["players"]:
        t["cumulative_scores"][p["name"]] = t["cumulative_scores"].get(p["name"], 0) + p["score"]
    t["matches_played"] += 1

    if t["matches_played"] >= t["num_matches"]:
        t["status"] = "finished"
        if t["cumulative_scores"]:
            t["champion"] = max(t["cumulative_scores"], key=t["cumulative_scores"].get)

    save_json(TOURN_PATH, db)
    return t
