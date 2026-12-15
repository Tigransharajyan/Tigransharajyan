#!/usr/bin/env python3
"""Draw a neofetch-style terminal card with live GitHub numbers.

Usage: GITHUB_TOKEN=... python3 scripts/neofetch.py OUT.svg [LOGIN]

Only public data is read: owned, non-fork public repositories, their stars
and languages, followers and the public contribution calendar.
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from svgkit import (
    BG, BG_DARK, BLUE, BORDER, CHAR_W, COMMENT, CYAN, DEEP, FG, FG_DIM,
    FONT_STACK, GREEN, MUTED, ORANGE, PURPLE, RED, YELLOW, fit,
)

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    createdAt
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 12, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      contributionCalendar { totalContributions }
    }
  }
}
"""

ARCH = [
    "                   -`",
    "                  .o+`",
    "                 `ooo/",
    "                `+oooo:",
    "               `+oooooo:",
    "               -+oooooo+:",
    "             `/:-:++oooo+:",
    "            `/++++/+++++++:",
    "           `/++++++++++++++:",
    "          `/+++ooooooooooooo/`",
    "         ./ooosssso++osssssso+`",
    "        .oossssso-````/ossssss+`",
    "       -osssssso.      :ssssssso.",
    "      :osssssss/        osssso+++.",
    "     /ossssssss/        +ssssooo/-",
    "   `/ossssso+/:-        -:/+osssso+-",
    "  `+sso+:-`                 `.-/+oso:",
    " `++:.                           `-/+/",
    " .`                                 `/",
]

STATIC = [
    ("OS", "Arch Linux x86_64"),
    ("WM", "Hyprland"),
    ("Shell", "zsh"),
    ("Wallpaper", "ascii-eye (live)"),
    ("Role", "Backend developer"),
    ("Location", "Armenia"),
    ("Focus", "APIs · databases · distributed systems"),
    ("Stack", "Python · Java · C · C# · Rust · Dart"),
]

W = 1000
PAD = 28
TITLE_H = 36
LOGO_FS, LOGO_LH = 12.5, 15.2
INFO_FS, INFO_LH = 14.5, 20.5
LEGEND_FS = 11.5
KEY_W = 11  # key column, in characters
CMD = "fastfetch"
PROMPT_TEXT = "shatimi@arch ~ ❯ "
TYPE_MS, TYPE_DELAY = 75, 450
OUTPUT_AT = TYPE_DELAY + (len(CMD) + 2) * TYPE_MS
LINE_MS = 28
TOP_LANGS = 5
BAR_CHARS = 34
LEGEND_ROOM = W - PAD - (PAD + 40 * LOGO_FS * CHAR_W)  # from the info column to the edge
PALETTE = (MUTED, RED, GREEN, YELLOW, BLUE, PURPLE, CYAN, FG, ORANGE, DEEP)


def fetch(login: str, token: str) -> dict:
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-neofetch-card",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    user = (payload.get("data") or {}).get("user")
    if not user:
        raise SystemExit(f"GitHub returned no user for {login!r}")
    return user


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def account_age(created: datetime, now: datetime) -> str:
    months = (now.year - created.year) * 12 + now.month - created.month
    if now.day < created.day:
        months -= 1
    years, months = divmod(max(months, 0), 12)
    parts = [plural(years, "year")] if years else []
    if months or not years:
        parts.append(plural(months, "month"))
    return ", ".join(parts)


