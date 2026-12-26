"""Generate an auto-playing tic-tac-toe SVG for the profile README.

A visitor (X) plays a short match against Arjun Kotha's minimax bot (O); the
bot never loses. The whole match is one CSS-animated SVG that loops forever.

    python3 scripts/ttt.py   # writes assets/ttt-demo.svg
"""
import functools
import pathlib

BOT = "ARJUN KOTHA"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "ttt-demo.svg"

LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
H, B, E = "x", "o", "-"

# (who starts, visitor's opening cell, visitor blunders once?)
GAMES = [(H, 4, True), (B, None, False), (H, 2, True)]
STEP, HOLD, START = 0.9, 2.4, 0.8  # seconds per move, pause after each game, pause before first move

# ---------- game logic ----------

def win_line(b):
    return next((l for l in LINES if b[l[0]] != E and b[l[0]] == b[l[1]] == b[l[2]]), None)


def put(b, i, p):
    return b[:i] + p + b[i + 1:]


def free(b):
    return [i for i in range(9) if b[i] == E]


@functools.lru_cache(None)
def score(b, turn):
    """Minimax from the bot's view: win sooner > draw > lose later."""
    line = win_line(b)
    if line:
        return 10 + b.count(E) if b[line[0]] == B else -10 - b.count(E)
    if E not in b:
        return 0
    nxt = H if turn == B else B
    vals = [score(put(b, i, turn), nxt) for i in free(b)]
    return max(vals) if turn == B else min(vals)


def bot_move(b):
    return max(free(b), key=lambda i: score(put(b, i, B), H))


def visitor_move(b, opening, blunder, n):
    if n == 0 and opening is not None:
        return opening
    if blunder and n >= 1:
        bad = [i for i in free(b) if score(put(b, i, H), B) > 0]
        if bad:
            return bad[-1]
    return min(free(b), key=lambda i: score(put(b, i, H), B))  # best defence


def play(first, opening, blunder):
    """Return ([(cell, player)], winning line or None)."""
    b, turn, moves, n, blundered = E * 9, first, [], 0, False
    while not win_line(b) and E in b:
        if turn == H:
            i = visitor_move(b, opening, blunder and not blundered, n)
            blundered |= n >= 1 and score(put(b, i, H), B) > 0
            n += 1
        else:
            i = bot_move(b)
        b = put(b, i, turn)
        moves.append((i, turn))
        turn = B if turn == H else H
    line = win_line(b)
    assert not line or b[line[0]] == B, "visitor won"  # the bot must never lose
    return moves, line

# ---------- SVG ----------

FONT = "'Segoe UI',Helvetica,Arial,sans-serif"
BG, TILE, EDGE, XC, OC, DIM, FG = "#0d1117", "#161b2e", "#2a3150", "#ff5c8a", "#4cc9f0", "#5b6587", "#e6edf3"
W, HT, TS, GAP = 360, 530, 92, 10
BX, BY = (W - (3 * TS + 2 * GAP)) // 2, 136  # board origin
SY = 500  # status line y


def cell_xy(i):
    return BX + (i % 3) * (TS + GAP) + TS // 2, BY + (i // 3) * (TS + GAP) + TS // 2


def text(x, y, s, fill, size, weight=700, spacing=1.5):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" fill="{fill}" font-size="{size}" '
            f'font-weight="{weight}" font-family="{FONT}" letter-spacing="{spacing}">{s}</text>')


def mark(i, p):
    x, y = cell_xy(i)
    if p == H:
        d = 18
        return (f'<path d="M{x-d} {y-d}L{x+d} {y+d}M{x+d} {y-d}L{x-d} {y+d}" stroke="{XC}" '
                f'stroke-width="11" stroke-linecap="round"/>')
    return f'<circle cx="{x}" cy="{y}" r="20" fill="none" stroke="{OC}" stroke-width="11"/>'


