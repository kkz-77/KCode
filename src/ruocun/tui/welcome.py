"""根据终端可用行列计算交互欢迎卡和吉祥物占位。只生成布局与文本，实际终端读写由输入代理持有。"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import TypedDict

from prompt_toolkit.utils import get_cwidth

from ..i18n.i18n import getLang
from .brand import DISPLAY_NAME
from .capabilities import Capabilities
from .notifier import cleanNotificationText
from .theme import paint


class WelcomeMascotLayout(TypedDict):
    columns: float
    rows: float


class WelcomeLayout(TypedDict):
    cardWidth: int
    cardLeft: int
    imageColumns: int
    imageLeft: int
    imageTop: int
    cardHeight: int
    imageRows: int
    sideBySide: bool


def getWelcomeLayout(columns: float, mascot: WelcomeMascotLayout | None = None, *,
                     terminalRows: int | None = None) -> WelcomeLayout:
    width = max(1, math.floor(columns))
    card = min(width, 146)
    left = (width - card) // 2
    valid = mascot is not None and all(math.isfinite(mascot[k]) and mascot[k] > 0 for k in ("columns", "rows"))
    image_columns = math.ceil(mascot["columns"]) if valid and mascot else 0
    image_rows = max(13, math.ceil(mascot["rows"])) if valid and mascot else 0
    # 实时欢迎卡可以使用较窄的文字栏，为输入区和状态栏预留五行。
    beside = (valid and card >= image_columns + (79 if terminalRows is None else 46)
              and (terminalRows is None or terminalRows >= image_rows + 9))
    rows = image_rows if beside else 0
    return {"cardWidth": card, "cardLeft": left, "imageColumns": image_columns if beside else 0,
            "imageLeft": left + 3, "imageTop": 2, "cardHeight": rows + 4 if beside else 0,
            "imageRows": rows, "sideBySide": beside}


# Two pixels per terminal cell. Dots leave the user's terminal background intact.
_KOALA = (
    "............mm..........",
    ".........gg.mm..........",
    "....aaa...ggm....aaa....",
    "..aaaaaassssssssaaaaaa..",
    ".aapppassssssssssapppaa.",
    ".apppassssssssssssapppa.",
    ".apppassesseessessapppa.",
    ".aappassesaeeesessappaa.",
    "..aaasppsseeeessppsaaa..",
    ".....assccceecccssa.....",
    "......acccccccccca......",
    "....dddcccddddcccddd....",
    "....dttttmtttttttttd....",
    "....dtttttmttttttttd....",
    "....dttttmttmmmmtttd....",
    "...dddddddddddddddddd...",
)
_PIXELS = dict(a="8293ab", s="afc0d4", c="f7e9d8", p="efa798", e="293045",
               d="71839b", t="263445", m="a2e5c0", g="65af8b")
_ANSI16 = dict(a=90, s=37, c=97, p=91, e=30, d=90, t=30, m=92, g=32)


def _pixel_style(key: str, tier: str, *, background: bool = False) -> str:
    if tier == "ansi16":
        return str(_ANSI16[key] + (10 if background else 0))
    r, g, b = bytes.fromhex(_PIXELS[key])
    return f"{48 if background else 38};2;{r};{g};{b}"


def _koala_row(top: str, bottom: str, tier: str) -> str:
    if tier == "none":
        return "".join(" ▄▀█"[2 * (a not in ".et") + (b not in ".et")] for a, b in zip(top, bottom, strict=True))
    row = []
    for a, b in zip(top, bottom, strict=True):
        if a == b == ".":
            row.append(" ")
            continue
        style = _pixel_style(b if a == "." else a, tier)
        if a != "." and b != "." and a != b:
            style += ";" + _pixel_style(b, tier, background=True)
        glyph = "█" if a == b else "▄" if a == "." else "▀"
        row.append(f"\x1b[{style}m{glyph}\x1b[0m")
    return "".join(row)


def _fit(text: str, width: int, *, tail: bool = False) -> str:
    if get_cwidth(text) <= width:
        return text
    part = ""
    remaining = width - 1
    for char in reversed(text) if tail else text:
        remaining -= get_cwidth(char)
        if remaining < 0:
            break
        part += char
    return "…" + part[::-1] if tail else part + "…"


def Welcome(info: Mapping[str, str], caps: Capabilities, bg: str = "dark", *,
            terminalRows: int | None = None) -> str:
    width = max(1, caps.columns - 1)
    model, cwd = (" ".join(cleanNotificationText(info[key]).split()) for key in ("model", "cwd"))

    def color(text: str, role: str) -> str:
        return paint(text, role, caps, bg)

    if width < 62 or (terminalRows is not None and terminalRows < 17):
        title = color(_fit(f"{DISPLAY_NAME}  ·  {model}", width), "ink")
        if terminalRows is not None and terminalRows < 10:
            return title
        return title + "\n" + color(_fit(cwd, width, tail=True), "dim")

    zh = getLang() == "zh"
    labels = ("技能", "工具", "召回记忆") if zh else ("Skills", "Tools", "Recalled")
    metrics = [f"{int(info[key])} {label}" for label, key in
               zip(labels, ("skills", "tools", "memory"), strict=True) if key != "memory" or int(info[key])]
    room = width - 30
    title = color(DISPLAY_NAME, "ink")
    if caps.tier != "none":
        title = f"\x1b[1m{title}\x1b[22m"
    hint = "/help  查看命令     @  引用文件" if zh else "/help  Commands     @  Files"
    fields = [
        "", title + color("   /   " + _fit(model, room - 12), "dim"),
        "", color(_fit(cwd, room, tail=True), "ink"),
        color(_fit("  ·  ".join(metrics), room), "dim"),
        "", color(_fit(hint, room), "jade"), "",
    ]
    return "\n".join("  " + _koala_row(_KOALA[i * 2], _KOALA[i * 2 + 1], caps.tier) + "    " + field
                     for i, field in enumerate(fields))
