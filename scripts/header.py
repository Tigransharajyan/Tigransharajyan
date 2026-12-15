#!/usr/bin/env python3
"""Draw assets/header.svg: a living ASCII eye next to the name.

The eye is a handful of pre-rendered ASCII frames (gaze and eyelid
positions) that CSS switches between, so it looks around and blinks
without any script. Run from anywhere: python3 scripts/header.py
"""

import math
import random

from svgkit import (
    BG, BG_DARK, BLUE, BORDER, CHAR_W, COMMENT, CYAN, DEEP, FG, FG_DIM,
    FONT_STACK, GREEN, MUTED, PURPLE, ROOT, fit, runs, trim,
)

W, H = 1200, 380

# Eye grid
COLS, ROWS = 64, 21
FS = 13.0
CW = FS * CHAR_W
LH = 14.0
EYE_X, EYE_Y = 44.0, (H - ROWS * LH) / 2
HALF_W = COLS * CW / 2
HALF_H = ROWS * LH / 2

# Eye shape, in pixels from the grid centre
LID_A = 236.0  # half width of the almond
TOP_OPEN = -118.0
BOTTOM_OPEN = 92.0
CLOSED = 30.0
IRIS_R = 96.0
PUPIL_R = 35.0

FRAMES = {  # name: (gaze x, gaze y, openness)
    "c": (0.0, 0.0, 1.0),
    "r1": (0.38, 0.03, 1.0),
    "r2": (0.72, 0.08, 1.0),
    "l1": (-0.36, -0.16, 1.0),
    "l2": (-0.70, -0.34, 1.0),
    "d1": (0.18, 0.30, 1.0),
    "h": (0.0, 0.0, 0.42),
    "x": (0.0, 0.0, 0.0),
}
TIMELINE = [  # (frame, milliseconds)
    ("c", 2300), ("r1", 70), ("r2", 1500), ("r1", 70), ("c", 900),
    ("h", 60), ("x", 90), ("h", 60), ("c", 1700),
    ("l1", 70), ("l2", 1500), ("l1", 70), ("c", 1100),
    ("d1", 900), ("c", 700),
    ("h", 50), ("x", 70), ("h", 50), ("c", 160), ("h", 50), ("x", 70), ("h", 50),
    ("c", 1500),
]

SCLERA_RAMP = " .,:;-=+"
IRIS_RAMP = ".:-=+*#%@"

NAME = [
    "███████╗██╗  ██╗ █████╗ ████████╗██╗███╗   ███╗██╗",
    "██╔════╝██║  ██║██╔══██╗╚══██╔══╝██║████╗ ████║██║",
    "███████╗███████║███████║   ██║   ██║██╔████╔██║██║",
    "╚════██║██╔══██║██╔══██║   ██║   ██║██║╚██╔╝██║██║",
    "███████║██║  ██║██║  ██║   ██║   ██║██║ ╚═╝ ██║██║",
    "╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═╝╚═╝     ╚═╝╚═╝",
]
# Name cell grid (drawn as vector shapes, so it needs no font)
NAME_CW, NAME_CH = 9.2, 20.0
TAGLINE = "build fast, secure backends"
TYPE_DELAY, TYPE_MS = 700, 70


def lids(x, openness):
    f = max(0.0, 1.0 - (x / LID_A) ** 2)
    closed = CLOSED * f
    top = closed + (TOP_OPEN * f ** 0.85 - closed) * openness
    bottom = closed + (BOTTOM_OPEN * f ** 1.05 - closed) * openness ** 0.6
    return top, bottom


def cell_centre(col, row):
    return (col + 0.5) * CW - HALF_W, (row + 0.5) * LH - HALF_H


def row_of(y):
    pos = (y + HALF_H) / LH
    row = math.floor(pos)
    return row, pos - row


def line_char(slope, frac, steep_left, steep_right):
    if abs(slope) >= 0.55:
        return steep_left if slope < 0 else steep_right
    if frac < 0.34:
        return "¯"
    if frac < 0.67:
        return "-"
    return "_"