def timeline():
    """Return ([(svg fragment, t_on, t_off)], loop length in seconds)."""
    parts, scores = [], [(0.0, 0, 0)]  # scores: (time it takes effect, bot wins, draws)
    t, w, d = START, 0, 0
    parts.append((text(W // 2, SY, "VISITOR vs ARJUN · LET'S GO", FG, 13), 0, START))
    for g, (first, opening, blunder) in enumerate(GAMES, 1):
        moves, line = play(first, opening, blunder)
        end_moves = t + STEP * len(moves)
        end = end_moves + HOLD
        for n, (i, p) in enumerate(moves):
            who, col = ("VISITOR'S MOVE", XC) if p == H else (f"{BOT} IS THINKING…", OC)
            parts.append((text(W // 2, SY, f"GAME {g}/{len(GAMES)} · {who}", col, 13), t, t + STEP))
            parts.append((mark(i, p), t + STEP * 0.6, end))  # mark lands late in its turn
            t += STEP
        if line:
            w += 1
            (x1, y1), (x2, y2) = cell_xy(line[0]), cell_xy(line[2])
            parts.append((f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{OC}" stroke-width="8" '
                          f'stroke-linecap="round" opacity=".9"/>', end_moves, end))
            parts.append((text(W // 2, SY, f"{BOT} WINS", OC, 14), end_moves, end))
        else:
            d += 1
            parts.append((text(W // 2, SY, "DRAW · NOBODY BEATS ARJUN", FG, 14), end_moves, end))
        scores.append((end_moves, w, d))
        t = end
    parts.append((text(W // 2, SY, f"{BOT} NEVER LOSES", FG, 14), t, t + HOLD))
    total = t + HOLD
    for k, (on, w, d) in enumerate(scores):
        off = scores[k + 1][0] if k + 1 < len(scores) else total
        parts.append((text(80, 84, w, OC, 40, 800, 0), on, off))
        parts.append((text(W // 2, 84, d, DIM, 26, 800, 0), on, off))
    return parts, total


def keyframes(on, off, total, fade=0.12):
    p = lambda s: f"{100 * s / total:.3f}%"
    if on <= 0:
        return f"0%,{p(off - fade)}{{opacity:1}}{p(off)},100%{{opacity:0}}"
    if off >= total:
        return f"0%,{p(on)}{{opacity:0}}{p(on + fade)},100%{{opacity:1}}"
    return f"0%,{p(on)}{{opacity:0}}{p(on + fade)},{p(off - fade)}{{opacity:1}}{p(off)},100%{{opacity:0}}"


def render():
    parts, total = timeline()
    css = "".join(f"@keyframes a{k}{{{keyframes(on, off, total)}}}"
                  f".a{k}{{opacity:0;animation:a{k} {total:.2f}s linear infinite}}"
                  for k, (_, on, off) in enumerate(parts))
    body = "".join(f'<g class="a{k}">{frag}</g>' for k, (frag, _, _) in enumerate(parts))
    tiles = "".join(
        f'<rect x="{cell_xy(i)[0] - TS // 2}" y="{cell_xy(i)[1] - TS // 2}" width="{TS}" height="{TS}" rx="18" '
        f'fill="{TILE}" stroke="{EDGE}" stroke-width="2"/>' for i in range(9))
    static = (f'<rect x="1" y="1" width="{W - 2}" height="{HT - 2}" rx="22" fill="{BG}" stroke="{EDGE}" stroke-width="2"/>'
              + text(80, 40, BOT, OC, 12) + text(W // 2, 52, "DRAWS", DIM, 11, 700, 1)
              + text(W - 80, 40, "VISITOR", XC, 12) + text(W - 80, 84, 0, XC, 40, 800, 0)
              + f'<line x1="24" y1="108" x2="{W - 24}" y2="108" stroke="{EDGE}"/>' + tiles)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{HT}" viewBox="0 0 {W} {HT}" '
           f'role="img" aria-label="Arjun Kotha plays tic-tac-toe against a visitor and never loses">'
           f'<style>{css}</style>{static}{body}</svg>\n')
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(svg)
    print(f"{OUT.name}: {len(parts)} animated parts, {total:.1f}s loop, {len(svg) // 1024} KB")


if __name__ == "__main__":
    for first, opening, blunder in GAMES:  # self-check: describe each game's result
        moves, line = play(first, opening, blunder)
        print("bot wins" if line else "draw", [i for i, _ in moves])
    render()
