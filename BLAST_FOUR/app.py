# ===== Blast Four: Flask version (no JavaScript) =====
import os
import random
import threading
import time
import uuid
import webbrowser

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.local import LocalProxy

import engine as E
from sound import Sound
from storage import Store, today_key

app = Flask(__name__)
# Needed for per-visitor sessions. On Render you can set a SECRET_KEY environment variable.
app.secret_key = os.environ.get("SECRET_KEY", "blast-four-change-this-secret")

AI_DEPTH = {"Easy": 2, "Medium": 3, "Hard": 5}
MISTAKE = {"Easy": 0.40, "Medium": 0.20, "Hard": 0.05}  # chance of a random move
MODES = [("ai", "🤖 Player vs AI"), ("2p", "👥 Player 1 vs Player 2"), ("daily", "📅 Daily Challenge")]


def default_setup():
    return {"mode": "ai", "name1": "", "name2": "", "color1": "#ff2d55",
            "color2": "#ffd000", "level": "Medium", "first": 1}


# ---------- Per-visitor state ----------
# Every visitor gets their own setup (S) and game (G), so people playing
# at the same time on the website do not disturb each other.

STATES = {}
MAX_STATES = 500


def user_state():
    sid = session.get("sid")
    if sid not in STATES:
        sid = uuid.uuid4().hex
        session["sid"] = sid
        if len(STATES) >= MAX_STATES:
            STATES.pop(next(iter(STATES)))   # forget the oldest visitor
        STATES[sid] = {"S": default_setup(), "G": {"active": False}}
    return STATES[sid]


S = LocalProxy(lambda: user_state()["S"])   # setup screen values
G = LocalProxy(lambda: user_state()["G"])   # current game
SPEED = []                                  # Alpha-Beta test results


# ---------- Music + sound (online = browser plays it, laptop = Sound plays it) ----------

ONLINE = bool(os.environ.get("RENDER"))   # True only on Render


def music_is_on():
    return session.get("music", True) if ONLINE else Sound.music_on


def sfx_is_on():
    return session.get("sfx", True) if ONLINE else Sound.sfx_on


def play_sfx(name):
    if ONLINE:
        if session.get("sfx", True):
            session["play_sfx"] = name
    else:
        Sound.play(name)


@app.context_processor
def top_bar():
    on = music_is_on()
    if ONLINE:
        label = "🎵 Music on" if on else "🔇 Music off"
        sound_label = "🔊 Sound on" if sfx_is_on() else "🔇 Sound off"
        sfx_file = session.pop("play_sfx", None)
    else:
        label = Sound.music_btn()
        sound_label = Sound.sound_btn()
        sfx_file = None
    return {"music_label": label, "sound_label": sound_label,
            "play_music": ONLINE and on, "sfx_file": sfx_file}


def back():
    return redirect(request.referrer or url_for("home"))


# ---------- Pages ----------

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/new")
def new():
    S.clear()
    S.update(default_setup())
    G.clear()
    G["active"] = False
    return redirect(url_for("game"))


def read_setup(form):
    S["name1"] = form.get("name1", "")
    S["name2"] = form.get("name2", "")
    S["color1"] = form.get("color1", S["color1"])
    S["color2"] = form.get("color2", S["color2"])
    S["level"] = form.get("level", S["level"])
    S["first"] = int(form.get("first", S["first"]))
    S["mode"] = form.get("mode", S["mode"])


def setup_page(error=""):
    result = Store.get("daily", {}).get(today_key())
    info = ("Same opening for everyone today. You move first against the Hard AI. Today: "
            + (result or "not played yet") + ".")
    return render_template("game.html", active=False, s=S._get_current_object(),
                           modes=MODES, error=error, info=info)


@app.route("/setup", methods=["POST"])
def setup():
    read_setup(request.form)
    S["mode"] = request.form["switch"]
    S["first"] = 1
    Sound.play("click")
    return setup_page()


@app.route("/start", methods=["POST"])
def start():
    read_setup(request.form)
    name1, name2 = S["name1"].strip(), S["name2"].strip()
    if S["mode"] == "2p" and (not name1 or not name2):
        return setup_page("Please enter a name for both players.")
    if S["color1"] == S["color2"]:
        return setup_page("Please pick two different colours.")
    G.clear()
    G.update(active=True, mode=S["mode"], level=S["level"],
             names=[name1 or "You", name2 if S["mode"] == "2p" else "AI 🤖"],
             first_player=1 if S["mode"] == "daily" else S["first"],
             color1=S["color1"], color2=S["color2"])
    new_round()
    return redirect(url_for("game"))


