# 🔴🟡 Blast Four

A colourful **Connect Four** game you play in your browser, built entirely in **Python** with **Flask**: no JavaScript. Play against a Minimax AI with Alpha-Beta pruning, challenge a friend, or take on a new Daily Challenge every day.

![Blast Four gameplay](docs/game.png)

## ✨ Features

- 🤖 **Player vs AI** with three difficulty levels (Easy, Medium, Hard) and a choice of who starts
- 👥 **Two-player mode** on the same computer
- 📅 **Daily Challenge** with the same 4-move opening for everyone on a given date
- ↩ **Undo / Redo** for every move
- 🎨 **Custom names and disc colours**
- 🏆 **Saved scores**, win/loss/draw counts, and a recent-games list
- 🧠 **Alpha-Beta ON vs OFF test** that shows how many positions the AI checks with and without pruning
- 🎵 **Synthesised music and sound effects**: no audio files, every sound is generated in code
- 🌈 Animated gradient background with floating bubbles and a drop animation for discs

## 📸 Screenshots

| Home | Setup |
|---|---|
| ![Home](docs/home.png) | ![Setup](docs/setup.png) |

![Scores and Alpha-Beta test](docs/scores.png)

## 🚀 Getting started

**Requirements:** Python 3.8 or newer (developed on Python 3.12).

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/BLAST_FOUR.git
cd BLAST_FOUR

# 2. (Recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the game
python app.py
```

Your browser opens automatically at **http://127.0.0.1:5000**. If it doesn't, open that address yourself.

## 🎮 How to play

1. Click **Play** and choose a mode: Player vs AI, Player 1 vs Player 2, or Daily Challenge.
2. Enter your name, pick a colour, and (against the AI) choose a level.
3. Click any cell in a column to drop your disc into it.
4. Connect **four discs in a row**: horizontally, vertically, or diagonally, before your opponent does.
5. If the board fills up with no winner, it's a draw.

| Level | AI search depth | Chance of a random mistake |
|---|---|---|
| Easy | 2 | 40% |
| Medium | 3 | 20% |
| Hard | 5 | 5% |

The **Daily Challenge** uses a strong AI (depth 4, 5% mistakes). You always move first, after four pre-placed opening discs that are generated from today's date.

## 🧠 How the AI works

The AI in [`engine.py`](engine.py) uses **Minimax with Alpha-Beta pruning**:

- **Minimax** looks several moves ahead, assuming both players play their best.
- **Alpha-Beta pruning** skips branches that cannot change the final decision, so the AI searches faster without changing its answer.
- **Move ordering** tries the centre column first, which makes pruning more effective.
- **Evaluation function** scores all 69 possible four-cell windows on the board (and gives a small bonus for centre-column discs) when the search reaches its depth limit.
- **Ties** between equally good moves are broken randomly, so the AI doesn't play the same game every time.

### Alpha-Beta in numbers

Positions checked when the AI picks its first move on an empty board (from the **Scores → Run test** page):

| Depth | Pruning ON | Pruning OFF |
|---|---|---|
| 2 | 56 | 56 |
| 3 | 147 | 399 |
| 4 | 600 | 2,800 |
| 5 | 1,771 | 19,607 |

At depth 5, pruning checks about **11× fewer positions**. Timings vary by computer, so run the test on your own machine to see them.

## 📁 Project structure

```
BLAST_FOUR/
├── app.py              # Flask app: routes, game flow, scores, settings
├── engine.py           # Game rules, win detection, Minimax + Alpha-Beta AI
├── sound.py            # Music and sound effects synthesised with pygame
├── storage.py          # Saves scores and settings to blast4_save.json
├── requirements.txt    # Python dependencies
├── templates/          # Jinja2 pages: base, index, game, scores, settings
├── static/
│   └── style.css       # All styling and animations
└── docs/               # Screenshots used in this README
```

## 🛠 Built with

- [Python](https://www.python.org/)
- [Flask](https://flask.palletsprojects.com/): web framework and Jinja2 templates
- [pygame](https://www.pygame.org/): audio synthesis and playback only
- Plain HTML and CSS: no JavaScript

## ⚠️ Good to know

- **Local use only.** Sound plays through the computer that runs the game, and the game state is shared by everyone who connects, so it's designed for one player (or two sharing a screen), not for public hosting.
- **Scores** are saved in `blast4_save.json` next to `app.py`. Delete the file, or use **Scores → Reset scores**, to start fresh.
- **No sound?** The game runs silently if no audio device is found.
- **Port 5000 already in use?** On macOS, AirPlay Receiver can take port 5000. Turn it off in System Settings, or change `port=5000` at the bottom of `app.py` (and the URL on the line above it).

## 📄 License

Released under the [MIT License](LICENSE).
