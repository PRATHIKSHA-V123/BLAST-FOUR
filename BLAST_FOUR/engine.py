# ===== Game rules and AI (Minimax + Alpha-Beta) for Blast Four =====
import random

ROWS = 6
COLS = 7
SEARCH_ORDER = [3, 2, 4, 1, 5, 0, 6]  # centre first = better pruning
DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]

# pruning = Alpha-Beta ON/OFF, nodes = positions checked by the AI
Engine = {"pruning": True, "nodes": 0}

# Every possible group of four cells (69 in total)
WINDOWS = []
for r in range(ROWS):
    for c in range(COLS):
        for dr, dc in DIRECTIONS:
            end_row = r + 3 * dr
            end_col = c + 3 * dc
            if end_row < 0 or end_row >= ROWS or end_col < 0 or end_col >= COLS:
                continue
            WINDOWS.append([(r + k * dr, c + k * dc) for k in range(4)])


def new_board():
    return [[0] * COLS for _ in range(ROWS)]


def lowest_empty_row(board, col):
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == 0:
            return row
    return -1  # column is full


def drop_disc(board, col, player):
    row = lowest_empty_row(board, col)
    if row >= 0:
        board[row][col] = player
    return row


def remove_disc(board, row, col):
    board[row][col] = 0


def is_full(board):
    return all(cell != 0 for cell in board[0])


# Returns {"player", "cells"} if someone has four in a row, otherwise None
def find_win(board):
    for cells in WINDOWS:
        first = board[cells[0][0]][cells[0][1]]
        if first and all(board[r][c] == first for r, c in cells):
            return {"player": first, "cells": cells}
    return None


def score_window(values, me):
    mine = values.count(me)
    theirs = values.count(3 - me)
    if mine and theirs:
        return 0
    points = [0, 1, 6, 40][mine or theirs]
    return points if mine else -points


def evaluate(board, me):
    score = 0
    for r in range(ROWS):
        if board[r][3] == me:
            score += 3
        elif board[r][3] == 3 - me:
            score -= 3
    for cells in WINDOWS:
        score += score_window([board[r][c] for r, c in cells], me)
    return score


def minimax(board, depth, alpha, beta, turn, me):
    Engine["nodes"] += 1
    win = find_win(board)
    if win:
        return 100000 + depth if win["player"] == me else -100000 - depth
    if is_full(board):
        return 0
    if depth == 0:
        return evaluate(board, me)

    maximizing = turn == me
    best = float("-inf") if maximizing else float("inf")

    for col in SEARCH_ORDER:
        row = drop_disc(board, col, turn)
        if row < 0:
            continue
        score = minimax(board, depth - 1, alpha, beta, 3 - turn, me)
        remove_disc(board, row, col)

        if maximizing:
            best = max(best, score)
            alpha = max(alpha, best)
        else:
            best = min(best, score)
            beta = min(beta, best)
        if Engine["pruning"] and alpha >= beta:
            break  # skip useless branches
    return best


# Choose a column for "player"; ties are broken randomly
def best_move(board, player, depth):
    scores = [None] * COLS
    for col in SEARCH_ORDER:
        row = drop_disc(board, col, player)
        if row < 0:
            continue
        scores[col] = minimax(board, depth - 1, float("-inf"), float("inf"), 3 - player, player)
        remove_disc(board, row, col)
    best = max(s for s in scores if s is not None)
    ties = [col for col in SEARCH_ORDER if scores[col] == best]
    return random.choice(ties)


# Daily Challenge: the same 4 opening moves for everyone on a given date
def daily_opening(date_text):
    seed = 0
    for ch in date_text:
        seed = (seed * 31 + ord(ch)) & 0xFFFFFFFF
    columns = []
    for _ in range(4):
        seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
        columns.append(int(seed / 4294967296 * COLS))
    return columns  # played as player 1, 2, 1, 2