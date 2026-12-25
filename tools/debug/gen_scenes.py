"""Writes tools/debug/scenes.tsv, the debug tool's scene list: name, RAM byte proving the scene, frames.

    python -X utf8 tools/debug/gen_scenes.py"""
import re
import sys
from pathlib import Path

import ndspy.rom

sys.path.append(str(Path(__file__).resolve().parents[1]))
import fbe  # noqa: E402
import gfx  # noqa: E402

JAPANESE = re.compile("[ぁ-ヿ一-鿿]")

OUT = Path(__file__).with_name("scenes.tsv")

PHASE_NOW = 0x020AE4F0   # current phase (docs/re/flow.md)
PARAM = 0x020AE504       # parameter of the phase being entered
EVENT = 0x021CBBDC       # the event script object's script number (low byte)

SHOPS = 78               # ShopScriptPack[1]
FACILITIES = {n: n for n in (1, 2, 3, 4, 5, 6, 7, 8, 10)} | {9: 8}  # 9: the encyclopedia, screen 8 in its other mode
TUTORIALS = range(20)
# Events whose first box needs longer than the default to appear, or that end early.
EVENT_FRAMES = {211: 1200}  # the developers' test event: one line, then on
# name: (flag, value, frames)
MENUS = {"town": (PHASE_NOW, 3, 2400), "organize": (PHASE_NOW, 4, 2600), "record": (PHASE_NOW, 3, 2600),
         "help": (PHASE_NOW, 3, 2600), "daisuke": (PHASE_NOW, 3, 2600), "battle": (PHASE_NOW, 2, 2900),
         "system": (PHASE_NOW, 3, 2600), "settings": (PHASE_NOW, 3, 2700), "members": (PHASE_NOW, 4, 2700)}
SCREENS = {"title": (PHASE_NOW, 1, 1200), "options": (PHASE_NOW, 1, 1300), "nameentry": (PHASE_NOW, 7, 1200),
           "night": (PHASE_NOW, 2, 2500), "result": (PHASE_NOW, 5, 1800), "ending": (PHASE_NOW, 8, 2500),
           "credits": (PHASE_NOW, 6, 9000)}  # wireless: blank without a second console (docs/re/flow.md)
TUTORIAL_PHASE = {}      # tutorial number: phase it shows in, where not the town's (3)


def events():
    """EventScriptPack[1] entries with Japanese text; the rest (placeholders, engine-only) show nothing."""
    for path, data in fbe.rom_leaves(ndspy.rom.NintendoDSRom.fromFile(gfx.ROM)):
        if path.startswith("EventScriptPack.fbe/001/") and data[:4] == b"YMDH":
            if any(JAPANESE.search(fbe.text_of(s).decode("cp932")) for s in fbe.strings(data)):
                yield int(path.split("/")[2].split("~")[0])


def rows():
    for n in events():
        yield f"event_{n}", EVENT, n & 0xFF, EVENT_FRAMES.get(n, 1500)
    for n in range(SHOPS):
        yield f"shop_{n}", PHASE_NOW, 3, 1600
    for n, param in FACILITIES.items():
        yield f"facility_{n}", PARAM, param, 2700
    for n in TUTORIALS:
        yield f"tutorial_{n}", PHASE_NOW, TUTORIAL_PHASE.get(n, 3), 2400
    for name, (flag, value, frames) in MENUS.items():
        yield f"menu_{name}", flag, value, frames
    for name, (flag, value, frames) in SCREENS.items():
        yield f"screen_{name}", flag, value, frames


if __name__ == "__main__":
    lines = [f"{name}\t0x{flag:08x}=0x{value:02x}\t{frames}" for name, flag, value, frames in rows()]
    OUT.write_text("# written by gen_scenes.py\n" + "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(lines), "scenes")
