"""The code the build puts into the game (tools/engine.py, PAD), run on an ARM core, and the sizes it must keep."""
import re
import sys
from pathlib import Path

import keystone
import unicorn
from unicorn import arm_const

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import engine  # noqa: E402
import insert  # noqa: E402

BUF, SRC, STACK, END = 0x02100000, 0x02101000, 0x02110000, 0x02120000
HERO = 0x020ACB78    # the hero's name
ADVANCE = 6          # every ASCII glyph of the made-up font
PAD_NAME, FIX_NAME, SET_NAME, LEADER_NAME, TIGHT_TEXT, FIT_SQUAD, WORN_NAME = 0, 4, 8, 12, 16, 20, 24
Z = 1 << 30


class Font:
    cmap = {c: c for c in range(0x20, 0x7F)}

    def widths(self, _):
        return 0, ADVANCE, ADVANCE


def call(entry, *args, name=b"", flags=0):
    mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    mu.mem_map(0x02000000, 0x200000)
    mu.mem_write(engine.RESIDENT, engine.resident(Font()))
    # the game's squad name function, as far as leader_name cares: a string at r0 into r1
    stub = "copy: ldrb r2, [r0], #1; strb r2, [r1], #1; cmp r2, #0; bne copy; bx lr"
    for at in (engine.SQUAD_NAME_FUNC, engine.SQUAD_NAME, engine.GEAR_NAME):
        mu.mem_write(at, bytes(keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm(stub, at)[0]))
    mu.mem_write(SRC, name + b"\0")
    mu.mem_write(BUF, name + b"\0" if entry == FIX_NAME else b"\xee" * 64)
    mu.mem_write(HERO, b"\xee" * 16)
    for reg, value in zip((arm_const.UC_ARM_REG_R0, arm_const.UC_ARM_REG_R1, arm_const.UC_ARM_REG_R2), args):
        mu.reg_write(reg, value)
    mu.reg_write(arm_const.UC_ARM_REG_CPSR, mu.reg_read(arm_const.UC_ARM_REG_CPSR) & ~Z | flags)
    mu.reg_write(arm_const.UC_ARM_REG_SP, STACK)
    mu.reg_write(arm_const.UC_ARM_REG_LR, END)
    mu.emu_start(engine.RESIDENT + entry, END, count=10000)
    at = HERO if flags & Z else BUF
    return bytes(mu.mem_read(at, 64 if at == BUF else 16)), mu.reg_read(arm_const.UC_ARM_REG_R0)


def cstr(data):
    return data[:data.index(0)]


def width(text):
    at, px = 0, 0
    while at < len(text):
        c = text[at]
        step = 2 if 0x81 <= c < 0xA0 or c >= 0xE0 else 1
        full = c == 0x82 and 0x4F <= text[at + 1] < 0x9B   # full-width digits and letters are drawn like ASCII
        px += 13 if step == 2 and not full else c - 0xB0 if 0xB0 <= c <= 0xBC else ADVANCE
        at += step
    return px


def pad(name, n):
    return cstr(call(PAD_NAME, SRC, BUF, n, name=name)[0])


def test_pad_name_fills_the_column_in_pixels():
    for name in (b"", b"Swif", b"Macsa", "ウ".encode("cp932") * 3):
        out = pad(name, 10)
        assert out.startswith(name) and len(out) <= engine.MIN_CUT and width(out) == max(65, width(name))


def test_pad_name_never_cuts_a_character_and_stays_in_the_buffer():
    assert pad(b"abc" + "ウウウウウウ".encode("cp932"), 10) == b"abc" + "ウウウウウ".encode("cp932")  # 14 bytes
    assert pad(b"Survey Inflow", 10) == b"Survey Inflow"
    assert pad(b"Laboratory", 6) == b"Laboratory"
    longest = b"Meteoric Fangbeast Greatshield\x81\x7b9"
    assert pad(longest, engine.LONG_NAMES) == longest


def test_fix_name_fills_exactly_up_to_the_next_column():
    for name in (b"Gladius", b"Rose Quartz Necklace", b"a" * 34):
        out, length = call(FIX_NAME, BUF, engine.NAME_FIELD, 160, name=name)
        assert length == engine.NAME_FIELD and out[:len(name)] == name and 0 not in out[:length]
        assert width(out[:length]) == max(width(name), min(160, width(name) + 12 * (length - len(name))))


def test_full_width_digits_are_measured_by_their_glyph():
    name = "Longsword+５".encode("cp932")   # an enhanced item: "+%D" prints full-width digits
    assert width(name) == 11 * ADVANCE
    padded = pad(name, engine.LONG_NAMES)    # the column is 18 bytes: 117 px
    assert width(padded) == 117 and padded.startswith(name)
    out, length = call(FIX_NAME, BUF, engine.NAME_FIELD, 160, name=name)
    assert width(out[:length]) == 160


def test_set_name_stores_letters_as_ascii_and_kana_whole():
    def stored(name, flags=0):
        return cstr(call(SET_NAME, SRC, 0 if flags else BUF, name=name, flags=flags)[0])

    full = "ＡbＺ０９ａｚ".replace("b", "ｂ").encode("cp932")
    assert stored(full) == b"AbZ09az"
    assert stored("あいうえお".encode("cp932")) == "あいうえお".encode("cp932")
    assert stored("あいうえおか".encode("cp932")) == "あいうえお".encode("cp932")
    assert stored("アイ・".encode("cp932")) == "アイ・".encode("cp932")
    assert stored(b"Macsa") == b"Macsa"
    assert stored(b"abcdefghij" + b"kl") == b"abcdefghij"
    assert stored("Ａｌａ".encode("cp932"), flags=Z) == b"Ala"


