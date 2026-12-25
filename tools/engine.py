"""Code changes the English text needs (docs/re/insert.md, Engine patches): same-size instruction edits."""
import struct

import keystone

# The control-code expander reads the code number and its argument as halfwords. Japanese is two bytes per character, so
# a code always sat at an even address; after an odd count of one-byte letters the read is unaligned, gives a wrong
# number, and the game calls a garbage address (the town's dam scene froze). All numbers are below 256: read one byte.
UNALIGNED_CODES = [
    (0x02031718, 0x11DA00B2, 0x15DA0002),  # expander: ldrhne r0, [sl, #2] -> ldrbne
    (0x02031728, 0xE1DA20B2, 0xE5DA2002),  # expander, unknown code: ldrh r2, [sl, #2] -> ldrb
    (0x020497A0, 0xE1D020B4, 0xE5D02004),  # colour: ldrh r2, [r0, #4] -> ldrb
    (0x020497C4, 0xE1D020B4, 0xE5D02004),
    (0x020497DC, 0xE1D420B4, 0xE5D42004),  # inserted text: ldrh r2, [r4, #4] -> ldrb
    (0x020497F0, 0xE1D400B4, 0xE5D40004),
]

# The name entry screen takes 5 letters; a member record holds 8. Its object keeps the letters at +0x50 (4 bytes each)
# and the finished name at +0x64 (16 bytes): both move behind the object, which grows from 0xb4 to 0xe8 bytes, to
# +0xb4 (8 letters) and +0xd4 (20 bytes). The row of cells starts 3 tiles further left to stay centred.
NAME_LETTERS = 8
NAME_ENTRY = [
    (0x020E6010, 0xE3A000B4, 0xE3A000E8),  # size of the object
    (0x020E6320, 0xE1C125B2, 0xE1C12BB6),  # start: no letters
    (0x020E6324, 0xE3530005, 0xE3530008),
    (0x020E6350, 0xE3A02005, 0xE3A02008),  # start: letters of the given name
    (0x020E6358, 0xE2800050, 0xE28000B4),
    (0x020E6390, 0xE3A02005, 0xE3A02008),  # start: letters of a recruit's name (NameEntryData 7, 8)
    (0x020E6394, 0xE2800050, 0xE28000B4),
    (0x020E788C, 0xE282000B, 0xE2820008),  # cell frame: first tile
    (0x020E7B4C, 0xE35E0005, 0xE35E0008),  # key pressed: the row is full
    (0x020E7BA8, 0xE1C015B2, 0xE1C01BB6),
    (0x020E7BC0, 0xE5C02050, 0xE5C020B4),
    (0x020E7BD0, 0xE5C08051, 0xE5C080B5),
    (0x020E7C38, 0xE1C074BE, 0xE1C07BB2),  # delete
    (0x020E7C94, 0xE3500005, 0xE3500008),  # third key of the side column
    (0x020E7CB8, 0xE1C025B2, 0xE1C02BB6),
    (0x020E7CCC, 0xE5C02050, 0xE5C020B4),
    (0x020E7CE0, 0xE5C02051, 0xE5C020B5),
    (0x020E7D3C, 0xE1D994BE, 0xE1D99BB2),  # voicing marks
    (0x020E7D6C, 0xE5D1004D, 0xE5D100B1),
    (0x020E7D78, 0x05C1604D, 0x05C160B1),
    (0x020E7DB4, 0xE1D994BE, 0xE1D99BB2),
    (0x020E7DC4, 0xE5D3304C, 0xE5D330B0),
    (0x020E7E00, 0xE5C0104D, 0xE5C010B1),
    (0x020E81BC, 0xE3A01059, 0xE3A01041),  # drawn name: clear x, width; first letter's x
    (0x020E81CC, 0xE3A03050, 0xE3A03080),
    (0x020E8200, 0xE3A0A059, 0xE3A0A041),
]
# The hero's record has 12 bytes for the name (flags follow), too short for 8 two-byte letters. Its setter, rewritten in
# place, stores full-width letters and digits (82 xx) as ASCII; symbols (81 xx) stay two bytes. Stops at 11 bytes.
HERO_NAME = [
    (0x020341FC, 0x059F1028, 0x059F1038),  # ldreq r1, [pc, #0x38]   (cmp r1, #0 stays; the next function's literal)
    (0x02034200, 0xE3A03000, 0xE3A0300B),  # mov r3, #11
    (0x02034204, 0xE19020D3, 0xE4D02001),  # loop: ldrb r2, [r0], #1
    (0x02034208, 0xE3520000, 0xE3520082),  # cmp r2, #0x82
    (0x0203420C, 0x0A000003, 0x04D02001),  # ldrbeq r2, [r0], #1
    (0x02034210, 0xE7C12003, 0x004223A2),  # subeq r2, r2, r2, lsr #7     small letters: one less
    (0x02034214, 0xE2833001, 0x0242201F),  # subeq r2, r2, #0x1f
    (0x02034218, 0xE353000B, 0xE4C12001),  # strb r2, [r1], #1
    (0x0203421C, 0xBAFFFFF8, 0xE3520000),  # cmp r2, #0
    (0x02034220, 0xE3A00000, 0x12533001),  # subsne r3, r3, #1
    (0x02034224, 0xE7C10003, 0x1AFFFFF6),  # bne loop
    (0x02034228, 0xE12FFF1E, 0xE5C13000),  # strb r3, [r1]          the end mark when all 11 bytes are used
    (0x0203422C, 0x020ACB78, 0xE12FFF1E),  # bx lr
]
# A recruit's record has 16 bytes: 8 two-byte letters fill it and leave no end mark. The hire screen copied the finished
# name (r0) with strcpy; it now goes through the hero's setter and is stored as ASCII too.
RECRUIT_NAME = [
    (0x020C27AC, 0xE1A01000, 0xE2841FB2),  # add r1, r4, #0x2c8
    (0x020C27B0, 0xE2840FB2, 0xE2811B03),  # add r1, r1, #0xc00
    (0x020C27B4, 0xE2800B03, 0xE1A00000),  # nop
    (0x020C27B8, 0xEBFD681E, 0xEBFDC68E),  # bl 0x020341f8
]
# The builder of the finished name, written shorter; the space left holds a stub for the check that refuses a name in use
# (0x020e8784: strcmp with the 64 members and NameEntryData 008, all ASCII now). It puts the ASCII form of the typed or
# suggested name into the finished-name buffer, which every later use builds again, and checks that.
NAME_IN_USE = [
    (0x020E67DC, 0xE5900000, 0xE5901000),  # ldr r1, [r0]            the object
    (0x020E67E0, 0xE3500000, 0xE1B00001),  # movs r0, r1
    (0x020E67E4, 0x03A00000, 0x08BD8008),  # popeq {r3, pc}
    (0x020E67E8, 0x08BD8008, 0xE28100D4),  # add r0, r1, #0xd4       the finished name: clear 20 bytes
    (0x020E67EC, 0xE2802064, 0xE3A02000),  # mov r2, #0
    (0x020E67F0, 0xE3A01004, 0xE5802000),  # str r2, [r0]
    (0x020E67F4, 0xE3A00000, 0xE5802004),  # str r2, [r0, #4]
    (0x020E67F8, 0xE5C20000, 0xE5802008),  # str r2, [r0, #8]
    (0x020E67FC, 0xE5C20001, 0xE580200C),  # str r2, [r0, #0xc]
    (0x020E6800, 0xE5C20002, 0xE5802010),  # str r2, [r0, #0x10]
    (0x020E6804, 0xE5C20003, 0xE58D0000),  # str r0, [sp]
    (0x020E6808, 0xE2822004, 0xE1D12AF2),  # ldrsh r2, [r1, #0xa2]
    (0x020E680C, 0xE2511001, 0xE28110B4),  # add r1, r1, #0xb4
    (0x020E6810, 0x1AFFFFF8, 0xEB000735),  # bl 0x020e84ec           build it from the letters
    (0x020E6814, 0xE59F0020, 0xE8BD8001),  # pop {r0, pc}
    (0x020E6818, 0xE5901000, 0xE92D4008),  # stub: push {r3, lr}
    (0x020E681C, 0xE1D12AF2, 0xE59F1018),  # ldr r1, [pc, #0x18]
    (0x020E6820, 0xE2810064, 0xE5911000),  # ldr r1, [r1]
    (0x020E6824, 0xE2811050, 0xE28110D4),  # add r1, r1, #0xd4
    (0x020E6828, 0xEB00072F, 0xE58D1000),  # str r1, [sp]
    (0x020E682C, 0xE59F0008, 0xEBFD3671),  # bl 0x020341f8           the hero's setter
    (0x020E6830, 0xE5900000, 0xE8BD4001),  # pop {r0, lr}
    (0x020E6834, 0xE2800064, 0xEA0007D2),  # b 0x020e8784
    (0x020E6838, 0xE8BD8008, 0xE1A00000),  # nop
    (0x020E7E58, 0xEB000249, 0xEBFFFA6E),  # OK pressed: bl stub
    (0x020E8758, 0xEB000009, 0xEBFFF82E),  # suggested name: bl stub
]
# Lists line their columns up by padding a name to a fixed number of bytes (func 0x02047e34: r0 name, r1 out, r2 bytes)
# with two-byte blanks. After a one-byte name of odd length the last blank was cut in half and drawn as stray signs, and
# proportional letters put the next column anywhere. The function now jumps to PAD below, which pads by pixels to the
# width the original had (a two-byte blank is 13 px) with one-byte blanks of 1-12 px (tools/font_en.py, BLANKS).
PAD_FUNC = 0x02047E34
RESIDENT = 0x020F1CA0      # where PAD lies: the start of the resident block (tools/insert.py, ARENA_LO)
LONG_NAMES = 18            # the item list: its name field holds 32 bytes, so English names may pass 18
#
# Four more functions pad inline, in a buffer whose next column starts at byte N (item lists: count and price). They call
# FIX instead: the blanks fill exactly N bytes, as wide as N bytes of Japanese blanks would have made the line.
PAD = f"""
    b pad_name                  @ RESIDENT
    b fix_name                  @ RESIDENT + 4: r0 NUL-terminated buffer, r1 = N; returns N (or the length, if longer)
pad_name:
    push {{r4, r5, r6, r7, r8, lr}}
    cmp r0, #0
    cmpne r1, #0
    popeq {{r4, r5, r6, r7, r8, pc}}
    cmp r2, #0
    pople {{r4, r5, r6, r7, r8, pc}}
    add r3, r2, r2, lsl #2
    add r3, r3, r2, lsl #3
    lsr r3, r3, #1              @ target px: 13 for every two bytes
    mov r8, r2
    cmp r2, #{LONG_NAMES}
    moveq r8, #31
    mov r4, #0                  @ bytes
    mov r5, #0                  @ px
    adr r7, widths
copy:
    cmp r4, r8
    bge pad
    ldrb r6, [r0, r4]
    cmp r6, #0
    beq pad
    cmp r6, #0x81
    blo one
    cmp r6, #0xa0
    blo two
    cmp r6, #0xe0
    bhs two
one:
    sub r12, r6, #0x20
    cmp r12, #95
    ldrblo r12, [r7, r12]
    movhs r12, #7
    strb r6, [r1, r4]
    add r4, r4, #1
    add r5, r5, r12
    b copy
two:
    add r12, r4, #2
    cmp r12, r8
    bgt pad
    strb r6, [r1, r4]
    add r4, r4, #1
    ldrb r6, [r0, r4]
    strb r6, [r1, r4]
    add r4, r4, #1
    add r5, r5, #13
    b copy
pad:
    subs r12, r3, r5
    ble done
    cmp r4, r8
    bge done
    cmp r12, #12
    movgt r12, #12
    add r6, r12, #0xb0
    strb r6, [r1, r4]
    add r4, r4, #1
    add r5, r5, r12
    b pad
done:
    mov r6, #0
    strb r6, [r1, r4]
    pop {{r4, r5, r6, r7, r8, pc}}
fix_name:
    push {{r4, r5, r6, r7, r8, lr}}
    add r3, r1, r1, lsl #2
    add r3, r3, r1, lsl #3
    lsr r3, r3, #1              @ target px
    mov r4, #0                  @ bytes
    mov r5, #0                  @ px
    adr r7, widths
measure:
    ldrb r6, [r0, r4]
    cmp r6, #0
    beq fill
    cmp r6, #0x81
    blo narrow
    cmp r6, #0xa0
    blo wide
    cmp r6, #0xe0
    bhs wide
narrow:
    sub r12, r6, #0x20
    cmp r12, #95
    ldrblo r12, [r7, r12]
    movhs r12, #7
    add r4, r4, #1
    add r5, r5, r12
    b measure
wide:
    add r4, r4, #2
    add r5, r5, #13
    b measure
fill:
    cmp r4, r1
    bge filled
    subs r12, r3, r5
    movlt r12, #0
    cmp r12, #12
    movgt r12, #12
    add r6, r12, #0xb0
    strb r6, [r0, r4]
    add r4, r4, #1
    add r5, r5, r12
    b fill
filled:
    mov r0, r4
    pop {{r4, r5, r6, r7, r8, pc}}
widths:
"""
# the item list cut the padded name at 18 bytes itself; PAD ends the string
LIST_CUT = [(0x020C2BDC, 0xE5CD501A, 0xE1A00000)]  # strb r5, [sp, #0x1a] -> nop


