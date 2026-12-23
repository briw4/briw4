#!/usr/bin/env python3
"""Build terminal.svg: an animated copy of the terminal on briwa.vercel.app (blue theme).

Edit config.json (projects, social links, whois text), then run:
    python3 terminal/generate.py
"""
import base64
import json
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text())
FONT = base64.b64encode((HERE / "jetbrains-mono.woff2").read_bytes()).decode()

# Colors of the blue theme of the portfolio
ACCENT = "#a5f3fc"        # --accent-text: prompt, banner, links
GLOW = "34,211,238"       # --accent: glow around the window
TEXT = "#e5e7eb"          # text-gray-200
TITLE = "#9ca3af"         # text-gray-400
BODY_BG = "#0d1117"
HEAD_BG = "#161b22"
HEAD_LINE = "#30363d"

BANNER = r"""$$\                 $$\
$$ |                \__|
$$$$$$$\   $$$$$$\  $$\ $$\  $$\  $$\  $$$$$$\
$$  __$$\ $$  __$$\ $$ |$$ | $$ | $$ | \____$$\
$$ |  $$ |$$ |  \__|$$ |$$ | $$ | $$ | $$$$$$$ |
$$ |  $$ |$$ |      $$ |$$ | $$ | $$ |$$  __$$ |
$$$$$$$  |$$ |      $$ |\$$$$$\$$$$  |\$$$$$$$ |
\_______/ \__|      \__| \_____\____/  \_______|""".split("\n")

# Layout, in px, matching the Tailwind classes of the site
PAD_OUT = 24                     # room for the glow
WIN_W = 820
HEAD_H = 40
BODY_H = 384                     # h-96
PAD = 16                         # p-4
VIEW_H = BODY_H - 2 * PAD
FS = 14                          # text-sm
LH = FS * 1.625                  # leading-relaxed
EMPTY_H = 20                     # min-h-[1.25rem]
CH = FS * 0.6                    # JetBrains Mono advance width
B_FS, B_LH = 12, 15              # banner: text-xs leading-tight

# Timing, in seconds
TYPE = 0.09                      # per typed character
THINK = 0.9                      # pause before the first command
ENTER = 0.35                     # pause after typing, before output
STAGGER = 0.07                   # between output lines
READ = 2.6                       # time to read an output before the next command
END_HOLD = 3.0

lines = []      # dict(y, h, t, spans or banner text, size)
typed = []      # dict(y, chars, t0) for animated commands
cursor = []     # (t, x, y) caret positions
scroll = [(0.0, 0.0)]
y = 0.0
t = 0.4


def add(spans, h=LH, when=None, banner=None):
    global y
    lines.append({"y": y, "h": h, "t": t if when is None else when, "spans": spans, "banner": banner})
    y += h
    bottom = y + LH  # keep the prompt line below visible
    if bottom > VIEW_H + scroll[-1][1]:
        scroll.append((lines[-1]["t"], bottom - VIEW_H))


# Banner and welcome text, shown at once like on page load
for row in BANNER:
    add(None, h=B_LH, banner=row)
add([], h=EMPTY_H)
add([("Welcome to your Portfolio Management System!", TEXT, False)])
add([("For the list of available commands, type 'help'.", TEXT, False)])


def command(cmd, output, wait=READ):
    """Show a new prompt, wait, type cmd, then print output lines."""
    global t
    prompt_y = y
    add([("portfolio>", ACCENT, False), (" ", TEXT, False)])
    base_x = len("portfolio> ") * CH
    cursor.append((t, base_x, prompt_y))
    t += wait
    typed.append({"y": prompt_y, "x": base_x, "chars": cmd, "t0": t})
    for i in range(len(cmd)):
        cursor.append((t + (i + 1) * TYPE, base_x + (i + 1) * CH, prompt_y))
    t += len(cmd) * TYPE + ENTER
    for spans in output:
        add(spans)
        t += STAGGER


command("whois", [[(CONFIG["whois"], TEXT, False)]], wait=THINK + 0.6)
command("projects", [[("Here are some of my projects:", TEXT, False)]] + [
    [("- ", TEXT, False), (p["title"], ACCENT, True), ("  [" + ", ".join(p["tags"]) + "]", TEXT, False)]
    for p in CONFIG["projects"]
])
command("social", [[(s["name"].ljust(13), TEXT, False), (s["url"], ACCENT, True)] for s in CONFIG["social"]])

# Final empty prompt with a blinking caret, shown right after the last output
final_y = y
add([("portfolio>", ACCENT, False)])
cursor.append((t, len("portfolio> ") * CH, final_y))
t += READ + END_HOLD
DUR = t


def pct(sec):
    return f"{100 * sec / DUR:.3f}%"


css = [
    f"@font-face{{font-family:JBM;src:url(data:font/woff2;base64,{FONT}) format('woff2');font-weight:100 800}}",
    f"text{{font-family:JBM,'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre;font-size:{FS}px;fill:{TEXT}}}",
    ".b{font-size:12px}",
    "a,.u{text-decoration:underline}",
    f".h{{opacity:0;animation:{DUR:.2f}s step-end infinite}}",
    "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}",
    ".blink{animation:blink 1s step-end infinite}",
]
classes = {}