@app.route("/game")
def game():
    if not G.get("active"):
        return setup_page()
    thinking = ai_thinking()
    if G.pop("note", ""):
        msg = G.get("last_note", "")
    elif G["over"]:
        msg = ""
    elif thinking:
        msg = "AI is thinking..."
    else:
        msg = G["names"][G["turn"] - 1] + "'s turn"
    win_cells = {tuple(c) for c in G["win"]["cells"]} if G["win"] else set()
    return render_template(
        "game.html", active=True, g=G._get_current_object(), msg=msg, thinking=thinking,
        win_cells=win_cells, last=G["history"][-1] if G["history"] else None,
        can_undo=can_undo(), can_redo=can_redo())


# ---------- One round ----------

def new_round():
    G.update(board=E.new_board(), history=[], redo=[], over=False, win=None,
             turn=G["first_player"], modal=None)
    if G["mode"] == "daily":
        for i, col in enumerate(E.daily_opening(today_key())):
            E.drop_disc(G["board"], col, (i % 2) + 1)
        G["turn"] = 1


def ai_thinking():
    return not G["over"] and G["mode"] != "2p" and G["turn"] == 2


def play_move(col):
    board = G["board"]
    row = E.drop_disc(board, col, G["turn"])
    if row < 0:
        G["note"] = True
        G["last_note"] = "That column is full. Pick another one."
        return
    G["history"].append({"row": row, "col": col, "player": G["turn"]})
    G["redo"] = []
    play_sfx("drop")
    win = E.find_win(board)
    if win or E.is_full(board):
        finish(win)
        return
    G["turn"] = 3 - G["turn"]


@app.route("/play/<int:col>")
def play(col):
    if G.get("active") and not G["over"] and not ai_thinking() and 0 <= col < E.COLS:
        play_move(col)
    return redirect(url_for("game"))


@app.route("/ai")
def ai_move():
    if G.get("active") and ai_thinking():
        depth = 4 if G["mode"] == "daily" else AI_DEPTH[G["level"]]
        chance = 0.05 if G["mode"] == "daily" else MISTAKE[G["level"]]
        open_cols = [c for c in range(E.COLS) if E.lowest_empty_row(G["board"], c) >= 0]
        if random.random() < chance:
            col = random.choice(open_cols)   # the AI makes a mistake
        else:
            col = E.best_move(G["board"], 2, depth)
        play_move(col)
    return redirect(url_for("game"))


@app.route("/rematch")
def rematch():
    if G.get("active"):
        new_round()
    return redirect(url_for("game"))


@app.route("/back")
def back_to_setup():
    S["name1"] = S["name2"] = ""   # names are cleared so different people can play
    G.clear()
    G["active"] = False
    return redirect(url_for("game"))


# ---------- Undo / Redo ----------

def can_undo():
    needed = 1 if G["mode"] == "2p" else 2
    return not G["over"] and not ai_thinking() and len(G["history"]) >= needed


def can_redo():
    return not (G["over"] or ai_thinking() or not G["redo"])


@app.route("/undo")
def undo():
    if G.get("active") and can_undo():
        count = 1 if G["mode"] == "2p" else 2
        removed = G["history"][-count:]
        del G["history"][-count:]
        for m in removed:
            E.remove_disc(G["board"], m["row"], m["col"])
        G["redo"].append(removed)
        G["turn"] = removed[0]["player"]
        Sound.play("click")
    return redirect(url_for("game"))


@app.route("/redo")
def redo():
    if G.get("active") and can_redo():
        group = G["redo"].pop()
        for m in group:
            G["board"][m["row"]][m["col"]] = m["player"]
            G["history"].append(m)
        G["turn"] = 3 - group[-1]["player"]
        Sound.play("click")
    return redirect(url_for("game"))


# ---------- Game over ----------

def finish(win):
    G["over"] = True
    G["win"] = win
    record(win)
    names = G["names"]
    if not win:
        title, text, sound = "🤝 It is a draw!", "Nobody wins this time.", "draw"
    elif G["mode"] == "2p":
        title, text, sound = "🎉 " + names[win["player"] - 1] + " wins!", "Well played both of you.", "win"
    elif win["player"] == 1:
        title, text, sound = "🎉 " + names[0] + " wins!", "You beat the AI.", "win"
    else:
        title, text, sound = "🤖 AI wins!", "Try again, you can do it.", "lose"
    play_sfx(sound)
    G["modal"] = (title, text)


