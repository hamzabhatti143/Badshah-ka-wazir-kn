"""
app.py
Badshah Ka Wazeer Kon -- Digital Multiplayer Game (Advanced Edition)
Run with:  streamlit run app.py

This file only handles presentation + wiring. Game rules live in game.py /
room.py / players.py / scoring.py; bots, chat, history and tournaments each
have their own module.

NOTE on audio: Streamlit reruns the whole script on every interaction and
every auto-refresh tick, so there's no persistent audio element the way a
normal single-page app would have. Sound effects here are short synthesized
tones (Web Audio API, no external files) fired only on real state
transitions (role reveal, correct/wrong guess, win) -- not on every
auto-refresh. "Background music" is an ambient loop toggle with the same
constraint: it restarts each time Streamlit reruns, so treat it as a nice
touch rather than gapless music. Real .mp3/.wav files can be dropped into
assets/sounds/ and played via st.audio if you want true background music.
"""

import streamlit as st
import streamlit.components.v1 as components
from streamlit_autorefresh import st_autorefresh

import room as room_api
import game as game_api
import players as players_api
import bots as bots_api
import chat as chat_api
import history as history_api
import tournament as tournament_api
from scoring import get_winner, POINTS_CORRECT, POINTS_WRONG

st.set_page_config(page_title="Badshah Ka Wazeer Kon", page_icon="👑", layout="centered")

AVATAR_CHOICES = ["🦁", "🦊", "🐼", "🦄", "🐯", "🐸", "🦉", "🐺", "🐲", "🦅"]
ROLE_COLORS_DARK = {"Badshah": "#C9A455", "Wazeer": "#6C8EE3", "Sipahi": "#4FAE7C", "Chor": "#C24E42"}
ROLE_EMOJI = {"Badshah": "👑", "Wazeer": "🧠", "Sipahi": "🛡️", "Chor": "🗡️"}
ROLE_TITLE = {"Badshah": "The King", "Wazeer": "The Minister", "Sipahi": "The Soldier", "Chor": "The Thief"}

# ==============================================================================
# THEMES (Dark / Light)
# ==============================================================================
THEMES = {
    "dark": {
        "bg": "#0F111C", "bg_alt": "#151830", "surface": "#1C2038", "surface2": "#232848",
        "border": "#333a63", "gold": "#C9A455", "gold_soft": "#E6D3A0",
        "text": "#EFE9DA", "text_muted": "#9099BE",
    },
    "light": {
        "bg": "#F7F3EA", "bg_alt": "#FFFFFF", "surface": "#FFFFFF", "surface2": "#F1E9D6",
        "border": "#D9CDA8", "gold": "#A97F2A", "gold_soft": "#8A651C",
        "text": "#2B2313", "text_muted": "#6B6248",
    },
}

if "theme" not in st.session_state:
    st.session_state.theme = "dark"
if "sound_on" not in st.session_state:
    st.session_state.sound_on = True
if "music_on" not in st.session_state:
    st.session_state.music_on = False
if "last_status" not in st.session_state:
    st.session_state.last_status = None
if "avatar" not in st.session_state:
    st.session_state.avatar = AVATAR_CHOICES[0]

T = THEMES[st.session_state.theme]

CUSTOM_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');

:root {{
    --bg: {T['bg']}; --bg-alt: {T['bg_alt']}; --surface: {T['surface']}; --surface-2: {T['surface2']};
    --border: {T['border']}; --gold: {T['gold']}; --gold-soft: {T['gold_soft']};
    --text: {T['text']}; --text-muted: {T['text_muted']};
    --wazeer: #6C8EE3; --sipahi: #4FAE7C; --chor: #C24E42;
}}

.stApp {{
    background: radial-gradient(circle at 15% 8%, rgba(201,164,85,0.06), transparent 40%),
                radial-gradient(circle at 85% 92%, rgba(108,142,227,0.05), transparent 40%),
                var(--bg);
    font-family: 'Manrope', sans-serif;
}}
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{ background: transparent; }}

h1, h2, h3 {{ font-family: 'Cinzel', serif !important; color: var(--gold-soft) !important; letter-spacing: 0.02em; }}
p, span, div, label {{ color: var(--text); }}

.masthead {{ text-align: center; padding: 8px 0 4px 0; }}
.masthead .eyebrow {{ text-transform: uppercase; letter-spacing: 0.35em; font-size: 0.7rem; color: var(--gold); margin-bottom: 6px; }}
.masthead h1 {{ font-size: 2.3rem !important; margin: 0 !important; line-height: 1.2; }}
.masthead .tagline {{ color: var(--text-muted); font-size: 0.95rem; margin-top: 8px; }}

.seal-divider {{ display: flex; align-items: center; gap: 14px; margin: 20px 0; opacity: 0.9; }}
.seal-divider .line {{ flex: 1; height: 1px; background: linear-gradient(90deg, transparent, var(--border), transparent); }}
.seal-divider .diamond {{ width: 7px; height: 7px; background: var(--gold); transform: rotate(45deg); flex-shrink: 0; }}

