"""Generate a static, link-driven tic-tac-toe for the profile README.

Every position where it's the visitor's turn is a page in game/; each empty
tile links to the page after the visitor's move and the bot's minimax reply.
No JS, Actions or server: each visitor walks their own path of links.

    python3 scripts/ttt.py            # write assets/ttt, game/, README section
    python3 scripts/ttt.py --preview  # also write preview/ (gitignored) to play locally
"""
import functools
import pathlib
import re
import shutil
import sys

USER = "Phoenix1531"
BOT = "Arjun Kotha"
GAMES = 3  # games per match; starter alternates, visitor starts game 1
REPO = f"https://github.com/{USER}/{USER}/blob/main"
PROFILE = f"https://github.com/{USER}"
ROOT = pathlib.Path(__file__).resolve().parent.parent
GAME, ASSETS, PREVIEW = ROOT / "game", ROOT / "assets" / "ttt", ROOT / "preview"

LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
H, B, E = "x", "o", "-"  # visitor, bot, empty

# ---------- game logic ----------

def win_line(b):
    for line in LINES:
        i, j, k = line
        if b[i] != E and b[i] == b[j] == b[k]:
            return line
    return None


def done(b):
    line = win_line(b)
    return b[line[0]] if line else (E not in b and "draw")


@functools.lru_cache(None)
def score(b, turn):
    """Minimax from the bot's view: win sooner > draw > lose later."""
    line = win_line(b)
    if line:
        return 10 + b.count(E) if b[line[0]] == B else -10 - b.count(E)
    if E not in b:
        return 0
    nxt = H if turn == B else B
    vals = [score(put(b, i, turn), nxt) for i in range(9) if b[i] == E]
    return max(vals) if turn == B else min(vals)


def put(b, i, p):
    return b[:i] + p + b[i + 1:]


def bot_move(b):
    # first best move wins ties, so play is deterministic
    return max((i for i in range(9) if b[i] == E), key=lambda i: score(put(b, i, B), H))


def after(b, i):
    """Board after the visitor plays i and the bot replies (if the game isn't over)."""
    nb = put(b, i, H)
    return nb if done(nb) else put(nb, bot_move(nb), B)


def key(g, w, d, b):
    return f"{g}{w}{d}-{b}"


def start(g, w, d):
    b = E * 9
    if g % 2 == 0:  # bot starts even games
        b = put(b, bot_move(b), B)
    return key(g, w, d, b)

# ---------- SVG assets ----------

FONT = "font-family=\"'Segoe UI',Helvetica,Arial,sans-serif\""
BG, TILE, EDGE, XC, OC, DIM = "#0d1117", "#161b2e", "#2a3150", "#ff5c8a", "#4cc9f0", "#5b6587"


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>\n'


def tile(fill=TILE, stroke=EDGE, sw=2):
    return f'<rect x="4" y="4" width="96" height="96" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


X_MARK = f'<path d="M34 34L70 70M70 34L34 70" stroke="{XC}" stroke-width="11" stroke-linecap="round"/>'
O_MARK = f'<circle cx="52" cy="52" r="20" fill="none" stroke="{OC}" stroke-width="11"/>'

CELLS = {
    "empty": tile() + f'<circle cx="52" cy="52" r="4" fill="{DIM}"/>',
    "off": tile("#11151f", "#1c2135"),
    "x": tile() + X_MARK,
    "o": tile() + O_MARK,
    "o-win": tile("#10314a", OC, 3) + O_MARK,
}


def button(label, color):
    return svg(150, 46, f'<rect x="1" y="1" width="148" height="44" rx="22" fill="{TILE}" stroke="{color}" stroke-width="2"/>'
                        f'<text x="75" y="29" text-anchor="middle" fill="{color}" font-size="15" font-weight="700" {FONT} letter-spacing="1">{label}</text>')


BUTTONS = {"next": ("NEXT GAME ▶", OC), "restart": ("↺ RESTART", DIM),
           "rematch": ("↺ REMATCH", XC), "profile": ("← PROFILE", DIM)}

