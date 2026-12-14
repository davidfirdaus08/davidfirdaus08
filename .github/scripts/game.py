"""Tic-tac-toe untuk README profil GitHub. Pengunjung = X, bot = O."""
import json
import os
import random
import re
import time
from pathlib import Path
from urllib.parse import quote

REPO = os.environ.get("GITHUB_REPOSITORY", "davidfirdaus08/davidfirdaus08")
STATE = Path(".github/game-state.json")
README = Path("README.md")
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6),
         (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def new_state():
    return {"board": [""] * 9, "over": False,
            "score": {"X": 0, "O": 0, "draw": 0},
            "message": "Papan baru. Silakan mulai!"}


def result(board):
    for a, b, c in LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return None if "" in board else "draw"


def bot_move(board):
    empty = [i for i, v in enumerate(board) if not v]
    # Menang kalau bisa, kalau tidak blokir pengunjung
    for mark in ("O", "X"):
        for i in empty:
            trial = board.copy()
            trial[i] = mark
            if result(trial) == mark:
                return i
    # Sesekali asal jalan, supaya bot masih bisa dikalahkan
    if random.random() < 0.3:
        return random.choice(empty)
    if 4 in empty:
        return 4
    return random.choice([i for i in empty if i in (0, 2, 6, 8)] or empty)


def play(state, title, user):
    """Ubah state sesuai judul issue, kembalikan balasan untuk pemain."""
    if title == "ttt|new":
        if not state["over"]:
            return "Game masih berjalan, lanjutkan dulu ya."
        state.update(board=[""] * 9, over=False,
                     message=f"Game baru dimulai oleh @{user}.")
        return "Game baru dimulai!"

    match = re.fullmatch(r"ttt\|move\|([1-9])", title)
    if not match:
        return "Perintah tidak dikenal."
    cell = int(match.group(1)) - 1
    if state["over"] or state["board"][cell]:
        return "Kotak itu sudah tidak tersedia. Refresh profil lalu coba lagi."

    # Anti-spam: satu pemain hanya boleh melangkah sekali per menit
    last = state.setdefault("last", {})
    if time.time() - last.get(user, 0) < 60:
        return "Tunggu 1 menit sebelum melangkah lagi ya."
    last[user] = time.time()

    board = state["board"]
    board[cell] = "X"
    end = result(board)
    if not end:
        board[bot_move(board)] = "O"
        end = result(board)

    if end:
        state["over"] = True
        state["score"][end] += 1
        text = {"X": f"@{user} menang!",
                "O": f"Bot menang melawan @{user}.",
                "draw": f"Seri! Langkah terakhir oleh @{user}."}[end]
    else:
        text = f"Langkah terakhir: @{user} di kotak {cell + 1}. Giliran berikutnya!"
    state["message"] = text
    return text


def link(title):
    body = quote("Tekan 'Submit new issue'. Judulnya jangan diubah.")
    return f"https://github.com/{REPO}/issues/new?title={quote(title)}&body={body}"


def icon(name, color="E3B341", size=18, alt=""):
    return (f'<img src="https://api.iconify.design/lucide/{name}.svg?color=%23{color}" '
            f'width="{size}" height="{size}" align="center" alt="{alt}" />')


def render(state):
    cells = []
    for i, v in enumerate(state["board"]):
        if v:
            cells.append(icon("x", "E3B341", 32, "X") if v == "X"
                         else icon("circle", "58A6FF", 32, "O"))
        elif state["over"]:
            cells.append(icon("minus", "8B949E", 32, "kosong"))
        else:
            square = icon("square", "8B949E", 32, f"Pilih kotak {i + 1}")
            cells.append(f"[{square}]({link(f'ttt|move|{i + 1}')})")
    s = state["score"]
    out = ['<div align="center">', "", "| | | |", "|:-:|:-:|:-:|"]
    out += [f"| {' | '.join(cells[r:r + 3])} |" for r in (0, 3, 6)]
    out += ["", f"**{state['message']}**", ""]
    if state["over"]:
        out += [f"{icon('rotate-ccw')} [Main lagi]({link('ttt|new')})", ""]
    out += [f"{icon('trophy')} Pengunjung: **{s['X']}** · {icon('bot')} Bot: **{s['O']}** · {icon('handshake')} Seri: **{s['draw']}**",
            "", "</div>"]
    return "\n".join(out)


def main():
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else new_state()
    title = os.environ.get("ISSUE_TITLE", "")
    reply = play(state, title, os.environ.get("ISSUE_USER", "tamu")) if title else "Papan dibuat."

    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False), "utf-8")
    readme = README.read_text("utf-8")
    block = f"<!-- TTT:START -->\n{render(state)}\n<!-- TTT:END -->"
    readme, n = re.subn(r"<!-- TTT:START -->.*?<!-- TTT:END -->",
                        lambda _: block, readme, flags=re.S)
    if n != 1:
        raise SystemExit("Penanda TTT:START / TTT:END tidak ditemukan di README.md")
    README.write_text(readme, "utf-8")
    Path(os.environ.get("REPLY_FILE", "/tmp/reply.txt")).write_text(reply, "utf-8")


if __name__ == "__main__":
    main()
