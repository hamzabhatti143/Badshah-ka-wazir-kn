"""
scoring.py
Implements the default scoring table from the assignment brief.
Feel free to tweak POINTS_CORRECT / POINTS_WRONG for a custom scoring system --
that's explicitly allowed as long as it stays fair.
"""

ROLES = ["Badshah", "Wazeer", "Sipahi", "Chor"]

# Points awarded when the Wazeer guesses the Chor CORRECTLY
POINTS_CORRECT = {
    "Badshah": 100,
    "Wazeer": 80,
    "Sipahi": 50,
    "Chor": 0,
}

# Points awarded when the Wazeer guesses WRONG
POINTS_WRONG = {
    "Badshah": 100,
    "Wazeer": -20,
    "Sipahi": 50,
    "Chor": 120,
}


def score_round(room: dict, guess_correct: bool) -> dict:
    """
    Applies points to every player in room['players'] based on their role
    this round and whether the Wazeer's guess was correct.
    Returns a dict of {player_name: points_awarded_this_round} for display.

    If the room has a custom scoring table (room["custom_scoring"] =
    {"correct": {...}, "wrong": {...}}), that overrides the defaults --
    this is what powers the "Custom Point Systems" game mode.
    """
    custom = room.get("custom_scoring")
    if custom:
        table = custom["correct"] if guess_correct else custom["wrong"]
    else:
        table = POINTS_CORRECT if guess_correct else POINTS_WRONG
    roles = room["round"]["roles"]
    round_scores = {}

    for player in room["players"]:
        role = roles.get(player["name"])
        points = table.get(role, 0)
        player["score"] += points
        round_scores[player["name"]] = points

    return round_scores


def get_winner(room: dict) -> dict:
    """Returns the player dict with the highest score. Ties go to whoever is first."""
    return max(room["players"], key=lambda p: p["score"])
