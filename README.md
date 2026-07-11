# 👑 Badshah Ka Wazeer Kon — Digital Multiplayer Game

A web-based, 4-player version of the classic Pakistani role-guessing game,
built with **Python + Streamlit**. Four players join the same Room Code from
their own devices and play in real time.

## How it works (game rules)

1. **Create/Join** — one player creates a room and gets a Room Code; three
   others join with that code. Game auto-starts once 4/4 have joined.
2. **Role Assignment** — each player is secretly and randomly given one role:
   `Badshah`, `Wazeer`, `Sipahi`, `Chor`.
3. **Reveal Phase** — `Badshah` and `Wazeer` become visible to everyone.
   `Sipahi` and `Chor` stay hidden.
4. **Guessing Phase** — only the `Wazeer` picks which of the remaining two
   hidden players is the `Chor`.
5. **Result Phase** — all roles are revealed, the guess is scored, and the
   scoreboard updates.
6. **Next Round** — repeats for `total_rounds` (default 5).
7. **Winner** — highest total score after all rounds wins.

### Scoring (default)

| Role    | Wazeer guesses correctly | Wazeer guesses wrong |
|---------|---------------------------|------------------------|
| Badshah | +100                      | +100                   |
| Wazeer  | +80                       | -20                    |
| Sipahi  | +50                       | +50                    |
| Chor    | 0                         | +120                   |

You can change these in `scoring.py` (`POINTS_CORRECT` / `POINTS_WRONG`).

## Project structure

```
Badshah-Ka-Wazeer-Kon/
├── app.py            # Streamlit UI + screen router
├── game.py           # Round flow: assign roles, reveal, guess, advance
├── room.py           # Create/join rooms, persistence
├── players.py        # Player lookups, scoreboard helpers
├── scoring.py         # Points table + winner calculation
├── utils.py           # JSON storage with a simple file lock, room codes
├── data/rooms.json    # Shared game state (acts as the "server" state)
├── requirements.txt
└── README.md
```

## How multiplayer sync works

Streamlit apps don't have built-in multi-user real-time sync, so this project
uses **`data/rooms.json` as a shared state store**: every device reads and
writes the same file (with a small lock to avoid write collisions), and each
browser tab auto-refreshes every 2.5 seconds (`streamlit-autorefresh`) to pick
up changes made by other players — e.g. when the Wazeer submits a guess,
everyone else's screen updates automatically on the next refresh.

> ⚠️ Note: this file-based approach works great for a local network / single
> deployed instance (e.g. all 4 players connecting to one Streamlit Cloud
> URL). It is **not** meant for multiple server replicas — if you deploy
> behind a load balancer with several app instances, swap `utils.py`'s
> load_db/save_db for a shared database (Firebase/Redis/Postgres) instead of
> the local JSON file. The rest of the code (room.py, game.py, scoring.py)
> doesn't need to change since it only talks to `load_db`/`save_db`.

## Setup

```bash
cd Badshah-Ka-Wazeer-Kon
pip install -r requirements.txt
streamlit run app.py
```

Then open the printed local URL. For multiple real devices, either:
- Run on a machine on the same WiFi and share `http://<your-ip>:8501`, or
- Deploy to Streamlit Community Cloud and share the public URL + Room Code.

## Extending it (bonus features from the brief)

- **Timer for guessing** — add a `deadline` timestamp to `room["round"]` when
  entering `guessing` status, and auto-submit a random guess if it expires.
- **AI-controlled players** — in `room.py`, if fewer than 4 real players after
  a timeout, fill remaining slots with `{"name": "Bot 1", "is_bot": True, ...}`
  and have `game.py` auto-submit a random guess when the Wazeer is a bot.
- **Round history / stats page** — `room["history"]` already stores every
  round's roles, guess, and points — just add a new screen in `app.py` that
  reads and displays it.
- **Player avatars / themes** — purely a UI layer in `app.py`, no changes to
  game logic needed.

## Testing

Each module (`room.py`, `game.py`, `players.py`, `scoring.py`) is UI-free and
can be exercised directly in a Python shell to test game logic without
opening a browser — useful for quickly verifying role secrecy, scoring, and
round progression while developing.

---

## Bonus / advanced features implemented

| Feature | Where | Notes |
|---|---|---|
| Animated role cards | `app.py` CSS (`@keyframes cardIn`, `crestPop`) | Pure CSS, no assets needed |
| Sound effects | `app.py` `play_tone()` | Synthesized via Web Audio API, no external files |
| Background music | `app.py` `play_ambient_loop()` | Best-effort ambient loop toggle — see caveat below |
| Dark & Light themes | `app.py` `THEMES` dict + sidebar toggle | Per-browser (session), not shared |
| Leaderboard / match history | `history.py` + "Match History" page | Persists to `data/history.json` |
| In-game chat | `chat.py` + `render_chat()` | Stored in `room["chat"]`, syncs like everything else |
| Custom point systems | `scoring.py`, `room.py`, Home page "Custom" mode | Host sets 8 point values at room creation |
| Multiple game modes | `room.py` `GAME_MODES` (Classic / Blitz / Custom) | Blitz auto-enables a 20s timer |
| Timer for guessing | `game.py` (`move_to_guessing`, `seconds_remaining`, `auto_submit_on_timeout`) | Auto-submits a random guess if time runs out |
| AI-controlled players | `bots.py` | Host can "Fill empty seats with AI"; bots auto-guess when Wazeer |
| Player avatars | `room.py` avatars dict + emoji picker on Home | Shown everywhere a name appears |
| Mobile-first responsive design | `app.py` CSS | Streamlit's layout is naturally responsive; CSS avoids fixed widths |
| Statistics dashboard | `history.py` `player_stats()` + "Statistics" page | Games played, wins, win rate, avg score per player |
| Admin dashboard | `app.py` `render_admin_page()` | Password-gated (demo password: `badshah123` — change before real use) |
| Tournament mode | `tournament.py` + Home page "Tournament" tab | Cumulative score across N linked matches; new room code each match |

**Not implemented (out of scope for a local-JSON Streamlit app):**
- **Online database / Firebase support** — intentionally skipped per project scope; would require your own Firebase project + credentials. If added later, only `utils.py`'s `load_json`/`save_json` would need to change to Firestore calls — every other module only talks to those two functions.
- **Profile management** (persistent login/accounts) — this app is session-based by design (join with a name each time), matching the assignment's "enter player name" requirement. Persistent accounts would need a real auth system + database.

**Known limitation — background music:** Streamlit reruns the whole script on every interaction and every 2.5s auto-refresh tick, so there's no persistent audio element the way a normal web app has. The music toggle plays a short ambient loop that restarts each rerun rather than looping seamlessly. For real gapless music, drop `.mp3` files into `assets/sounds/` and play them with `st.audio()`.