def summarize(user: dict, now: datetime) -> dict:
    repos = user["repositories"]
    sizes, colors = {}, {}
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or COMMENT
    total = sum(sizes.values())
    ranked = sorted(sizes.items(), key=lambda kv: kv[1], reverse=True)
    top = [(name, size / total, colors[name]) for name, size in ranked[:TOP_LANGS]] if total else []

    created = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    return {
        "repos": repos["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos["nodes"]),
        "followers": user["followers"]["totalCount"],
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "uptime": account_age(created, now),
        "languages": fit_legend(top),
        "updated": now.strftime("%Y-%m-%d"),
    }


def legend_label(name: str, share: float) -> str:
    return f"{name} {share * 100:.1f}%"


def legend_width(langs) -> float:
    step = LEGEND_FS * CHAR_W
    return sum(12 + (len(legend_label(n, sh)) + 2) * step for n, sh, _ in langs)


def fit_legend(langs: list) -> list:
    """Fold the smallest languages into Other until the legend fits one line."""
    langs = list(langs)
    rest = 1 - sum(share for _, share, _ in langs) if langs else 0
    while langs:
        shown = langs + ([("Other", rest, COMMENT)] if rest > 0.005 else [])
        if legend_width(shown) <= LEGEND_ROOM or len(langs) == 1:
            return shown
        rest += langs.pop()[1]
    return []


def appear(i: int) -> str:
    return f'style="animation-delay:{OUTPUT_AT + i * LINE_MS}ms"'


def info_rows(s: dict) -> list:
    github = f"{plural(s['repos'], 'repo')} · {plural(s['stars'], 'star')} · {plural(s['followers'], 'follower')}"
    return (
        [("title", None), ("rule", None)]
        + [("kv", kv) for kv in STATIC]
        + [
            ("gap", None),
            ("kv", ("GitHub", github)),
            ("kv", ("Activity", f"{s['contributions']} contributions in the last year")),
            ("kv", ("Uptime", f"{s['uptime']} on GitHub")),
            ("bar", "Languages"),
            ("legend", None),
            ("gap", None),
            ("palette", None),
        ]
    )


def draw_row(kind, payload, x0, y, a, langs) -> str:
    cw = INFO_FS * CHAR_W
    if kind == "title":
        return (
            f'<text x="{x0}" y="{y:.1f}" class="ln" {a}{fit(len("shatimi@github"), INFO_FS)}><tspan class="user">shatimi</tspan>'
            f'<tspan class="at">@</tspan><tspan class="host">github</tspan></text>'
        )
    if kind == "rule":
        return f'<text x="{x0}" y="{y:.1f}" class="rule ln" {a}{fit(14, INFO_FS)}>{"-" * 14}</text>'
    if kind == "kv":
        key, value = payload
        return (
            f'<text x="{x0}" y="{y:.1f}" class="ln" {a}{fit(KEY_W + len(value), INFO_FS)}><tspan class="key">{escape(key.ljust(KEY_W))}</tspan>'
            f'<tspan class="val">{escape(value)}</tspan></text>'
        )
    if kind == "bar":
        bar_x, bar_w = x0 + KEY_W * cw, BAR_CHARS * cw
        x, segs = bar_x, [f'<rect x="{bar_x:.1f}" y="{y - 10:.1f}" width="{bar_w:.1f}" height="9" fill="{MUTED}"/>']
        for _, share, color in langs:
            w = bar_w * share
            segs.append(f'<rect x="{x:.1f}" y="{y - 10:.1f}" width="{w:.1f}" height="9" fill="{color}"/>')
            x += w
        return (
            f'<g class="ln" {a}><text x="{x0}" y="{y:.1f}" class="key"{fit(len(payload), INFO_FS)}>{escape(payload)}</text>'
            f'<clipPath id="barclip"><rect x="{bar_x:.1f}" y="{y - 10:.1f}" '
            f'width="{bar_w:.1f}" height="9" rx="4.5"/></clipPath>'
            f'<g clip-path="url(#barclip)">{"".join(segs)}</g></g>'
        )
    if kind == "legend":
        if not langs:
            return f'<text x="{x0}" y="{y:.1f}" class="legend ln" {a}>no public code yet</text>'
        x, items = x0, []
        for name, share, color in langs:
            label = legend_label(name, share)
            items.append(
                f'<circle cx="{x + 4:.1f}" cy="{y - 4.5:.1f}" r="4" fill="{color}"/>'
                f'<text x="{x + 12:.1f}" y="{y:.1f}" class="legend"{fit(len(label), LEGEND_FS)}>{escape(label)}</text>'
            )
            x += 12 + (len(label) + 2) * LEGEND_FS * CHAR_W
        return f'<g class="ln" {a}>{"".join(items)}</g>'
    if kind == "palette":
        blocks = "".join(
            f'<rect x="{x0 + j * 30:.1f}" y="{y - 14:.1f}" width="30" height="18" fill="{c}"/>'
            for j, c in enumerate(PALETTE)
        )
        return f'<g class="ln" {a}>{blocks}</g>'
    return ""


def build(s: dict) -> str:
    cw = INFO_FS * CHAR_W
    info_x = PAD + 40 * LOGO_FS * CHAR_W
    prompt_y = TITLE_H + 34
    top = prompt_y + 24
    rows = info_rows(s)

    logo_h = len(ARCH) * LOGO_LH
    body_h = max(len(rows) * INFO_LH, logo_h)
    end_prompt_y = top + body_h + 30
    height = int(end_prompt_y + 30)
    done_at = OUTPUT_AT + len(rows) * LINE_MS + 120

    out = [
        f'<text x="{PAD}" y="{top + i * LOGO_LH + LOGO_FS:.1f}" class="logo ln" {appear(i)}{fit(len(line), LOGO_FS)}>{escape(line)}</text>'
        for i, line in enumerate(ARCH)
    ]
    out += [
        draw_row(kind, payload, info_x, top + i * INFO_LH + INFO_FS, appear(i), s["languages"])
        for i, (kind, payload) in enumerate(rows)
    ]

    cursor_x = PAD + len(PROMPT_TEXT) * cw
    typed = "".join(
        f'<text x="{cursor_x + k * cw:.1f}" y="{prompt_y}" class="cmd tc" '
        f'style="animation-delay:{TYPE_DELAY + (k + 1) * TYPE_MS}ms">{ch}</text>'
        for k, ch in enumerate(CMD)
    )
    prompt = (
        '<tspan class="user">shatimi</tspan><tspan class="at">@</tspan><tspan class="host">arch</tspan>'
        ' <tspan class="dir">~</tspan> <tspan class="arrow">❯</tspan>'
    )
    n = len(CMD)

    css = f"""
svg{{font-family:{FONT_STACK}}}
text{{white-space:pre;font-size:{INFO_FS}px;fill:{FG}}}
.logo{{font-size:{LOGO_FS}px;font-weight:700;fill:url(#garch)}}
.user{{fill:{BLUE};font-weight:700}}.at{{fill:{FG_DIM}}}.host{{fill:{PURPLE};font-weight:700}}
.dir{{fill:{CYAN}}}.arrow{{fill:{GREEN};font-weight:700}}
.rule{{fill:{COMMENT}}}.key{{fill:{BLUE};font-weight:700}}.val{{fill:{FG}}}
.legend{{font-size:{LEGEND_FS}px;fill:{FG_DIM}}}
.title{{font-size:13px;fill:{COMMENT}}}.stamp{{font-size:11.5px;fill:{COMMENT}}}
.tc,.ln,.late{{opacity:0;animation:show 10ms linear forwards}}
.late{{animation-delay:{done_at}ms}}
.caret{{animation:blink 1.1s steps(1,end) infinite}}
#typing{{animation:blink 1.1s steps(1,end) infinite,
  move {n * TYPE_MS}ms steps({n},end) {TYPE_DELAY}ms forwards,
  hide 10ms linear {OUTPUT_AT - 60}ms forwards}}
@keyframes show{{to{{opacity:1}}}}
@keyframes hide{{to{{opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
@keyframes move{{to{{transform:translateX({n * cw:.1f}px)}}}}
@media (prefers-reduced-motion:reduce){{.tc,.ln,.late,.caret{{animation:none;opacity:1}}#typing{{display:none}}}}
"""
    dots = "".join(
        f'<circle cx="{PAD + 2 + k * 22}" cy="{TITLE_H / 2 + 1}" r="6.5" fill="{c}"/>'
        for k, c in enumerate((RED, YELLOW, GREEN))
    )
    label = (
        f"Terminal card: Arch Linux, Hyprland, backend developer from Armenia; "
        f"{plural(s['repos'], 'public repository')}, {s['contributions']} contributions in the last year."
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-label="{escape(label)}">
<title>shatimi@arch: fastfetch</title>
<style>{css}</style>
<defs>
  <linearGradient id="garch" x1="0" y1="{top}" x2="0" y2="{top + logo_h:.0f}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{CYAN}"/><stop offset="1" stop-color="{BLUE}"/>
  </linearGradient>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{height - 2}" rx="14" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>
<path d="M2 15a13 13 0 0 1 13-13h{W - 30}a13 13 0 0 1 13 13v{TITLE_H - 14}h-{W - 4}z" fill="{BG_DARK}"/>
<line x1="2" y1="{TITLE_H + 1}" x2="{W - 2}" y2="{TITLE_H + 1}" stroke="{BORDER}" stroke-width="1.5"/>
{dots}
<text x="{W / 2}" y="{TITLE_H / 2 + 5.5}" text-anchor="middle" class="title">shatimi@arch: ~</text>
<text x="{PAD}" y="{prompt_y}"{fit(len(PROMPT_TEXT) - 1, INFO_FS)}>{prompt}</text>
{typed}
<rect id="typing" x="{cursor_x:.1f}" y="{prompt_y - 13}" width="{cw:.1f}" height="17" rx="1.5" fill="{BLUE}"/>
{"".join(out)}
<g class="late">
  <text x="{PAD}" y="{end_prompt_y:.0f}"{fit(len(PROMPT_TEXT) - 1, INFO_FS)}>{prompt}</text>
  <rect class="caret" x="{cursor_x:.1f}" y="{end_prompt_y - 13:.0f}" width="{cw:.1f}" height="17" rx="1.5" fill="{BLUE}"/>
  <text x="{W - PAD}" y="{end_prompt_y:.0f}" text-anchor="end" class="stamp">updated {s['updated']}</text>
</g>
</svg>
"""


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    out = sys.argv[1]
    login = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("GITHUB_REPOSITORY_OWNER", "Tigransharajyan")
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("set GITHUB_TOKEN (or GH_TOKEN)")
    stats = summarize(fetch(login, token), datetime.now(timezone.utc))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(build(stats))
    print(
        f"wrote {out}: {stats['repos']} repos, {stats['stars']} stars, "
        f"{stats['contributions']} contributions, {len(stats['languages'])} languages"
    )


if __name__ == "__main__":
    main()