STATUS = {"start": ("YOU START · TAP A TILE", "#e6edf3"), "move": ("YOUR MOVE", XC),
          "bot": (f"{BOT.upper()} WINS", OC), "draw": ("DRAW", "#e6edf3"), "end": ("MATCH OVER", OC)}


def scoreboard(g, w, d, status):
    label, color = STATUS[status]
    starter = "YOU START" if g % 2 else f"{BOT.split()[0].upper()} STARTS"
    return svg(312, 124,
        f'<rect x="1" y="1" width="310" height="122" rx="20" fill="{BG}" stroke="{EDGE}" stroke-width="2"/>'
        f'<text x="70" y="30" text-anchor="middle" fill="{OC}" font-size="12" font-weight="700" {FONT} letter-spacing="1.5">{BOT.upper()}</text>'
        f'<text x="70" y="70" text-anchor="middle" fill="{OC}" font-size="38" font-weight="800" {FONT}>{w}</text>'
        f'<text x="156" y="44" text-anchor="middle" fill="{DIM}" font-size="11" font-weight="700" {FONT} letter-spacing="1">DRAWS</text>'
        f'<text x="156" y="70" text-anchor="middle" fill="{DIM}" font-size="24" font-weight="800" {FONT}>{d}</text>'
        f'<text x="242" y="30" text-anchor="middle" fill="{XC}" font-size="12" font-weight="700" {FONT} letter-spacing="1.5">YOU</text>'
        f'<text x="242" y="70" text-anchor="middle" fill="{XC}" font-size="38" font-weight="800" {FONT}>0</text>'
        f'<line x1="20" y1="86" x2="292" y2="86" stroke="{EDGE}" stroke-width="1"/>'
        f'<text x="156" y="109" text-anchor="middle" fill="{color}" font-size="12" font-weight="700" {FONT} letter-spacing="1">'
        f'GAME {g}/{GAMES} · ' + (f'{starter} · ' if status == "move" else '') + f'{label}</text>')

# ---------- pages ----------

def img(src, alt, w, h):
    return f'<img src="{src}" alt="{alt}" width="{w}" height="{h}">'


def board(b, link, asset, here, final=False):
    """3x3 tiles as linked images; link(i) gives the href for an empty tile.
    Other tiles link to `here`: GitHub links bare images to the raw file otherwise."""
    line = win_line(b) or ()
    rows = []
    for r in range(3):
        cells = ""
        for i in range(r * 3, r * 3 + 3):
            if b[i] == B:
                name = "o-win" if i in line else "o"
            elif b[i] == H:
                name = "x"
            else:
                name = "off" if final else "empty"
            pic = img(f"{asset}/{name}.svg", name, 104, 104)
            cells += f'<a href="{link(i) if name == "empty" else here}">{pic}</a>'
        rows.append(cells)
    return "<br>\n".join(rows)


def page(g, w, d, b):
    """Return (html for the page, keys it links to)."""
    a = "../assets/ttt"  # relative to game/
    here = f"{key(g, w, d, b)}.md"
    res = done(b)
    sb = lambda st, w_, d_: (f"sb-{g}-{w_}-{d_}-{st}", (g, w_, d_, st))
    if not res:
        name, args = sb("move", w, d)
        nexts = [key(g, w, d, after(b, i)) for i in range(9) if b[i] == E]
        grid = board(b, lambda i: f"{key(g, w, d, after(b, i))}.md", a, here)
        nav = [("restart", f"{start(1, 0, 0)}.md"), ("profile", PROFILE)]
    else:
        assert res != H, f"visitor won: {b}"  # the bot must never lose
        w2, d2 = (w + 1, d) if res == B else (w, d + 1)
        last = g == GAMES
        name, args = sb("end" if last else ("bot" if res == B else "draw"), w2, d2)
        grid = board(b, None, a, here, final=True)
        if last:
            nexts, nav = [], [("rematch", f"{start(1, 0, 0)}.md"), ("profile", PROFILE)]
        else:
            nk = start(g + 1, w2, d2)
            nexts, nav = [nk], [("next", f"{nk}.md"), ("profile", PROFILE)]
    buttons = "".join(f'<a href="{h}">{img(f"{a}/{n}.svg", n, 150, 46)}</a>' for n, h in nav)
    html = (f'<p align="center"><a href="{here}">{img(f"{a}/{name}.svg", "scoreboard", 312, 124)}</a></p>\n\n'
            f'<p align="center">\n{grid}\n</p>\n\n<p align="center">{buttons}</p>\n')
    return html, nexts, (name, args)


