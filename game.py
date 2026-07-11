"""
game.py
Core game logic: starting a round, assigning secret roles, running the
reveal/guess/result phases, and advancing between rounds.

Status machine for a room:
  waiting -> reveal -> guessing -> result -> (reveal again next round) -> finished
"""

import random

from players import get_player, player_names
from scoring import score_round, get_winner, ROLES
from utils import now_ts


def start_game(room: dict) -> None:
    """Called once all 4 players have joined and the host hits Start."""
    if len(room["players"]) != room["max_players"]:
        raise ValueError("Need exactly 4 players to start.")
    _start_round(room)


def _start_round(room: dict) -> None:
    """Randomly assigns the 4 roles to the 4 players and opens the reveal phase."""
    names = player_names(room)
    shuffled_roles = ROLES.copy()
    random.shuffle(shuffled_roles)

    roles = dict(zip(names, shuffled_roles))

    badshah = next(n for n, r in roles.items() if r == "Badshah")
    wazeer = next(n for n, r in roles.items() if r == "Wazeer")
    sipahi = next(n for n, r in roles.items() if r == "Sipahi")
    chor = next(n for n, r in roles.items() if r == "Chor")

    room["round"] = {
        "roles": roles,
        "revealed_roles": ["Badshah", "Wazeer"],
        "chor": chor,
        "hidden_pair": [sipahi, chor],  # order shuffled so UI doesn't leak identity
        "wazeer_guess": None,
        "guess_correct": None,
    }
    random.shuffle(room["round"]["hidden_pair"])
    room["status"] = "reveal"


def visible_role_for(room: dict, viewer_name: str, target_name: str) -> str | None:
    """
    What role should `viewer_name` see for `target_name` right now?
    - A player always sees their OWN role.
    - Revealed roles (Badshah/Wazeer) are visible to everyone once assigned.
    - Everything else is hidden ("???") until the result phase.
    """
    roles = room["round"]["roles"]
    target_role = roles.get(target_name)

    if viewer_name == target_name:
        return target_role

    if room["status"] == "result":
        return target_role

    if target_role in room["round"]["revealed_roles"]:
        return target_role

    return None  # hidden


def move_to_guessing(room: dict) -> None:
    """Host/UI calls this after players have seen the reveal, to open the guess."""
    room["status"] = "guessing"
    timer = room.get("timer_seconds")
    room["round"]["guess_deadline"] = (now_ts() + timer) if timer else None


def seconds_remaining(room: dict) -> float | None:
    """Returns seconds left on the guess timer, or None if this room has no timer."""
    deadline = room["round"].get("guess_deadline")
    if deadline is None:
        return None
    return max(0.0, deadline - now_ts())


def is_timer_expired(room: dict) -> bool:
    deadline = room["round"].get("guess_deadline")
    return deadline is not None and now_ts() > deadline


def auto_submit_on_timeout(room: dict) -> bool:
    """
    If the guess timer ran out and nobody has guessed yet, auto-submit a
    random guess on behalf of the Wazeer so the game doesn't stall.
    Returns True if it actually auto-submitted something.
    """
    if room["status"] != "guessing" or not is_timer_expired(room):
        return False
    wazeer = next((n for n, r in room["round"]["roles"].items() if r == "Wazeer"), None)
    if wazeer is None:
        return False
    suspect = random.choice(room["round"]["hidden_pair"])
    ok, _ = submit_wazeer_guess(room, wazeer, suspect)
    return ok


def submit_wazeer_guess(room: dict, wazeer_name: str, suspect_name: str) -> tuple[bool, str]:
    """
    Wazeer picks who they think the Chor is, from the hidden pair.
    Returns (success, message).
    """
    roles = room["round"]["roles"]
    if roles.get(wazeer_name) != "Wazeer":
        return False, "Only the Wazeer can submit a guess."

    if room["status"] != "guessing":
        return False, "It's not the guessing phase right now."

    if suspect_name not in room["round"]["hidden_pair"]:
        return False, "You can only choose between the two hidden players."

    guess_correct = suspect_name == room["round"]["chor"]
    room["round"]["wazeer_guess"] = suspect_name
    room["round"]["guess_correct"] = guess_correct

    round_scores = score_round(room, guess_correct)

    room["history"].append(
        {
            "round": room["current_round"],
            "roles": dict(room["round"]["roles"]),
            "wazeer_guess": suspect_name,
            "actual_chor": room["round"]["chor"],
            "guess_correct": guess_correct,
            "round_scores": round_scores,
        }
    )

    room["status"] = "result"
    return True, "Guess submitted."


def advance_round(room: dict) -> None:
    """
    Called from the Result screen's 'Continue' button.
    Either starts the next round or ends the game.
    """
    if room["current_round"] >= room["total_rounds"]:
        room["status"] = "finished"
        room["winner"] = get_winner(room)["name"]
    else:
        room["current_round"] += 1
        _start_round(room)


def reset_game(room: dict) -> None:
    """Restart with the same players and room code, scores back to zero."""
    for p in room["players"]:
        p["score"] = 0
    room["current_round"] = 1
    room["history"] = []
    room["winner"] = None
    room["status"] = "waiting"
    room["round"] = {
        "roles": {},
        "revealed_roles": [],
        "chor": None,
        "hidden_pair": [],
        "wazeer_guess": None,
        "guess_correct": None,
    }