def render_frame(gx, gy, openness):
    grid = [[(" ", None) for _ in range(COLS)] for _ in range(ROWS)]
    ix, iy = gx * 92.0, gy * 40.0 + 4.0
    hx, hy = ix - 0.38 * IRIS_R, iy - 0.42 * IRIS_R
    sx, sy = ix + 0.30 * IRIS_R, iy + 0.34 * IRIS_R

    for row in range(ROWS):
        for col in range(COLS):
            x, y = cell_centre(col, row)
            top, bottom = lids(x, openness)
            if not (top < y < bottom):
                continue
            span = (bottom - top) / 2
            depth = min(y - top, bottom - y) / span if span > 0 else 0
            dx, dy = x - ix, y - iy
            d = math.hypot(dx, dy)

            if math.hypot(x - hx, y - hy) < 15:
                grid[row][col] = ("@", "hl")
            elif math.hypot(x - sx, y - sy) < 7:
                grid[row][col] = ("o", "hl2")
            elif d < PUPIL_R:
                grid[row][col] = (" ", None)
            elif d < IRIS_R:
                t = (d - PUPIL_R) / (IRIS_R - PUPIL_R)
                ang = math.atan2(dy, dx)
                fib = 0.5 + 0.5 * math.sin(ang * 19 + 2.2 * math.sin(ang * 5 + t * 6))
                b = 0.42 + 0.42 * fib + 0.16 * (1 - t) - 0.3 * t ** 3
                if y - top < 20:
                    b *= 0.6
                b = min(max(b, 0.0), 0.999)
                ch = IRIS_RAMP[int(b * len(IRIS_RAMP))]
                if t < 0.12:
                    ch, cls = "@", "i4"
                elif t < 0.34:
                    cls = "i1"
                elif t < 0.64:
                    cls = "i2"
                elif t < 0.87:
                    cls = "i3"
                else:
                    ch, cls = "#" if fib > 0.5 else "%", "i4"
                grid[row][col] = (ch, cls)
            else:
                corner = 1 - 0.65 * (abs(x) / LID_A) ** 4
                b = (0.22 + 0.62 * depth ** 0.7) * corner
                ch = SCLERA_RAMP[min(int(b * len(SCLERA_RAMP)), len(SCLERA_RAMP) - 1)]
                cls = "s1" if b < 0.3 else "s2" if b < 0.5 else "s3"
                grid[row][col] = (ch, cls)

    closed = openness < 0.05
    for col in range(COLS):
        x, _ = cell_centre(col, 0)
        if abs(x) > LID_A + CW:
            continue
        top, bottom = lids(x, openness)
        t2, b2 = lids(x + 0.5, openness)
        slope_top, slope_bottom = (t2 - top) / 0.5, (b2 - bottom) / 0.5

        r, frac = row_of(top)
        if 0 <= r < ROWS:
            grid[r][col] = (line_char(slope_top, frac, "/", "\\"), "lid")
        if not closed:
            r2, frac2 = row_of(bottom)
            if 0 <= r2 < ROWS and grid[r2][col][1] != "lid":
                grid[r2][col] = (line_char(slope_bottom, frac2, "/", "\\"), "lidl")

        # eyelashes: above the lid when open, hanging below it when shut
        if col % 3 == 0 and abs(x) < 0.82 * LID_A and (openness > 0.3 or closed):
            side = x / LID_A
            if closed:
                lr = r + 1
                ch = "/" if side < -0.25 else "\\" if side > 0.25 else "|"
            else:
                lr = r - 1
                ch = "\\" if side < -0.25 else "/" if side > 0.25 else "|"
            if 0 <= lr < ROWS and grid[lr][col][0] == " ":
                grid[lr][col] = (ch, "lash")
    return grid


def stars():
    """Sparse static dust around the eye, never inside its widest outline."""
    rng = random.Random(7)
    cells = []
    for row in range(ROWS):
        for col in range(COLS):
            x, y = cell_centre(col, row)
            top, bottom = lids(x, 1.0)
            if top - 2 * LH < y < bottom + 2 * LH and abs(x) < LID_A + 2 * CW:
                continue
            if rng.random() < 0.035:
                cells.append((col, row, rng.choice(".·.'")))
    return cells


def keyframes(name, windows, total):
    """Discrete opacity keyframes: visible only inside the given windows."""
    points = {0.0: 0}
    for start, end in windows:
        points[start / total * 100] = 1
        points.setdefault(end / total * 100, 0)
    body = "".join(f"{p:.3f}%{{opacity:{v}}}" for p, v in sorted(points.items()))
    return f"@keyframes k{name}{{{body}100%{{opacity:0}}}}"


def frame_windows():
    windows = {name: [] for name in FRAMES}
    t = 0
    for name, ms in TIMELINE:
        ws = windows[name]
        if ws and ws[-1][1] == t:
            ws[-1] = (ws[-1][0], t + ms)
        else:
            ws.append((t, t + ms))
        t += ms
    return windows, t