.decree-box {{
    background: linear-gradient(180deg, var(--surface-2), var(--surface));
    border: 1px solid var(--border); border-top: 2px solid var(--gold); border-radius: 6px;
    padding: 22px 20px 20px 20px; text-align: center; margin: 10px 0 18px 0;
}}
.decree-box .eyebrow {{ text-transform: uppercase; letter-spacing: 0.3em; font-size: 0.68rem; color: var(--text-muted); }}
.decree-box .code {{ font-family: 'Cinzel', serif; font-size: 2.4rem; font-weight: 700; letter-spacing: 0.5em; color: var(--gold-soft); margin: 6px 0 0 -0.5em; }}

.section-label {{ text-transform: uppercase; letter-spacing: 0.2em; font-size: 0.72rem; color: var(--text-muted); margin: 14px 0 10px 0; font-weight: 700; }}

.roster {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 6px; }}
.chip {{ background: var(--surface); border: 1px solid var(--border); border-radius: 999px; padding: 7px 16px; font-size: 0.88rem; font-weight: 600; color: var(--text); }}
.chip.host {{ border-color: var(--gold); color: var(--gold-soft); }}
.chip.bot {{ border-style: dotted; }}
.chip.empty {{ border-style: dashed; color: var(--text-muted); font-weight: 400; }}

@keyframes cardIn {{
    0% {{ opacity: 0; transform: translateY(14px) scale(0.96); }}
    100% {{ opacity: 1; transform: translateY(0) scale(1); }}
}}
@keyframes crestPop {{
    0% {{ transform: scale(0.4) rotate(-8deg); opacity: 0; }}
    60% {{ transform: scale(1.15) rotate(3deg); opacity: 1; }}
    100% {{ transform: scale(1) rotate(0); }}
}}
.role-hero {{
    border-radius: 10px; padding: 34px 20px 30px 20px; text-align: center; margin: 6px 0 22px 0;
    border: 1px solid var(--role-color, var(--gold));
    background: radial-gradient(circle at 50% 0%, color-mix(in srgb, var(--role-color, var(--gold)) 18%, transparent), transparent 65%), var(--surface);
    animation: cardIn 0.5s ease-out;
}}
.role-hero .crest {{ font-size: 2.6rem; line-height: 1; animation: crestPop 0.6s ease-out; display: inline-block; }}
.role-hero .role-name {{ font-family: 'Cinzel', serif; font-size: 1.9rem; font-weight: 700; color: var(--role-color, var(--gold-soft)); margin-top: 8px; }}
.role-hero .role-sub {{ color: var(--text-muted); font-size: 0.85rem; letter-spacing: 0.15em; text-transform: uppercase; margin-top: 2px; }}

.role-row {{
    display: flex; align-items: center; justify-content: space-between;
    background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--row-color, var(--border));
    border-radius: 6px; padding: 11px 16px; margin-bottom: 8px;
    animation: cardIn 0.35s ease-out;
}}
.role-row .name {{ font-weight: 600; color: var(--text); }}
.role-row .role-tag {{ font-weight: 700; color: var(--row-color, var(--text-muted)); font-size: 0.92rem; }}
.role-row .pts {{ color: var(--text-muted); font-size: 0.85rem; min-width: 60px; text-align: right; }}

.verdict {{ text-align: center; border-radius: 8px; padding: 14px; margin-bottom: 18px; font-family: 'Cinzel', serif; font-size: 1.15rem; font-weight: 700; letter-spacing: 0.03em; animation: cardIn 0.4s ease-out; }}
.verdict.correct {{ background: rgba(79,174,124,0.12); border: 1px solid var(--sipahi); color: var(--sipahi); }}
.verdict.wrong {{ background: rgba(194,78,66,0.12); border: 1px solid var(--chor); color: var(--chor); }}

.score-row {{ display: flex; align-items: center; background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 10px 16px; margin-bottom: 6px; }}
.score-row .rank {{ width: 32px; color: var(--gold); font-weight: 700; font-family: 'Cinzel', serif; }}
.score-row .pname {{ flex: 1; font-weight: 600; }}
.score-row .pscore {{ font-weight: 700; color: var(--gold-soft); }}
.score-row.leader {{ border-color: var(--gold); background: rgba(201,164,85,0.08); }}

.winner-crest {{ text-align: center; padding: 30px 20px; border-radius: 10px; border: 1px solid var(--gold); background: radial-gradient(circle at 50% 0%, rgba(201,164,85,0.18), transparent 65%), var(--surface); margin-bottom: 22px; animation: crestPop 0.6s ease-out; }}
.winner-crest .crown {{ font-size: 2.4rem; }}
.winner-crest .wname {{ font-family: 'Cinzel', serif; font-size: 1.6rem; color: var(--gold-soft); font-weight: 700; margin-top: 4px; }}
.winner-crest .wpts {{ color: var(--text-muted); margin-top: 2px; }}

