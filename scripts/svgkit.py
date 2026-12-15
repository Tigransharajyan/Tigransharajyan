"""Shared helpers for the profile SVGs: palette, fonts, text runs.

GitHub serves README images with a CSP that blocks every font load, embedded
ones included, so the SVGs use whatever monospace font the viewer has.
Every line of text gets an explicit textLength on a 0.6em grid, which keeps
ASCII art and columns aligned whichever font that turns out to be.
"""

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent

# Tokyo Night
BG = "#1a1b26"
BG_DARK = "#16161e"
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

FONT_STACK = (
    "'JetBrains Mono', 'Cascadia Mono', 'SF Mono', Menlo, Consolas, "
    "'DejaVu Sans Mono', 'Liberation Mono', monospace"
)
CHAR_W = 0.6  # grid cell width, in em


def fit(chars: int, font_size: float) -> str:
    """Attributes that stretch or squeeze a line onto the 0.6em grid."""
    return f' textLength="{chars * font_size * CHAR_W:.1f}" lengthAdjust="spacing"'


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


def trim(cells):
    """Drop trailing blank cells so textLength matches what is drawn."""
    end = len(cells)
    while end and cells[end - 1][0] == " ":
        end -= 1
    return cells[:end]
