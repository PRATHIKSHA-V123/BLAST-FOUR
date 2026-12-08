# 🔴🟡 Blast Four

Deployed link https://blast-four.onrender.com

A colourful Connect Four game you play in your browser, built with Python and Flask. Drop discs, connect four in a row, and beat the AI before it beats you.

![Blast Four gameplay](docs/game.png)

## How to play

1. Choose a mode and enter your name.
2. Click a column to drop your disc.
3. Connect **four discs in a row** (across, up and down, or diagonally) before your opponent does.
4. If the board fills up with no winner, it's a draw.

## Game modes

- 🤖 **Player vs AI**: choose Easy, Medium or Hard
- 👥 **Two players**: play a friend on the same computer
- 📅 **Daily Challenge**: a new opening every day, the same for everyone

## Features

- Undo and redo your moves
- Pick your own names and disc colours
- Saved scores and recent games
- Music and sound effects

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## Built with

Python, Flask, pygame (sound), HTML and CSS.