def branch(at, to):
    return 0xEA000000 | (to - at - 8) // 4 & 0xFFFFFF


# The member list is "%s            " (name, then the squad behind the portrait): 12 spaces of 7 px in the original, 4 px
# in the English font, which put the squad under the portrait. Seven blanks of 12 px (byte 0xBC) are the same 84 px.
SQUAD_COLUMN = [(0x020F058C + 4 * i, old, new) for i, (old, new) in enumerate(zip(
    struct.unpack("<4I", b"%s            \0\0"), struct.unpack("<4I", b"%s" + b"\xbc" * 7 + bytes(7))))]


# Mission list: mission at 8, squads at 78 and 162 (14 * 5 or 11, + 8). Mission names need 92 px: mission at 4, squads at
# 100 and 178 (13 * 6 or 12, + 22); tools/gfx_en.py moves the two upright lines of the row sprite to match.
def mission_row(mul_eq):
    """The four words that compute a squad's x, from the `moveq r1` on (the mul at mul_eq + 0xc stays)."""
    return [(mul_eq, 0x03A01005, 0x03A01006), (mul_eq + 4, 0x13A0100B, 0x13A0100C), (mul_eq + 8, 0xE3A0000E, 0xE3A0000D)]


MISSION_LIST = (mission_row(0x0207881C) + mission_row(0x020788B8)
                + [(at, 0xE2801008, 0xE2801016) for at in (0x0207882C, 0x020788C8)]          # add r1, r0, #22
                + [(at, 0xE3A01008, 0xE3A01004) for at in (0x020787F0, 0x02078894, 0x0207891C)])  # mov r1, #4