def eye_svg():
    windows, total = frame_windows()
    css = [keyframes(n, windows[n], total) for n in FRAMES]
    css.append(
        ".f{opacity:0;animation-duration:%dms;animation-iteration-count:infinite;"
        "animation-timing-function:steps(1,end)}" % total
    )
    css += [f".f-{n}{{animation-name:k{n}}}" for n in FRAMES]

    groups = []
    for name, (gx, gy, op) in FRAMES.items():
        lines = []
        for row, cells in enumerate(render_frame(gx, gy, op)):
            cells = trim(cells)
            if cells:
                y = EYE_Y + row * LH + FS * 0.78
                lines.append(f'<text x="{EYE_X:.1f}" y="{y:.1f}"{fit(len(cells), FS)}>{runs(cells)}</text>')
        groups.append(f'<g class="f f-{name}">{"".join(lines)}</g>')

    dust = [
        f'<text x="{EYE_X + col * CW:.1f}" y="{EYE_Y + row * LH + FS * 0.78:.1f}">{ch}</text>'
        for col, row, ch in stars()
    ]
    return "".join(css), f'<g class="dust">{"".join(dust)}</g>' + "".join(groups)


def box_path(ch, x0, y0, w, h):
    """Double-line box-drawing glyphs as path segments."""
    mx, my, g = x0 + w / 2, y0 + h / 2, w * 0.17
    r, b = x0 + w, y0 + h
    shapes = {
        "═": [f"M{x0:.2f} {my - g:.2f}H{r:.2f}", f"M{x0:.2f} {my + g:.2f}H{r:.2f}"],
        "║": [f"M{mx - g:.2f} {y0:.2f}V{b:.2f}", f"M{mx + g:.2f} {y0:.2f}V{b:.2f}"],
        "╗": [f"M{x0:.2f} {my - g:.2f}H{mx + g:.2f}V{b:.2f}", f"M{x0:.2f} {my + g:.2f}H{mx - g:.2f}V{b:.2f}"],
        "╔": [f"M{r:.2f} {my - g:.2f}H{mx - g:.2f}V{b:.2f}", f"M{r:.2f} {my + g:.2f}H{mx + g:.2f}V{b:.2f}"],
        "╚": [f"M{mx - g:.2f} {y0:.2f}V{my + g:.2f}H{r:.2f}", f"M{mx + g:.2f} {y0:.2f}V{my - g:.2f}H{r:.2f}"],
        "╝": [f"M{mx + g:.2f} {y0:.2f}V{my + g:.2f}H{x0:.2f}", f"M{mx - g:.2f} {y0:.2f}V{my - g:.2f}H{x0:.2f}"],
    }
    return "".join(shapes.get(ch, []))


def name_svg(x0, top):
    """The name in 'ANSI Shadow' block letters, drawn as rectangles and lines."""
    blocks, shadow = [], []
    for row, line in enumerate(NAME):
        y = top + row * NAME_CH
        col = 0
        while col < len(line):
            if line[col] == "█":
                start = col
                while col < len(line) and line[col] == "█":
                    col += 1
                x = x0 + start * NAME_CW
                blocks.append(
                    f"M{x:.2f} {y:.2f}h{(col - start) * NAME_CW + 0.4:.2f}v{NAME_CH + 0.4:.2f}"
                    f"h-{(col - start) * NAME_CW + 0.4:.2f}z"
                )
                continue
            shadow.append(box_path(line[col], x0 + col * NAME_CW, y, NAME_CW, NAME_CH))
            col += 1
    width = len(NAME[0]) * NAME_CW
    svg = (
        f'<path d="{"".join(shadow)}" fill="none" stroke="{DEEP}" stroke-width="1.6" stroke-linecap="square"/>'
        f'<path d="{"".join(blocks)}" fill="url(#gname)"/>'
    )
    return svg, width, top + len(NAME) * NAME_CH


