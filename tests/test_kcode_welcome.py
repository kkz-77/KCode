import re

from prompt_toolkit.utils import get_cwidth

from ruocun.tui.capabilities import Capabilities
from ruocun.tui.welcome import Welcome


def test_startup_card():
    info = dict(model="deepseek-v4-pro", cwd="开发目录/" * 18 + "KCode", memory="3", skills="8", tools="22")
    for bg in ("dark", "light"):
        for tier in ("none", "ansi16", "ansi256", "truecolor"):
            for cols, rows in ((100, 40), (63, 17), (58, 20), (80, 12), (15, 8)):
                text = Welcome(info, Capabilities(tier, True, cols), bg, terminalRows=rows)
                assert ("\x1b" in text) == (tier != "none")
                lines = re.sub(r"\x1b\[[0-9;]*m", "", text).splitlines()
                assert "KCode" in lines[0] or "KCode" in lines[1]
                assert all(get_cwidth(line) < cols for line in lines)
                if cols >= 63 and rows >= 17:
                    assert len(lines) == 8
                    assert "/help" in lines[6] and "22" in lines[4]
                    assert "…" in lines[3] and "KCode" in lines[3]
                else:
                    assert len(lines) <= 2


def test_koala_palette_on_limited_terminals():
    from prompt_toolkit.formatted_text import ANSI, to_formatted_text

    info = dict(model="demo", cwd=".", memory="0", skills="8", tools="28")
    for tier in ("none", "ansi16", "truecolor"):
        card = Welcome(info, Capabilities(tier, True, 90))
        styles = {style for style, char in to_formatted_text(ANSI(card)) if char in "▀▄█"}
        if tier == "none":
            assert styles == {""}
        else:
            assert len(styles) >= 5
            assert any("bg:" in style for style in styles)