def show_class(sec):
    """Class that hides an element until sec, then shows it until the loop restarts."""
    key = round(sec, 3)
    if key not in classes:
        name = f"s{len(classes)}"
        classes[key] = name
        css.append(f"@keyframes {name}{{0%{{opacity:0}}{pct(sec)}{{opacity:1}}99%{{opacity:0}}}}")
        css.append(f".{name}{{animation-name:{name}}}")
    return "h " + classes[key]


def baseline(line):
    size = B_FS if line["banner"] is not None else FS
    return line["y"] + line["h"] / 2 + size * 0.36


body = []
for line in lines:
    by = f"{baseline(line):.2f}"
    cls = show_class(line["t"])
    if line["banner"] is not None:
        body.append(f'<text class="b {cls}" x="0" y="{by}" fill="{ACCENT}" style="fill:{ACCENT}">{escape(line["banner"])}</text>')
        continue
    if not line["spans"]:
        continue
    underline = ' class="u"'
    parts = "".join(
        f'<tspan style="fill:{c}"{underline if u else ""}>{escape(s)}</tspan>' for s, c, u in line["spans"]
    )
    body.append(f'<text class="{cls}" x="0" y="{by}">{parts}</text>')

for cmd in typed:
    line = next(l for l in lines if l["y"] == cmd["y"])
    by = f"{baseline(line):.2f}"
    for i, ch in enumerate(cmd["chars"]):
        x = cmd["x"] + i * CH
        body.append(f'<text class="{show_class(cmd["t0"] + (i + 1) * TYPE)}" x="{x:.2f}" y="{by}">{escape(ch)}</text>')

# Caret: jumps along with typing, blinks while idle
frames = "".join(f"{pct(ts)}{{transform:translate({x:.2f}px,{cy + (LH - 17) / 2:.2f}px)}}" for ts, x, cy in cursor)
css.append(f"@keyframes caret{{0%{{transform:translate({cursor[0][1]:.2f}px,{cursor[0][2] + (LH - 17) / 2:.2f}px)}}{frames}}}")
css.append(f".caret{{animation:caret {DUR:.2f}s step-end infinite}}")
caret = f'<g class="caret"><rect class="blink" width="1.6" height="17" fill="{ACCENT}"/></g>'

# Scrolling of the terminal body
frames = "".join(f"{pct(ts)}{{transform:translateY({-off:.2f}px)}}" for ts, off in scroll)
css.append(f"@keyframes scroll{{0%{{transform:translateY(0)}}{frames}99%{{transform:translateY({-scroll[-1][1]:.2f}px)}}100%{{transform:translateY(0)}}}}")
css.append(f".scroll{{animation:scroll {DUR:.2f}s step-end infinite}}")

W = WIN_W + 2 * PAD_OUT
H = HEAD_H + BODY_H + 2 * PAD_OUT
X0, Y0 = PAD_OUT, PAD_OUT
title_x = X0 + 16 + 3 * 12 + 2 * 8 + 12

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<desc>Animated copy of the terminal on https://briwa.vercel.app - generated by terminal/generate.py</desc>
<style>{"".join(css)}</style>
<defs>
<filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="8"/></filter>
<clipPath id="win"><rect x="{X0}" y="{Y0}" width="{WIN_W}" height="{HEAD_H + BODY_H}" rx="12"/></clipPath>
<clipPath id="view"><rect x="0" y="0" width="{WIN_W - 2 * PAD}" height="{VIEW_H}"/></clipPath>
</defs>
<rect x="{X0 - 4}" y="{Y0 - 4}" width="{WIN_W + 8}" height="{HEAD_H + BODY_H + 8}" rx="16" fill="rgba({GLOW},0.55)" filter="url(#glow)"/>
<g clip-path="url(#win)">
<rect x="{X0}" y="{Y0}" width="{WIN_W}" height="{HEAD_H + BODY_H}" fill="{BODY_BG}"/>
<rect x="{X0}" y="{Y0}" width="{WIN_W}" height="{HEAD_H}" fill="{HEAD_BG}"/>
<rect x="{X0}" y="{Y0 + HEAD_H - 1}" width="{WIN_W}" height="1" fill="{HEAD_LINE}"/>
<circle cx="{X0 + 22}" cy="{Y0 + HEAD_H / 2}" r="6" fill="#ff5f56"/>
<circle cx="{X0 + 42}" cy="{Y0 + HEAD_H / 2}" r="6" fill="#ffbd2e"/>
<circle cx="{X0 + 62}" cy="{Y0 + HEAD_H / 2}" r="6" fill="#27c93f"/>
<text x="{title_x}" y="{Y0 + HEAD_H / 2 + 4}" style="font-size:12px;fill:{TITLE}">briwa@portfolio: ~</text>
<g transform="translate({X0 + PAD},{Y0 + HEAD_H + PAD})"><g clip-path="url(#view)"><g class="scroll">
{chr(10).join(body)}
{caret}
</g></g></g>
</g>
<rect x="{X0 + 0.5}" y="{Y0 + 0.5}" width="{WIN_W - 1}" height="{HEAD_H + BODY_H - 1}" rx="12" fill="none" stroke="{ACCENT}"/>
</svg>
"""

out = HERE / "terminal.svg"
out.write_text(svg)
print(f"{out} written: {len(svg) // 1024} KiB, loop {DUR:.1f}s")