.timer-bar-track {{ background: var(--surface); border: 1px solid var(--border); border-radius: 999px; height: 10px; overflow: hidden; margin-bottom: 4px; }}
.timer-bar-fill {{ height: 100%; background: linear-gradient(90deg, var(--sipahi), var(--gold)); transition: width 1s linear; }}
.timer-label {{ text-align: center; color: var(--text-muted); font-size: 0.8rem; margin-bottom: 14px; }}

.chat-box {{ max-height: 220px; overflow-y: auto; background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; margin-bottom: 8px; }}
.chat-msg {{ font-size: 0.87rem; margin-bottom: 5px; }}
.chat-msg .who {{ color: var(--gold-soft); font-weight: 700; }}

.stButton > button {{
    font-family: 'Manrope', sans-serif; font-weight: 700; letter-spacing: 0.03em; border-radius: 6px;
    border: 1px solid var(--gold); background: transparent; color: var(--gold-soft); padding: 0.55em 1em;
    transition: all 0.15s ease;
}}
.stButton > button:hover {{ background: var(--gold); color: var(--bg); border-color: var(--gold); }}
.stButton > button[kind="primary"] {{ background: var(--gold); color: var(--bg); }}
.stButton > button[kind="primary"]:hover {{ background: var(--gold-soft); border-color: var(--gold-soft); }}

.stTextInput > div > div > input, .stNumberInput input {{ background: var(--surface) !important; border: 1px solid var(--border) !important; color: var(--text) !important; border-radius: 6px !important; }}
.stTextInput > div > div > input:focus, .stNumberInput input:focus {{ border-color: var(--gold) !important; }}

/* select boxes (e.g. Game Mode dropdown) -- the closed box */
.stSelectbox > div > div {{ background: var(--surface) !important; border: 1px solid var(--border) !important; border-radius: 6px !important; }}
.stSelectbox > div > div * {{ color: var(--text) !important; }}
.stSelectbox svg {{ fill: var(--text-muted) !important; }}

/* the dropdown list itself renders in a separate floating portal, so it needs its own rules */
[data-baseweb="popover"] {{ background: var(--surface) !important; }}
[data-baseweb="menu"] {{ background: var(--surface) !important; border: 1px solid var(--border) !important; }}
[data-baseweb="menu"] li, [role="option"] {{ background: var(--surface) !important; color: var(--text) !important; }}
[role="option"]:hover, [aria-selected="true"] {{ background: var(--surface-2) !important; color: var(--gold-soft) !important; }}

.stTabs [data-baseweb="tab-list"] {{ gap: 4px; }}
.stTabs [data-baseweb="tab"] {{ font-family: 'Cinzel', serif; font-size: 0.85rem; color: var(--text-muted); background: var(--surface); border-radius: 6px 6px 0 0; padding: 8px 18px; }}
.stTabs [aria-selected="true"] {{ color: var(--gold-soft) !important; background: var(--surface-2) !important; border-bottom: 2px solid var(--gold) !important; }}

.stRadio [role="radiogroup"] label {{ background: var(--surface); border: 1px solid var(--border); border-radius: 6px; padding: 10px 14px; margin-bottom: 6px; }}