def build():
    eye_css, eye = eye_svg()
    right = 612
    name, name_w, name_bottom = name_svg(right, 92)
    type_fs = 17
    tcw = type_fs * CHAR_W
    n = len(TAGLINE)
    type_w = n * tcw
    type_x = right + 2 * tcw
    type_y = 334
    typed = "".join(
        f'<text x="{type_x + i * tcw:.1f}" y="{type_y}" class="typed tc" '
        f'style="animation-delay:{TYPE_DELAY + (i + 1) * TYPE_MS}ms">{ch}</text>'
        for i, ch in enumerate(TAGLINE) if ch != " "
    )
    sub = "APIs · databases · distributed systems · bots"
    sub_markup = sub.replace("·", '<tspan class="dot">·</tspan>')

    css = f"""
svg{{font-family:{FONT_STACK}}}
text{{white-space:pre;font-size:{FS}px}}
.s1{{fill:{MUTED}}}.s2{{fill:#4a5176}}.s3{{fill:#6b739c}}
.i1{{fill:{CYAN}}}.i2{{fill:{BLUE}}}.i3{{fill:{PURPLE}}}.i4{{fill:{DEEP}}}
.hl{{fill:#ffffff}}.hl2{{fill:{FG}}}
.lid{{fill:{FG};font-weight:700}}.lidl{{fill:{COMMENT}}}.lash{{fill:{COMMENT}}}
.dust text{{fill:#2c3250}}
.hi{{font-size:16px;fill:{COMMENT}}}
.role{{font-size:25px;font-weight:700;fill:{FG}}}
.sub{{font-size:15px;fill:{FG_DIM}}}
.dot{{fill:{COMMENT}}}
.prompt{{font-size:{type_fs}px;fill:{GREEN};font-weight:700}}
.typed{{font-size:{type_fs}px;fill:{FG}}}
.tc{{opacity:0;animation:show 10ms linear forwards}}
#cursor{{animation:caret {n * TYPE_MS}ms steps({n},end) {TYPE_DELAY}ms forwards,blink 1.1s steps(1,end) infinite}}
@keyframes show{{to{{opacity:1}}}}
@keyframes caret{{to{{transform:translateX({type_w:.1f}px)}}}}
@keyframes blink{{50%{{opacity:0}}}}
{eye_css}
@media (prefers-reduced-motion:reduce){{
  .f,.tc,#cursor{{animation:none}}.f-c,.tc{{opacity:1}}
  #cursor{{transform:translateX({type_w:.1f}px)}}
}}
"""
    eye_cx = EYE_X + HALF_W
    eye_cy = EYE_Y + HALF_H
    hi = "// hi there, i'm"
    role_len = len("Backend developer · Armenia")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="SHATIMI: backend developer from Armenia. An ASCII eye looks around and blinks.">
<title>SHATIMI · backend developer · Armenia</title>
<style>{css}</style>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{BG_DARK}"/><stop offset="1" stop-color="{BG}"/>
  </linearGradient>
  <radialGradient id="glow" cx="{eye_cx}" cy="{eye_cy}" r="300" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{BLUE}" stop-opacity=".13"/>
    <stop offset=".55" stop-color="{PURPLE}" stop-opacity=".05"/>
    <stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="gname" x1="{right}" y1="0" x2="{right + name_w:.0f}" y2="0" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="{BLUE}"/><stop offset="1" stop-color="{PURPLE}"/>
  </linearGradient>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="url(#bg)" stroke="{BORDER}" stroke-width="2"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="url(#glow)"/>
{eye}
<text x="{right}" y="76" class="hi"{fit(len(hi), 16)}>{hi}</text>
{name}
<text x="{right}" y="{name_bottom + 46:.0f}" class="role"{fit(role_len, 25)}>Backend developer <tspan class="dot">·</tspan> Armenia</text>
<text x="{right}" y="{name_bottom + 76:.0f}" class="sub"{fit(len(sub), 15)}>{sub_markup}</text>
<text x="{right}" y="{type_y}" class="prompt">❯</text>
{typed}
<rect id="cursor" x="{type_x:.1f}" y="{type_y - 15}" width="{tcw:.1f}" height="20" rx="1.5" fill="{BLUE}"/>
</svg>
"""
    out = ROOT / "assets" / "header.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} ({len(svg.encode()) // 1024} KiB, {total_ms()} ms loop)")


def total_ms():
    return sum(ms for _, ms in TIMELINE)


def build_footer():
    fw, fh = 1200, 96
    fs = 21
    cw = fs * CHAR_W
    cmd, comment = "exit", "# thanks for stopping by, the eye keeps watching"
    line = f"❯ {cmd}  {comment}"
    total_w = len(line) * cw
    x0 = (fw - total_w - 1.5 * cw) / 2
    css = f"""
svg{{font-family:{FONT_STACK}}}
text{{white-space:pre;font-size:{fs}px}}
.arrow{{fill:{GREEN};font-weight:700}}.cmd{{fill:{FG}}}.cm{{fill:{COMMENT}}}
.caret{{animation:blink 1.1s steps(1,end) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.caret{{animation:none}}}}
"""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {fw} {fh}" width="{fw}" height="{fh}" role="img" aria-label="Thanks for stopping by">
<title>Thanks for stopping by</title>
<style>{css}</style>
<rect x="1" y="1" width="{fw - 2}" height="{fh - 2}" rx="18" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>
<text x="{x0:.1f}" y="{fh / 2 + fs * 0.35:.1f}"{fit(len(line), fs)}><tspan class="arrow">❯</tspan> <tspan class="cmd">{cmd}</tspan>  <tspan class="cm">{comment}</tspan></text>
<rect class="caret" x="{x0 + total_w + cw * 0.5:.1f}" y="{fh / 2 - fs * 0.75:.1f}" width="{cw:.1f}" height="{fs * 1.2:.0f}" rx="2" fill="{BLUE}"/>
</svg>
"""
    out = ROOT / "assets" / "footer.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} ({len(svg.encode()) // 1024} KiB)")


if __name__ == "__main__":
    build()
    build_footer()