def record(win):
    mode, names = G["mode"], G["names"]
    outcome = "draw" if not win else "won" if win["player"] == 1 else "lost"
    if mode == "ai":
        ai = Store.get("ai", {"wins": 0, "losses": 0, "draws": 0})
        ai[{"won": "wins", "lost": "losses", "draw": "draws"}[outcome]] += 1
        Store.set("ai", ai)
    elif mode == "2p":
        two = Store.get("2p", {"p1": 0, "p2": 0, "draws": 0})
        if not win:
            two["draws"] += 1
        elif win["player"] == 1:
            two["p1"] += 1
        else:
            two["p2"] += 1
        Store.set("2p", two)
    else:
        daily = Store.get("daily", {})
        if daily.get(today_key()) != "won":
            daily[today_key()] = outcome
        Store.set("daily", daily)

    label = {"ai": "vs AI", "2p": " vs ".join(names), "daily": "Daily Challenge"}[mode]
    if not win:
        text = "draw"
    elif mode == "2p":
        text = names[win["player"] - 1] + " won"
    else:
        text = "you " + outcome
    recent = Store.get("recent", [])
    recent.insert(0, today_key() + " · " + label + ": " + text)
    Store.set("recent", recent[:8])


# ---------- Scores page + Alpha-Beta test ----------

@app.route("/scores")
def scores():
    daily = Store.get("daily", {})
    return render_template(
        "scores.html",
        ai=Store.get("ai", {"wins": 0, "losses": 0, "draws": 0}),
        two=Store.get("2p", {"p1": 0, "p2": 0, "draws": 0}),
        daily_wins=sum(1 for r in daily.values() if r == "won"),
        today=daily.get(today_key()) or "not played",
        recent=Store.get("recent", []),
        speed=SPEED, confirm=request.args.get("confirm"))


@app.route("/scores/reset", methods=["POST"])
def reset_scores():
    Store.set("ai", {"wins": 0, "losses": 0, "draws": 0})
    Store.set("2p", {"p1": 0, "p2": 0, "draws": 0})
    Store.set("daily", {})
    Store.set("recent", [])
    return redirect(url_for("scores"))


@app.route("/scores/test")
def speed_test():
    SPEED.clear()
    for depth in (2, 3, 4, 5):
        cells = []
        for pruning in (True, False):
            E.Engine["pruning"] = pruning
            E.Engine["nodes"] = 0
            start = time.perf_counter()
            E.best_move(E.new_board(), 2, depth)
            ms = round((time.perf_counter() - start) * 1000)
            cells.append("{:,} positions, {} ms".format(E.Engine["nodes"], ms))
        SPEED.append((depth, cells[0], cells[1]))
    E.Engine["pruning"] = True
    return redirect(url_for("scores") + "#speed")


# ---------- Settings + sound ----------

@app.route("/settings")
def settings():
    return render_template("settings.html", volume=Sound.volume,
                           music_toggle="Music: ON" if music_is_on() else "Music: OFF",
                           sfx_toggle=Sound.sfx_toggle())


@app.route("/toggle/<what>")
def toggle(what):
    if what == "music":
        if ONLINE:
            session["music"] = not session.get("music", True)
        else:
            Sound.set_music(not Sound.music_on)
    elif what == "sfx":
        if ONLINE:
            session["sfx"] = not session.get("sfx", True)
        else:
            Sound.set_sfx(not Sound.sfx_on)
            Sound.play("click")
    return back()


@app.route("/volume", methods=["POST"])
def volume():
    Sound.set_volume(max(0.0, min(1.0, float(request.form.get("volume", 0.5)))))
    return redirect(url_for("settings"))


@app.route("/sound/<name>")
def try_sound(name):
    if name in ("drop", "win", "lose"):
        Sound.play(name)
    return back()


# ---------- Start (only when you run: python app.py on your own computer) ----------

def audio_loop():
    while True:
        Sound.update()
        time.sleep(0.02)


if __name__ == "__main__":
    Sound.init()
    Sound.start_music()
    threading.Thread(target=audio_loop, daemon=True).start()
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