[data-testid="stSidebar"] {{ background: var(--bg-alt); border-right: 1px solid var(--border); }}
[data-testid="stSidebar"] .stButton > button {{ width: 100%; }}
.stAlert {{ border-radius: 6px; }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def seal_divider():
    st.markdown('<div class="seal-divider"><div class="line"></div><div class="diamond"></div><div class="line"></div></div>', unsafe_allow_html=True)


def section_label(text: str):
    st.markdown(f'<div class="section-label">{text}</div>', unsafe_allow_html=True)


def play_tone(kind: str):
    """Fires a short synthesized sound effect via the Web Audio API. No external files needed."""
    if not st.session_state.sound_on:
        return
    presets = {
        "reveal": [(440, 0.12), (660, 0.12)],
        "correct": [(523, 0.1), (659, 0.1), (784, 0.18)],
        "wrong": [(300, 0.15), (220, 0.22)],
        "win": [(523, 0.1), (659, 0.1), (784, 0.1), (1046, 0.25)],
        "chat": [(880, 0.06)],
    }
    notes = presets.get(kind, [(440, 0.12)])
    js_notes = ",".join([f"[{f},{d}]" for f, d in notes])
    components.html(
        f"""
        <script>
        try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            let t = ctx.currentTime;
            const notes = [{js_notes}];
            notes.forEach(([freq, dur]) => {{
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "sine";
                osc.frequency.value = freq;
                gain.gain.setValueAtTime(0.15, t);
                gain.gain.exponentialRampToValueAtTime(0.001, t + dur);
                osc.connect(gain); gain.connect(ctx.destination);
                osc.start(t); osc.stop(t + dur);
                t += dur;
            }});
        }} catch (e) {{}}
        </script>
        """,
        height=0,
    )


def play_ambient_loop():
    """Best-effort 'background music' toggle -- see module docstring for the Streamlit rerun caveat."""
    if not st.session_state.music_on:
        return
    components.html(
        """
        <script>
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const notes = [220, 277, 330, 277];
            let t = ctx.currentTime;
            notes.forEach((freq) => {
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "triangle";
                osc.frequency.value = freq;
                gain.gain.setValueAtTime(0.0, t);
                gain.gain.linearRampToValueAtTime(0.05, t + 0.4);
                gain.gain.linearRampToValueAtTime(0.0, t + 1.6);
                osc.connect(gain); gain.connect(ctx.destination);
                osc.start(t); osc.stop(t + 1.7);
                t += 1.7;
            });
        } catch (e) {}
        </script>
        """,
        height=0,
    )


def announce_transition(new_status: str, extra: str | None = None):
    """Plays the right chime exactly once per real state change (not on every auto-refresh tick)."""
    key = f"{new_status}:{extra}"
    if st.session_state.last_status != key:
        st.session_state.last_status = key
        if new_status == "reveal":
            play_tone("reveal")
        elif new_status == "result":
            play_tone("correct" if extra == "correct" else "wrong")
        elif new_status == "finished":
            play_tone("win")


def render_chat(room: dict, me: str):
    with st.expander("💬 Chat", expanded=False):
        msgs = chat_api.get_messages(room)
        html = '<div class="chat-box">'
        if not msgs:
            html += '<div class="chat-msg" style="color:var(--text-muted);">No messages yet — say hi!</div>'
        for m in msgs[-30:]:
            html += f'<div class="chat-msg"><span class="who">{m["name"]}:</span> {m["text"]}</div>'
        html += "</div>"
        st.markdown(html, unsafe_allow_html=True)

        col1, col2 = st.columns([4, 1])
        with col1:
            text = st.text_input("Message", key=f"chat_input_{room['status']}", label_visibility="collapsed", placeholder="Type a message...")
        with col2:
            if st.button("Send", key=f"chat_send_{room['status']}", use_container_width=True):
                if text.strip():
                    chat_api.send_message(room, me, text)
                    room_api.update_room(room["room_code"], room)
                    st.rerun()


# ----------------------------------------------------------------------------
# Session state bootstrap (PER BROWSER / PER PLAYER, not shared)
# ----------------------------------------------------------------------------
if "player_name" not in st.session_state:
    st.session_state.player_name = ""
if "room_code" not in st.session_state:
    st.session_state.room_code = st.query_params.get("room", "")
if "joined" not in st.session_state:
    st.session_state.joined = False
if "page" not in st.session_state:
    st.session_state.page = "play"  # play | history | stats | admin

st_autorefresh(interval=2500, key="sync_tick")


def go_to_room(code: str):
    st.session_state.room_code = code.upper()
    st.query_params["room"] = code.upper()


# ==============================================================================
# SIDEBAR -- nav, theme, sound
# ==============================================================================
def render_sidebar():
    with st.sidebar:
        st.markdown('<div class="section-label">Badshah Ka Wazeer Kon</div>', unsafe_allow_html=True)

        nav = st.radio(
            "Navigate",
            ["play", "history", "stats", "admin"],
            format_func=lambda x: {"play": "🎮 Play", "history": "📜 Match History", "stats": "📈 Statistics", "admin": "🛠️ Admin"}[x],
            index=["play", "history", "stats", "admin"].index(st.session_state.page),
            label_visibility="collapsed",
        )
        st.session_state.page = nav

        st.write("")
        st.markdown('<div class="section-label">Preferences</div>', unsafe_allow_html=True)
        theme_choice = st.toggle("🌗 Light theme", value=(st.session_state.theme == "light"))
        new_theme = "light" if theme_choice else "dark"
        if new_theme != st.session_state.theme:
            st.session_state.theme = new_theme
            st.rerun()
        st.session_state.sound_on = st.toggle("🔊 Sound effects", value=st.session_state.sound_on)
        st.session_state.music_on = st.toggle("🎵 Ambient music", value=st.session_state.music_on)
        play_ambient_loop()

        if st.session_state.joined and st.session_state.page == "play":
            st.write("")
            st.markdown('<div class="section-label">Current Court</div>', unsafe_allow_html=True)
            st.markdown(f"**Room:** `{st.session_state.room_code}`")
            st.markdown(f"**You:** {st.session_state.player_name}")
            if st.button("Leave / Reset"):
                st.session_state.joined = False
                st.session_state.player_name = ""
                st.rerun()


# ==============================================================================
# PAGE: HOME -- project title, Create Room, Join Room (+ modes, avatar, tournament)
# ==============================================================================
def render_home():
    st.markdown(
        '<div class="masthead"><div class="eyebrow">A Court of Secrets</div>'
        '<h1>👑 Badshah Ka Wazeer Kon</h1>'
        '<div class="tagline">The classic 4-player secret-role guessing game — now online.</div></div>',
        unsafe_allow_html=True,
    )
    seal_divider()

    section_label("Choose your avatar")
    avatar = st.radio("Avatar", AVATAR_CHOICES, index=AVATAR_CHOICES.index(st.session_state.avatar), horizontal=True, label_visibility="collapsed")
    st.session_state.avatar = avatar

    tab_create, tab_join, tab_tournament = st.tabs(["Create Room", "Join Room", "Tournament"])

    with tab_create:
        section_label("Host a new court")
        name = st.text_input("Your name", key="create_name", placeholder="e.g. Hamza")

        mode = st.selectbox("Game mode", ["classic", "blitz", "custom"], format_func=lambda m: room_api.GAME_MODES[m]["label"])
        rounds = st.number_input("Number of rounds", min_value=1, max_value=20, value=5)

        timer_seconds, custom_scoring = None, None
        if mode == "blitz":
            timer_seconds = room_api.GAME_MODES["blitz"]["timer_seconds"]
            st.caption(f"⏱️ Wazeer gets {timer_seconds}s to guess each round.")
        elif mode == "custom":
            use_timer = st.checkbox("Enable guessing timer", value=False)
            if use_timer:
                timer_seconds = st.slider("Timer (seconds)", 10, 60, 30)
            with st.expander("Custom point system"):
                st.caption("Points awarded per role when the Wazeer guesses correctly / wrongly.")
                custom_scoring = {"correct": {}, "wrong": {}}
                for role in ["Badshah", "Wazeer", "Sipahi", "Chor"]:
                    c1, c2 = st.columns(2)
                    custom_scoring["correct"][role] = c1.number_input(f"{role} (correct)", value=POINTS_CORRECT[role], key=f"cc_{role}")
                    custom_scoring["wrong"][role] = c2.number_input(f"{role} (wrong)", value=POINTS_WRONG[role], key=f"cw_{role}")

        if st.button("Create Room", type="primary", use_container_width=True):
            if not name.strip():
                st.error("Enter your name first.")
            else:
                code = room_api.create_room(
                    name.strip(), total_rounds=int(rounds), game_mode=mode,
                    timer_seconds=timer_seconds, custom_scoring=custom_scoring, avatar=avatar,
                )
                st.session_state.player_name = name.strip()
                st.session_state.joined = True
                go_to_room(code)
                st.rerun()

    with tab_join:
        section_label("Join an existing court")
        name = st.text_input("Your name", key="join_name", placeholder="e.g. Sara")
        code = st.text_input("Room Code", value=st.session_state.room_code, key="join_code").upper()
        if st.button("Join Room", type="primary", use_container_width=True):
            if not name.strip():
                st.error("Enter your name first.")
            else:
                ok, msg = room_api.join_room(code, name.strip(), avatar=avatar)
                if ok:
                    st.session_state.player_name = name.strip()
                    st.session_state.joined = True
                    go_to_room(code)
                    st.rerun()
                else:
                    st.error(msg)

    with tab_tournament:
        section_label("Start a tournament")
        st.caption("Cumulative score across several linked matches. Same 4 players rejoin each round with a new room code.")
        t_name = st.text_input("Your name", key="t_name")
        t_matches = st.number_input("Number of matches", min_value=2, max_value=10, value=3)
        if st.button("Create Tournament + First Match", type="primary", use_container_width=True):
            if not t_name.strip():
                st.error("Enter your name first.")
            else:
                t_code = tournament_api.create_tournament(t_name.strip(), int(t_matches))
                room_code = room_api.create_room(t_name.strip(), total_rounds=5, avatar=avatar, tournament_code=t_code)
                tournament_api.link_room(t_code, room_code)
                st.session_state.player_name = t_name.strip()
                st.session_state.joined = True
                go_to_room(room_code)
                st.success(f"Tournament code: {t_code} (share this too, it follows you across matches)")
                st.rerun()

        st.write("")
        join_t_code = st.text_input("...or join a tournament's current match using the Room Code its host shared", key="join_t_room")
        join_t_name = st.text_input("Your name", key="join_t_name")
        if st.button("Join Tournament Match", use_container_width=True):
            if not join_t_name.strip():
                st.error("Enter your name first.")
            else:
                ok, msg = room_api.join_room(join_t_code, join_t_name.strip(), avatar=avatar)
                if ok:
                    st.session_state.player_name = join_t_name.strip()
                    st.session_state.joined = True
                    go_to_room(join_t_code)
                    st.rerun()
                else:
                    st.error(msg)


# ==============================================================================
# PAGE: WAITING ROOM -- Room Code, Connected players, Start game, AI fill
# ==============================================================================
def render_waiting_room(room: dict):
    st.markdown('<h2>🕓 Waiting Room</h2>', unsafe_allow_html=True)
    if room.get("tournament_code"):
        st.caption(f"🏆 Tournament match — code `{room['tournament_code']}`")

    st.markdown(f'<div class="decree-box"><div class="eyebrow">Room Code</div><div class="code">{room["room_code"]}</div></div>', unsafe_allow_html=True)
    st.caption("Share this code with the other 3 players so they can join.")

    names = players_api.player_names(room)
    section_label(f"Connected players ({len(names)}/4)")
    chips = '<div class="roster">'
    for n in names:
        cls = "chip host" if n == room["host"] else ("chip bot" if bots_api.is_bot(room, n) else "chip")
        tag = " 👑" if n == room["host"] else (" 🤖" if bots_api.is_bot(room, n) else "")
        av = players_api.get_avatar(room, n)
        chips += f'<span class="{cls}">{av} {n}{tag}</span>'
    for _ in range(4 - len(names)):
        chips += '<span class="chip empty">Awaiting player…</span>'
    chips += "</div>"
    st.markdown(chips, unsafe_allow_html=True)

    seal_divider()
    is_host = players_api.is_host(room, st.session_state.player_name)
    full = room_api.is_room_full(room)

    if is_host:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Start Game", type="primary", disabled=not full, use_container_width=True):
                game_api.start_game(room)
                room_api.update_room(room["room_code"], room)
                st.rerun()
        with col2:
            if st.button("🤖 Fill empty seats with AI", disabled=full, use_container_width=True):
                bots_api.fill_with_bots(room)
                room_api.update_room(room["room_code"], room)
                st.rerun()
        if not full:
            st.info("Waiting for more players, or fill remaining seats with AI to start immediately.")
    else:
        st.info("Waiting for the host to start the game...")

    render_chat(room, st.session_state.player_name)


# ==============================================================================
# PAGE: ROLE SCREEN -- Display player's role, Continue button
# ==============================================================================
def render_reveal(room: dict):
    me = st.session_state.player_name
    my_role = players_api.get_role(room, me)
    color = ROLE_COLORS_DARK.get(my_role, "#C9A455")

    announce_transition("reveal")

    st.markdown('<h2>🎭 Your Secret Role</h2>', unsafe_allow_html=True)
    st.caption(f"Round {room['current_round']} of {room['total_rounds']} · {room_api.GAME_MODES.get(room.get('game_mode','classic'),{}).get('label','Classic')}")

    st.markdown(
        f'<div class="role-hero" style="--role-color:{color};">'
        f'<div class="crest">{ROLE_EMOJI.get(my_role, "")}</div>'
        f'<div class="role-name">{my_role}</div>'
        f'<div class="role-sub">{ROLE_TITLE.get(my_role, "")}</div></div>',
        unsafe_allow_html=True,
    )

    section_label("Revealed so far")
    for name in players_api.player_names(room):
        visible = game_api.visible_role_for(room, me, name)
        av = players_api.get_avatar(room, name)
        if visible:
            c = ROLE_COLORS_DARK.get(visible, "#888")
            st.markdown(f'<div class="role-row" style="--row-color:{c};"><span class="name">{av} {name}</span><span class="role-tag">{ROLE_EMOJI.get(visible,"")} {visible}</span></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="role-row"><span class="name">{av} {name}</span><span class="role-tag">❓ Hidden</span></div>', unsafe_allow_html=True)

    is_host = players_api.is_host(room, me)
    st.write("")
    if is_host:
        if st.button("Continue to Guessing Phase", type="primary", use_container_width=True):
            game_api.move_to_guessing(room)
            room_api.update_room(room["room_code"], room)
            st.rerun()
    else:
        st.info("Waiting for the host to continue to the guessing phase...")

    render_chat(room, me)


# ==============================================================================
# PAGE: GUESS SCREEN -- only the Wazeer selects a suspect and submits
# ==============================================================================
def render_guessing(room: dict):
    me = st.session_state.player_name
    my_role = players_api.get_role(room, me)

    # Any client can trigger a bot's move or a timeout auto-submit.
    if bots_api.bot_auto_guess(room):
        room_api.update_room(room["room_code"], room)
        st.rerun()
    if game_api.auto_submit_on_timeout(room):
        room_api.update_room(room["room_code"], room)
        st.rerun()

    st.markdown('<h2>🔍 Guessing Phase</h2>', unsafe_allow_html=True)
    st.caption(f"Round {room['current_round']} of {room['total_rounds']}")

    remaining = game_api.seconds_remaining(room)
    if remaining is not None:
        total = room.get("timer_seconds") or 1
        pct = max(0, min(100, int(100 * remaining / total)))
        st.markdown(f'<div class="timer-bar-track"><div class="timer-bar-fill" style="width:{pct}%;"></div></div><div class="timer-label">⏱️ {int(remaining)}s remaining</div>', unsafe_allow_html=True)

    hidden_pair = room["round"]["hidden_pair"]

    if my_role == "Wazeer":
        section_label("Your decision, Wazeer")
        st.write("Choose who you believe is the **Chor**:")
        choice = st.radio("Suspect", hidden_pair, key="wazeer_choice", label_visibility="collapsed")
        if st.button("Submit Guess", type="primary", use_container_width=True):
            ok, msg = game_api.submit_wazeer_guess(room, me, choice)
            if ok:
                room_api.update_room(room["room_code"], room)
                st.rerun()
            else:
                st.error(msg)
    else:
        section_label("The court awaits")
        st.write("The **Wazeer** is deciding who the **Chor** is.")
        st.markdown(f'<div class="roster"><span class="chip">{hidden_pair[0]}</span><span class="chip">{hidden_pair[1]}</span></div>', unsafe_allow_html=True)
        st.info("Sit tight — the result appears automatically once the Wazeer submits (or the timer runs out).")

    render_chat(room, me)


# ==============================================================================
# PAGE: RESULT SCREEN -- actual roles, correct/incorrect, round score, total
# ==============================================================================
def render_result(room: dict):
    me = st.session_state.player_name
    last = room["history"][-1]

    announce_transition("result", "correct" if last["guess_correct"] else "wrong")

    st.markdown('<h2>📊 Round Result</h2>', unsafe_allow_html=True)
    st.caption(f"Round {room['current_round']} of {room['total_rounds']}")

    if last["guess_correct"]:
        st.markdown('<div class="verdict correct">✅ The Wazeer guessed correctly</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="verdict wrong">❌ The Wazeer guessed wrong</div>', unsafe_allow_html=True)

    st.write(f"Wazeer suspected **{last['wazeer_guess']}** — the true Chor was **{last['actual_chor']}**.")

    section_label("Actual roles this round")
    for name, role in last["roles"].items():
        pts = last["round_scores"][name]
        sign = "+" if pts >= 0 else ""
        c = ROLE_COLORS_DARK.get(role, "#888")
        av = players_api.get_avatar(room, name)
        st.markdown(f'<div class="role-row" style="--row-color:{c};"><span class="name">{av} {name}</span><span class="role-tag">{ROLE_EMOJI.get(role,"")} {role}</span><span class="pts">{sign}{pts} pts</span></div>', unsafe_allow_html=True)

    seal_divider()
    section_label("Total scoreboard")
    for i, p in enumerate(players_api.get_scores_table(room), start=1):
        leader = "leader" if i == 1 else ""
        av = players_api.get_avatar(room, p["name"])
        st.markdown(f'<div class="score-row {leader}"><span class="rank">#{i}</span><span class="pname">{av} {p["name"]}</span><span class="pscore">{p["score"]} pts</span></div>', unsafe_allow_html=True)

    is_host = players_api.is_host(room, me)
    st.write("")
    if is_host:
        label = "Continue to Next Round" if room["current_round"] < room["total_rounds"] else "Finish Game"
        if st.button(label, type="primary", use_container_width=True):
            game_api.advance_round(room)
            room_api.update_room(room["room_code"], room)
            st.rerun()
    else:
        st.info("Waiting for the host to continue...")

    render_chat(room, me)


# ==============================================================================
# PAGE: FINAL LEADERBOARD -- rankings, total points, winner, restart, tournament
# ==============================================================================
def render_finished(room: dict):
    announce_transition("finished")
    history_api.record_match(room)
    room_api.update_room(room["room_code"], room)  # persist history_recorded flag

    t_code = room.get("tournament_code")
    t_result = None
    if t_code and not room.get("tournament_recorded"):
        t_result = tournament_api.record_match_result(t_code, room)
        room["tournament_recorded"] = True
        room_api.update_room(room["room_code"], room)
    elif t_code:
        t_result = tournament_api.get_tournament(t_code)

    st.markdown('<h2>🏆 Final Leaderboard</h2>', unsafe_allow_html=True)
    winner = get_winner(room)
    st.markdown(f'<div class="winner-crest"><div class="crown">👑</div><div class="wname">{winner["name"]}</div><div class="wpts">Winner — {winner["score"]} points</div></div>', unsafe_allow_html=True)

    section_label("Final rankings")
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    for i, p in enumerate(players_api.get_scores_table(room), start=1):
        leader = "leader" if i == 1 else ""
        av = players_api.get_avatar(room, p["name"])
        st.markdown(f'<div class="score-row {leader}"><span class="rank">{medals.get(i,"•")}</span><span class="pname">{av} {p["name"]}</span><span class="pscore">{p["score"]} pts</span></div>', unsafe_allow_html=True)

    me = st.session_state.player_name
    st.write("")

    if t_result:
        seal_divider()
        section_label(f"Tournament `{t_code}` — match {t_result['matches_played']}/{t_result['num_matches']}")
        for name, total in sorted(t_result["cumulative_scores"].items(), key=lambda x: -x[1]):
            st.markdown(f'<div class="score-row"><span class="pname">{name}</span><span class="pscore">{total} pts</span></div>', unsafe_allow_html=True)
        if t_result["status"] == "finished":
            st.success(f"🏆 Tournament Champion: {t_result['champion']}!")
        elif players_api.is_host(room, me):
            if st.button("Start Next Tournament Match", type="primary", use_container_width=True):
                new_code = room_api.create_room(
                    me, total_rounds=room["total_rounds"], avatar=st.session_state.avatar, tournament_code=t_code,
                )
                tournament_api.link_room(t_code, new_code)
                go_to_room(new_code)
                st.rerun()
            st.caption("Share the new room code with the other 3 players so they can rejoin.")

    if players_api.is_host(room, me):
        st.write("")
        if st.button("🔄 Restart Game (same players, fresh scores)", use_container_width=True):
            game_api.reset_game(room)
            room_api.update_room(room["room_code"], room)
            st.rerun()

    render_chat(room, me)


# ==============================================================================
# PAGE: MATCH HISTORY
# ==============================================================================
def render_history_page():
    st.markdown('<h2>📜 Match History</h2>', unsafe_allow_html=True)
    matches = history_api.all_matches()
    if not matches:
        st.info("No finished games yet — play a round to populate this page.")
        return
    for m in matches:
        with st.container():
            st.markdown(f"**Room `{m['room_code']}`** · {room_api.GAME_MODES.get(m['game_mode'], {}).get('label', m['game_mode'])} · {m['total_rounds']} rounds")
            ranked = sorted(m["players"], key=lambda p: -p["score"])
            row = " · ".join([f"{'👑 ' if p['name']==m['winner'] else ''}{p['name']}: {p['score']}" for p in ranked])
            st.caption(row)
            seal_divider()


# ==============================================================================
# PAGE: STATISTICS DASHBOARD
# ==============================================================================
def render_stats_page():
    st.markdown('<h2>📈 Statistics Dashboard</h2>', unsafe_allow_html=True)
    stats = history_api.player_stats()
    if not stats:
        st.info("No stats yet — play a few games first.")
        return
    ranked = sorted(stats.items(), key=lambda kv: (-kv[1]["wins"], -kv[1]["avg_score"]))
    for name, s in ranked:
        st.markdown(
            f'<div class="score-row"><span class="pname">{name}</span>'
            f'<span class="pscore">{s["wins"]}🏆 / {s["games"]} games · avg {s["avg_score"]} pts · {s["win_rate"]}% win rate</span></div>',
            unsafe_allow_html=True,
        )


# ==============================================================================
# PAGE: ADMIN DASHBOARD (password-gated -- change ADMIN_PASSWORD before real use)
# ==============================================================================
ADMIN_PASSWORD = "badshah123"  # NOTE: demo-only. Do not use this approach for a real deployment.


def render_admin_page():
    st.markdown('<h2>🛠️ Admin Dashboard</h2>', unsafe_allow_html=True)
    if "admin_ok" not in st.session_state:
        st.session_state.admin_ok = False

    if not st.session_state.admin_ok:
        pw = st.text_input("Admin password", type="password")
        if st.button("Unlock"):
            if pw == ADMIN_PASSWORD:
                st.session_state.admin_ok = True
                st.rerun()
            else:
                st.error("Wrong password.")
        st.caption("Demo password: badshah123 — change ADMIN_PASSWORD in app.py before real use.")
        return

    rooms = room_api.all_rooms()
    section_label(f"Active rooms ({len(rooms)})")
    if not rooms:
        st.info("No active rooms right now.")
    for code, room in rooms.items():
        with st.container():
            names = ", ".join(players_api.player_names(room))
            st.markdown(f"**`{code}`** — status: {room['status']} — round {room['current_round']}/{room['total_rounds']} — players: {names or '(empty)'}")
            if st.button(f"Delete room {code}", key=f"del_{code}"):
                room_api.delete_room(code)
                st.rerun()
            seal_divider()

    section_label("Aggregate stats")
    stats = history_api.player_stats()
    st.write(f"Total recorded matches: {len(history_api.all_matches(limit=10_000))}")
    st.write(f"Unique players seen: {len(stats)}")


# ==============================================================================
# ROUTER
# ==============================================================================
def main():
    render_sidebar()

    if st.session_state.page == "history":
        render_history_page()
        return
    if st.session_state.page == "stats":
        render_stats_page()
        return
    if st.session_state.page == "admin":
        render_admin_page()
        return

    # page == "play"
    if not st.session_state.joined:
        render_home()
        return

    room = room_api.get_room(st.session_state.room_code)
    if room is None:
        st.error("Room no longer exists.")
        if st.button("Back to Home"):
            st.session_state.joined = False
            st.rerun()
        return

    status = room["status"]
    if status == "waiting":
        render_waiting_room(room)
    elif status == "reveal":
        render_reveal(room)
    elif status == "guessing":
        render_guessing(room)
    elif status == "result":
        render_result(room)
    elif status == "finished":
        render_finished(room)


if __name__ == "__main__":
    main()
