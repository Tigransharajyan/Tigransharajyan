"""Shared helpers for the profile SVGs: embedded font, palette, text runs."""

import base64
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"

# Tokyo Night
BG = "#1a1b26"
BG_DARK = "#16161e"
BG_HL = "#24283b"
BORDER = "#292e42"
FG = "#c0caf5"
FG_DIM = "#a9b1d6"
COMMENT = "#565f89"
MUTED = "#3b4261"
BLUE = "#7aa2f7"
CYAN = "#7dcfff"
PURPLE = "#bb9af7"
GREEN = "#9ece6a"
YELLOW = "#e0af68"
RED = "#f7768e"
ORANGE = "#ff9e64"
DEEP = "#3d59a1"

FONT_STACK = "'JBM', 'JetBrains Mono', 'Fira Code', Consolas, monospace"
CHAR_W = 0.6  # JetBrains Mono advance, in em
BLOCK_H = 1.32  # full block glyph height (ascent + descent), in em


def font_face() -> str:
    """@font-face rules with the subset JetBrains Mono embedded as data URIs."""
    rules = []
    for weight, name in ((400, "Regular"), (700, "Bold")):
        data = base64.b64encode((FONTS / f"jbmono-{name}.woff2").read_bytes()).decode()
        rules.append(
            "@font-face{font-family:'JBM';font-weight:%d;"
            "src:url(data:font/woff2;base64,%s) format('woff2')}" % (weight, data)
        )
    return "".join(rules)


def runs(cells) -> str:
    """Turn [(char, css_class or None), ...] into compact <tspan> runs.

    Spaces join whatever run is open, so they never split a colour run.
    """
    out = []
    cur_cls, buf = None, []

    def flush():
        if buf:
            body = escape("".join(buf))
            out.append(f'<tspan class="{cur_cls}">{body}</tspan>' if cur_cls else body)

    for ch, cls in cells:
        if ch == " ":
            cls = cur_cls if buf else None
        if cls != cur_cls:
            flush()
            cur_cls, buf = cls, []
        buf.append(ch)
    flush()
    return "".join(out)
