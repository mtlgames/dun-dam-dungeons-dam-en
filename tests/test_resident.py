"""The code the build puts into the game (tools/engine.py, PAD), run on an ARM core, and the sizes it must keep."""
import re
import sys
from pathlib import Path

import keystone
import unicorn
from unicorn import arm_const

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ai33  # noqa: E402
import engine  # noqa: E402
import insert  # noqa: E402
import leafcache  # noqa: E402

BUF, SRC, STACK, END = 0x02100000, 0x02101000, 0x02110000, 0x02120000
HERO = 0x020ACB78    # the hero's name
ADVANCE = 6          # every ASCII glyph of the made-up font
PAD_NAME, FIX_NAME, SET_NAME, LEADER_NAME, TIGHT_TEXT, FIT_SQUAD, WORN_NAME, BUTTON_PLATE, PAD_FORMAT = range(0, 36, 4)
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
        mu.mem_write(at, engine.assemble(stub, at))
    # the menu functions behind button_plate: the label's x goes to BUF, the plate comes back as its size (99: by bytes)
    for at, code in ((engine.LABEL_AT, f"mov r3, #{BUF}; str r1, [r3]; mov r0, #1; bx lr"), (engine.PLATE, "bx lr"),
                     (engine.PLATE_BY_BYTES, "mov r0, #99; bx lr")):
        mu.mem_write(at, engine.assemble(code, at))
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


def test_button_label_is_centred_on_the_smallest_plate_that_holds_it():
    for name in (b"", b"OK", b"Back", b"Repair", b"Confirm", b"Select All", b"W" * 12, "ウウ".encode("cp932")):
        out, size = call(BUTTON_PLATE, SRC, 1, name=name)
        ink, plate = width(name) - 1, 26 + 16 * size      # the plate without its frame
        left = int.from_bytes(out[:4], "little") - engine.LABEL_X
        assert ink <= plate and (size == 0 or ink > plate - 16)
        assert 0 <= plate - ink - 2 * left <= 1
    assert call(BUTTON_PLATE, SRC, 1, name=b"W" * 20)[1] == 3 and call(BUTTON_PLATE, SRC, 0, name=b"OK")[1] == 99
    assert call(BUTTON_PLATE, SRC, 9, name=b"OK")[1] == 99


def test_sprintf_pads_a_name_in_pixels():
    for name in (b"", b"Swif", b"Macsa", b"Meralda", b"Wide Names", b"Longer than all", "ウ".encode("cp932") * 3):
        for left in (100, 2):
            stream = name.ljust(32, b"\0") + left.to_bytes(4, "little") + BUF.to_bytes(4, "little")
            blanks = call(PAD_FORMAT, SRC + 32, SRC, 10, name=stream)[0].split(b"\xee")[0]
            assert all(0xB0 < c <= 0xBC for c in blanks) and len(blanks) <= left
            assert len(name + blanks) <= max(10, len(name) + 1)
            assert left == 2 or width(name + blanks) == max(65, width(name))


