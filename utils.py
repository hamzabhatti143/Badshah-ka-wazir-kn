"""
utils.py
Shared helper functions: JSON read/write (with a simple file lock so
multiple browser tabs/devices don't corrupt the file), room code
generation, and small time helpers.

Generalized to load_json/save_json so other modules (history.py,
tournament.py) can each keep their own JSON "table" under data/,
reusing the same locking logic as the main rooms database.
"""

import json
import os
import random
import time
from contextlib import contextmanager

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DB_PATH = os.path.join(DATA_DIR, "rooms.json")

os.makedirs(DATA_DIR, exist_ok=True)
if not os.path.exists(DB_PATH):
    with open(DB_PATH, "w") as f:
        json.dump({}, f)


@contextmanager
def _file_lock(lock_path: str, timeout: float = 5.0):
    """
    Very small cross-platform-ish lock using a lockfile.
    Good enough for a 4-player hackathon demo (low write frequency).

    NOTE: on Windows, two processes racing to create the same lockfile can
    surface as PermissionError instead of FileExistsError (Windows file
    locking quirk), so both are treated the same way here: back off briefly
    and retry.
    """
    start = time.time()
    acquired = False
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.close(fd)
            acquired = True
            break
        except (FileExistsError, PermissionError):
            if time.time() - start > timeout:
                try:
                    os.remove(lock_path)
                except OSError:
                    pass
                start = time.time()
                time.sleep(0.05)
                continue
            time.sleep(0.05 + random.random() * 0.05)  # jitter avoids lockstep retries
    try:
        yield
    finally:
        if acquired:
            for _ in range(5):
                try:
                    os.remove(lock_path)
                    break
                except PermissionError:
                    time.sleep(0.02)
                except OSError:
                    break


def load_json(path: str, default):
    """Generic JSON loader with locking. Returns `default` if missing/corrupt."""
    with _file_lock(path + ".lock"):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return default


def save_json(path: str, data) -> None:
    """Generic JSON writer with locking."""
    with _file_lock(path + ".lock"):
        with open(path, "w") as f:
            json.dump(data, f, indent=2)


def load_db() -> dict:
    """Load the main rooms database from disk."""
    return load_json(DB_PATH, {})


def save_db(db: dict) -> None:
    """Persist the main rooms database to disk."""
    save_json(DB_PATH, db)


def generate_room_code(length: int = 5, existing: dict | None = None) -> str:
    """
    Generate a unique, human-friendly code (letters + digits, no 0/O/1/I).
    Pass `existing` (a dict of already-used codes) to check uniqueness against
    something other than the rooms database (e.g. tournaments.json).
    """
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    db = existing if existing is not None else load_db()
    while True:
        code = "".join(random.choice(alphabet) for _ in range(length))
        if code not in db:
            return code


def now_ts() -> float:
    return time.time()