def readme_section():
    a = "assets/ttt"
    first = E * 9
    grid = board(first, lambda i: f"{REPO}/game/{key(1, 0, 0, after(first, i))}.md", a, PROFILE)
    return (f'<h3 align="center">Think you can beat me at tic-tac-toe?</h3>\n\n'
            f'<p align="center"><a href="{PROFILE}">{img(f"{a}/sb-1-0-0-start.svg", "scoreboard", 312, 124)}</a></p>\n\n'
            f'<p align="center">\n{grid}\n</p>\n')


def main():
    for d in (GAME, ASSETS):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    for name, body in CELLS.items():
        (ASSETS / f"{name}.svg").write_text(svg(104, 104, body))
    for name, (label, color) in BUTTONS.items():
        (ASSETS / f"{name}.svg").write_text(button(label, color))
    boards = {"sb-1-0-0-start": (1, 0, 0, "start")}

    seen, todo = set(), [start(1, 0, 0)]
    while todo:
        k = todo.pop()
        if k in seen:
            continue
        seen.add(k)
        html, nexts, (name, args) = page(int(k[0]), int(k[1]), int(k[2]), k[4:])
        boards[name] = args
        (GAME / f"{k}.md").write_text(html)
        todo.extend(nexts)
    for name, args in boards.items():
        (ASSETS / f"{name}.svg").write_text(scoreboard(*args))

    readme = ROOT / "README.md"
    text = re.sub(r"<!-- TTT:START -->.*?<!-- TTT:END -->",
                  f"<!-- TTT:START -->\n{readme_section()}<!-- TTT:END -->",
                  readme.read_text(), flags=re.S)
    readme.write_text(text)
    print(f"{len(seen)} pages, {len(boards)} scoreboards")

    if "--preview" in sys.argv:
        preview(text)


PAGE_CSS = """body{background:#0d1117;color:#e6edf3;font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;margin:0}
main{max-width:880px;margin:32px auto;border:1px solid #30363d;border-radius:6px;padding:32px}
img{vertical-align:middle;max-width:100%}a{color:#4493f8}code{background:#262c36;padding:2px 5px;border-radius:4px}
.bar{max-width:880px;margin:16px auto 0;color:#7d8590;font-size:14px}"""


def preview(readme_md):
    """Approximate GitHub's dark file view so the game can be played from disk."""
    shutil.rmtree(PREVIEW, ignore_errors=True)
    (PREVIEW / "game").mkdir(parents=True)

    def wrap(body, crumb):
        body = (body.replace(f"{REPO}/game/", "/preview/game/").replace(PROFILE, "/preview/index.html")
                .replace('src="../assets/', 'src="/assets/').replace('src="assets/', 'src="/assets/'))
        body = re.sub(r'href="([^"]+)\.md"', r'href="\1.html"', body)
        return (f"<!DOCTYPE html><meta charset=utf-8><title>{crumb}</title><style>{PAGE_CSS}</style>"
                f'<div class="bar">{crumb}</div><main>{body}</main>')

    # README: only the HTML parts matter for the preview; markdown headings shown raw
    md = re.sub(r"^# (.*)$", r"<h1>\1</h1>", readme_md, flags=re.M)
    md = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", md)
    (PREVIEW / "index.html").write_text(wrap(md, f"{USER} / README.md (profile)"))
    for f in GAME.glob("*.md"):
        (PREVIEW / "game" / f"{f.stem}.html").write_text(wrap(f.read_text(), f"{USER} / game / {f.name}"))
    print(f"preview: python3 -m http.server -d {ROOT} 8765  →  http://localhost:8765/preview/index.html")


if __name__ == "__main__":
    main()