def test_leader_name_cuts_the_squad_suffix():
    suffix = insert.SQUAD_SUFFIX[1].encode("cp932")
    for name in (b"", b"Meralda", "ソあ".encode("cp932"), b"WWWWWWWW"):
        assert cstr(call(LEADER_NAME, SRC, BUF, name=name + suffix)[0]) == name
    assert suffix[0] == engine.SQUAD_CUT
    assert cstr(call(LEADER_NAME, SRC, BUF, name=b"none")[0]) == b"none"


def test_fit_squad_drops_the_suffix_behind_wide_names_only():
    suffix = insert.SQUAD_SUFFIX[1].encode("cp932")
    for name in (b"", b"Carzii", b"MWMWMWMW", "ソあ".encode("cp932"), "ソあいう".encode("cp932"), "Ａｂ".encode("cp932")):
        fits = width(name) <= engine.SQUAD_ROOM
        assert cstr(call(FIT_SQUAD, SRC, BUF, name=name + suffix)[0]) == name + suffix * fits
    assert cstr(call(FIT_SQUAD, SRC, BUF, name=b"none")[0]) == b"none"


def test_worn_gear_that_is_too_wide_goes_tight():
    fits = engine.WORN_ROOM // ADVANCE
    for name in (b"", b"Leaf Hat+1", b"W" * (fits - 1) + "５".encode("cp932"), b"W" * fits):
        assert cstr(call(WORN_NAME, SRC, BUF, name=name)[0]) == name
    for name in (b"W" * (fits + 1), b"W" * fits + "５".encode("cp932")):
        assert cstr(call(WORN_NAME, SRC, BUF, name=name)[0]) == bytes([engine.TIGHT]) + name


def test_marked_strings_are_drawn_tighter():
    """tight_text lowers the canvas's letter spacing while DRAW_TEXT runs, for a string that starts with TIGHT only."""
    layer, item = 0x02102000, 0x02103000
    for text, spacing in ((bytes([engine.TIGHT]) + b"Tunnel 13", 1), (b"Tunnel 13", 2), (None, 2)):
        mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        mu.mem_map(0x02000000, 0x200000)
        mu.mem_write(engine.RESIDENT, engine.resident(Font()))
        stub = "ldrsh r0, [r1, #0x3c]; strh r0, [r1, #0x40]; mov r0, #7; mov r3, #0; bx lr"
        mu.mem_write(engine.DRAW_TEXT, bytes(
            keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm(stub, engine.DRAW_TEXT)[0]))
        mu.mem_write(SRC, (text or b"") + b"\0")
        mu.mem_write(layer + 0x3C, (2).to_bytes(2, "little"))
        mu.mem_write(item + 4, (SRC if text else 0).to_bytes(4, "little"))
        for reg, value in ((arm_const.UC_ARM_REG_R1, layer), (arm_const.UC_ARM_REG_R2, item),
                           (arm_const.UC_ARM_REG_SP, STACK), (arm_const.UC_ARM_REG_LR, END)):
            mu.reg_write(reg, value)
        mu.emu_start(engine.RESIDENT + TIGHT_TEXT, END, count=1000)
        half = lambda at: int.from_bytes(mu.mem_read(at, 2), "little")
        assert (half(layer + 0x40), half(layer + 0x3C), mu.reg_read(arm_const.UC_ARM_REG_R0)) == (spacing, 2, 7)


def test_squad_names_fit_their_16_byte_buffers():
    entry = next(e for d in insert.docs() for e in d["entries"] if e["id"] == insert.SQUAD_NAME)
    stored = insert.raw(insert.stored(entry, entry["en"]), entry["id"])
    assert stored.startswith(b"%s") and len(stored) - 2 + engine.NAME_BYTES + 1 <= 16
    assert insert.NAME_LENGTH <= engine.NAME_BYTES


def test_no_percent_sign_becomes_a_printf_code():
    """Panels draw strings as printf formats: "10% of" was drawn as "100f"."""
    code = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?[A-Za-z%]?")
    for e in (e for d in insert.docs() for e in d["entries"] if e.get("en")):
        assert sorted(code.findall(insert.stored(e, e["en"]).strip())) == sorted(code.findall(e["jp"].strip())) \
            or e["id"] == insert.REPORT_TEMPLATE, e["id"]


def test_item_names_with_prefix_fit_their_field():
    docs = insert.docs()
    prefixes = [e["en"] for d in docs if d["source"] == "DataBase.fbe/028" for e in d["entries"]
                if any(field == 0 for _, field in e["slots"]) and e["status"] != "data" and e.get("en")]
    names = [e["en"] for d in docs if d["source"].startswith("DataBase.fbe/0") and d["format"] == "myu0_fixed"
             for e in d["entries"] if e.get("en")]
    longest = max(map(len, prefixes)) + max(map(len, names)) + len("＋9".encode("cp932"))
    # NAME_FIELD is the tightest buffer a whole item name goes into (the equip list's has 64, EQUIP_NAME)
    assert longest < engine.NAME_FIELD