# Daily report, building rows: three digits go behind the 6-letter label (tools/insert.py, REPORT_TEMPLATE).
REPORT_DIGITS = [(0x020B9AE8, 0xE2800004, 0xE2800006)]  # add r0, r0, #4 -> #6


def call_fix(at, first_words, buffer, size, after):
    """Four words over the head of an inline padding loop: FIX(buffer, size), then on past the loop. `buffer` is the
    instruction that sets r0."""
    new = [buffer, 0xE3A01000 | size, branch(at + 8, RESIDENT + 4) | 0x01000000, branch(at + 12, after)]
    return [(at + 4 * i, old, word) for i, (old, word) in enumerate(zip(first_words, new))]


MOV_R0_R4, MOV_R0_R6, ADD_R0_R4_12 = 0xE1A00004, 0xE1A00006, 0xE284000C
LOOP_R4 = (0xE59F2050, 0xE59F1050, 0xE1D230D0, 0xE084C000)
PATCHES = {  # module (overlay number): [(address, old word, new word)]
    "arm9": UNALIGNED_CODES + HERO_NAME + MISSION_LIST + [(PAD_FUNC, 0xE92D4010, branch(PAD_FUNC, RESIDENT))]
    + call_fix(0x0206C9A0, LOOP_R4, MOV_R0_R4, 0x1A, 0x0206C9C8)
    + call_fix(0x0206CA18, (0xE59F2040, 0xE59F1040, 0xE1D230D0, 0xE084C000), MOV_R0_R4, 0x1E, 0x0206CA40)
    + call_fix(0x0206CA84, (0xE59F2068, 0xE59F1068, 0xE1D230D0, 0xE086C000), MOV_R0_R6, 0x16, 0x0206CAAC),
    5: REPORT_DIGITS,
    6: NAME_ENTRY + RECRUIT_NAME + NAME_IN_USE + LIST_CUT + SQUAD_COLUMN
    + call_fix(0x020B6F04, (0xE59F2048, 0xE59F1048, 0xE1D230D0, 0xE084C000), ADD_R0_R4_12, 0x1C, 0x020B6F2C),
}


def resident(font):
    """The code the patches jump to, with the advance of every ASCII glyph of the English font (nftr.Font) behind it."""
    code = bytes(keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm(PAD, RESIDENT)[0])
    widths = bytes(font.widths(font.cmap[c])[2] for c in range(0x20, 0x7F))
    return code + widths + bytes(-len(widths) % 4)


def patch(data, base, words):
    """`data` (loaded at `base`) with the words changed; every address must still hold the original instruction."""
    data = bytearray(data)
    for address, old, new in words:
        found = struct.unpack_from("<I", data, address - base)[0]
        if found != old:
            raise ValueError(f"engine.py: {address:#x} holds {found:#010x}, expected {old:#010x}")
        struct.pack_into("<I", data, address - base, new)
    return bytes(data)


def apply(rom):
    """Patch the ndspy ROM."""
    rom.arm9 = patch(rom.arm9, rom.arm9RamAddress, PATCHES["arm9"])
    for number, overlay in rom.loadArm9Overlays([n for n in PATCHES if n != "arm9"]).items():
        rom.files[overlay.fileID] = patch(overlay.data, overlay.ramAddress, PATCHES[number])