def test_marked_strings_are_drawn_tighter():
    """tight_text lowers the canvas's letter spacing while DRAW_TEXT runs, for a string that starts with TIGHT only, and
    starts a name too wide for the item panel (x 64, y 24) further left."""
    layer, item = 0x02102000, 0x02103000
    wide = b"M" * (engine.PANEL_ROOM // ADVANCE + 1)
    over = width(wide) - engine.PANEL_ROOM
    for text, y, spacing, x in ((bytes([engine.TIGHT]) + b"Tunnel 13", 40, 1, 64), (b"Tunnel 13", 24, 2, 64),
                                (None, 24, 2, 64), (wide, 24, 2, 64 - over), (wide, 40, 2, 64)):
        mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        mu.mem_map(0x02000000, 0x200000)
        mu.mem_write(engine.RESIDENT, engine.resident(Font()))
        stub = ("ldrsh r0, [r1, #0x3c]; strh r0, [r1, #0x40]; ldrsh r0, [r2, #0x14]; strh r0, [r1, #0x44]; mov r0, #7;"
                "mov r3, #0; mov r2, #0; bx lr")
        mu.mem_write(engine.DRAW_TEXT, engine.assemble(stub, engine.DRAW_TEXT))
        mu.mem_write(SRC, (text or b"") + b"\0")
        mu.mem_write(layer + 0x3C, (2).to_bytes(2, "little"))
        mu.mem_write(item + 4, (SRC if text else 0).to_bytes(4, "little"))
        mu.mem_write(item + 0x14, (y << 16 | 64).to_bytes(4, "little"))
        for reg, value in ((arm_const.UC_ARM_REG_R1, layer), (arm_const.UC_ARM_REG_R2, item),
                           (arm_const.UC_ARM_REG_SP, STACK), (arm_const.UC_ARM_REG_LR, END)):
            mu.reg_write(reg, value)
        mu.emu_start(engine.RESIDENT + TIGHT_TEXT, END, count=1000)
        half = lambda at: int.from_bytes(mu.mem_read(at, 2), "little")
        assert (half(layer + 0x40), half(layer + 0x3C), mu.reg_read(arm_const.UC_ARM_REG_R0)) == (spacing, 2, 7)
        assert (half(layer + 0x44), half(item + 0x14)) == (x, 64)


def test_the_squad_panel_shows_short_trait_names():
    record = 0x02102000
    for family, name in [*enumerate(engine.SHORT_TRAITS[:10]), (engine.LURE, "Lure"), (11, None)]:
        mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        mu.mem_map(0x02000000, 0x200000)
        mu.mem_write(engine.RESIDENT, engine.resident(Font()))
        mu.mem_write(engine.TRAIT, bytes(
            engine.assemble(f"ldr r0, [pc]; bx lr; .word {record}", engine.TRAIT)))
        mu.mem_write(record + 6, bytes([family]))
        mu.reg_write(arm_const.UC_ARM_REG_SP, STACK)
        mu.reg_write(arm_const.UC_ARM_REG_LR, END)
        mu.emu_start(engine.RESIDENT + 40, END, count=100)
        got = mu.reg_read(arm_const.UC_ARM_REG_R0)
        if name is None:
            assert got == record
        else:
            at = int.from_bytes(mu.mem_read(got, 4), "little")
            assert bytes(mu.mem_read(at, 8)).split(b"\0")[0].decode("cp932") == name


def test_a_shout_does_not_move_the_wipe_of_the_name_plate():
    for lines_at, plate in ((8, 0), (8 + engine.SHOUT_IN, 0), (40, 32)):
        mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        mu.mem_map(0x02000000, 0x200000)
        mu.mem_write(engine.RESIDENT, engine.resident(Font()))
        mu.reg_write(arm_const.UC_ARM_REG_R1, lines_at)
        mu.reg_write(arm_const.UC_ARM_REG_LR, END)
        mu.emu_start(engine.RESIDENT + 48, END, count=20)
        assert mu.reg_read(arm_const.UC_ARM_REG_R1) == plate


def test_an_empty_line_is_added_without_reading_address_0():
    strcat = ("end: ldrb r2, [r0], #1; cmp r2, #0; bne end; sub r0, r0, #1;"
              "copy: ldrb r2, [r1], #1; strb r2, [r0], #1; cmp r2, #0; bne copy; bx lr")
    for line, page in ((SRC, b"Flames.\nTown"), (0, b"Flames.\n")):
        mu = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
        mu.mem_map(0x02000000, 0x200000)      # nothing at 0: a read there raises, as it stops a console
        mu.mem_write(engine.RESIDENT, engine.resident(Font()))
        mu.mem_write(engine.STRCAT, engine.assemble(strcat, engine.STRCAT))
        mu.mem_write(BUF, b"Flames.\n\0")
        mu.mem_write(SRC, b"Town\0")
        mu.reg_write(arm_const.UC_ARM_REG_R0, BUF)
        mu.reg_write(arm_const.UC_ARM_REG_R1, line)
        mu.reg_write(arm_const.UC_ARM_REG_LR, END)
        mu.emu_start(engine.RESIDENT + 52, END, count=200)
        assert cstr(mu.mem_read(BUF, 64)) == page
    (at, old, new), = engine.EMPTY_LINE
    assert old == engine.branch_link(at, engine.STRCAT) and new == engine.branch_link(at, engine.RESIDENT + 52)


def test_only_message_lines_become_empty():
    """The getter of script strings returns 0 for an empty one. The line command is guarded (EMPTY_LINE), names and choices
    are not, so no string that the original fills may be empty unless only the line command shows it."""
    checked = 0
    scripts = {path: ai33.instructions(data) for pack in ("EventScriptPack.fbe", "CharaScriptPack.fbe", "ShopScriptPack.fbe")
               for path, data in leafcache.leaves(pack) if data[:4] == b"AI33"}
    for d in insert.docs():
        if d["format"] != "ymdh":
            continue
        emptied = set()
        for e in d["entries"]:
            if e.get("lines") and e.get("en"):
                parts = insert.split_page(e["en"].encode("cp932", "replace"), e["lines"])
                emptied |= {n for n, s in zip(e["lines"], parts) if not s}
        if not emptied:
            continue
        code = scripts[d["source"].rsplit("/", 1)[0] + "/000"]
        users = {n: {op for _, op, args in code if args and args[0] == (1, n) and op in (ai33.LINE, ai33.NAME, ai33.CHOICE)}
                 for n in emptied}
        assert all(ops == {ai33.LINE} for ops in users.values()), (d["source"], users)
        checked += len(emptied)
    assert checked > 1600


def test_squad_names_fit_their_16_byte_buffers():
    entry = next(e for d in insert.docs() for e in d["entries"] if e["id"] == insert.SQUAD_NAME)
    stored = insert.raw(insert.stored(entry, entry["en"]), entry["id"])
    assert stored.startswith(b"%s") and len(stored) - 2 + engine.NAME_BYTES + 1 <= 16
    assert insert.NAME_LENGTH <= engine.NAME_BYTES


def test_the_reports_spacer_keeps_two_bytes():
    entry = next(e for d in insert.docs() for e in d["entries"] if e["id"] == insert.SPACER)
    assert len(insert.raw(insert.stored(entry, entry["en"]), entry["id"])) == 2


def test_no_percent_sign_becomes_a_printf_code():
    """Panels draw strings as printf formats: "10% of" was drawn as "100f". A number's width may change ("%2D" to "%D")."""
    code = re.compile(r"%[-+ #0]*\d*(?:\.\d+)?[A-Za-z%]?")
    codes = lambda text: sorted(c[0] + c[-1] for c in code.findall(text.strip()))
    for e in (e for d in insert.docs() for e in d["entries"] if e.get("en")):
        assert codes(insert.stored(e, e["en"])) == codes(e["jp"]) or e["id"] == insert.REPORT_TEMPLATE, e["id"]


def test_item_names_with_prefix_fit_their_field():
    docs = insert.docs()
    prefixes = [e["en"] for d in docs if d["source"] == "DataBase.fbe/028" for e in d["entries"]
                if any(field == 0 for _, field in e["slots"]) and e["status"] != "data" and e.get("en")]
    names = [e["en"] for d in docs if d["source"].startswith("DataBase.fbe/0") and d["format"] == "myu0_fixed"
             for e in d["entries"] if e.get("en")]
    longest = max(map(len, prefixes)) + max(map(len, names)) + len("＋9".encode("cp932"))
    # NAME_FIELD is the tightest buffer a whole item name goes into (the equip list's has 64, EQUIP_NAME)
    assert longest < engine.NAME_FIELD
