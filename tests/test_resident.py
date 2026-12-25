"""The column padding the build puts into the game (tools/engine.py, PAD), run on an ARM core."""
import struct
import sys
from pathlib import Path

import unicorn
from unicorn import arm_const

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import engine  # noqa: E402

BUF, SRC, STACK, END = 0x02100000, 0x02101000, 0x02110000, 0x02120000
ADVANCE = 6          # every ASCII glyph of the made-up font


class Font:
    cmap = {c: c for c in range(0x20, 0x7F)}

    def widths(self, _):
        return 0, ADVANCE, ADVANCE


def call(entry, *args, name=b""):
    mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    mu.mem_map(0x02000000, 0x200000)
    mu.mem_write(engine.RESIDENT, engine.resident(Font()))
    mu.mem_write(SRC, name + b"\0")
    mu.mem_write(BUF, name + b"\0" if entry else b"\xee" * 64)
    for reg, value in zip((arm_const.UC_ARM_REG_R0, arm_const.UC_ARM_REG_R1, arm_const.UC_ARM_REG_R2), args):
        mu.reg_write(reg, value)
    mu.reg_write(arm_const.UC_ARM_REG_SP, STACK)
    mu.reg_write(arm_const.UC_ARM_REG_LR, END)
    mu.emu_start(engine.RESIDENT + entry, END, count=10000)
    return bytes(mu.mem_read(BUF, 64)), mu.reg_read(arm_const.UC_ARM_REG_R0)


def width(text):
    at, px = 0, 0
    while at < len(text):
        c = text[at]
        step = 2 if 0x81 <= c < 0xA0 or c >= 0xE0 else 1
        px += 13 if step == 2 else c - 0xB0 if 0xB0 <= c <= 0xBC else ADVANCE
        at += step
    return px


def pad(name, n):
    out = call(0, SRC, BUF, n, name=name)[0]
    return out[:out.index(0)]


def test_pad_name_fills_the_column_in_pixels():
    for name in (b"", b"Swif", b"Macsa", "ウ".encode("cp932") * 3):
        out = pad(name, 10)
        assert out.startswith(name) and len(out) <= 10 and width(out) == max(65, width(name))


def test_pad_name_never_cuts_a_character_and_stays_in_the_buffer():
    assert pad(b"abc" + "ウウウウ".encode("cp932"), 10) == b"abc" + "ウウウ".encode("cp932") + b"\xb8"  # 57 + 8 px
    assert pad(b"Phantom Beast Shoes", 10) == b"Phantom Be"
    assert pad(b"True Sealing Megalith", engine.LONG_NAMES) == b"True Sealing Megalith"


def test_fix_name_fills_exactly_up_to_the_next_column():
    for name in (b"Gladius", b"Rose Quartz Necklace", b"a" * 21):
        out, length = call(4, BUF, 22, name=name)
        assert length == 22 and out[:len(name)] == name and 0 not in out[:22]
        # each byte left holds a blank of at most 12 px
        assert width(out[:22]) == max(width(name), min(143, width(name) + 12 * (22 - len(name))))
