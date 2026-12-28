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
# The hero's record has 12 bytes for the name (flags follow), too short for 8 two-byte letters. Its setter branches to
# set_name (PAD below), which stores full-width letters and digits as ASCII; kana and symbols stay two bytes. At most
# NAME_BYTES, the original's 5 two-byte letters, so every column and buffer made for a Japanese name still holds it.
NAME_BYTES = 10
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
# Names are copied whole up to MIN_CUT bytes ("Survey Inflow" in a 10-byte column; every caller's buffer holds 14), and
# up to NAME_FIELD in the item list (LONG_NAMES), whose names reach 34.
MIN_CUT, LONG_NAMES, NAME_FIELD = 14, 18, 36
#
# Four more functions pad inline, in a buffer whose next column starts at byte N (item lists: count and price). They call
# FIX instead: the blanks fill exactly N bytes, up to a width in pixels; a longer name pushes the columns right.
SQUAD_CUT = "ｽ".encode("cp932")[0]   # "'s " in the squad name (tools/font_en.py, LIGATURES)
SQUAD_NAME_FUNC = 0x02035FF0         # r0 squad, r1 buffer, r2 name source
SQUAD_NAME = 0x02035FA8              # the same with the squad's number in r0
SQUAD_ROOM = 41                      # px a name may have before "'s Squad" (41 px) in the party panel (82 px, FIT_SQUAD)
# A string that starts with TIGHT (the font's 0 px blank) is drawn with its letters 1 px closer (MISSION_ROWS).
DRAW_TEXT, TIGHT = 0x0206FE0C, 0xB0
GEAR_NAME = 0x0205091C               # r0 gear record, r1 buffer: prefix, name and, up to +5, the level
WORN_ROOM = 164                      # px of a row in the list of worn gear, x 84 to 248 (WORN_GEAR)
PANEL_ROOM = 171                     # px of the name on the item panel, x 64 to 235; the widest, 174, starts 3 px earlier
PLATE_BY_BYTES = 0x0204E95C          # r0 label, r1 key icon (1-4 A, B, X, Y; 0 none) -> plate for its length in bytes
PLATE = 0x0204E974                   # r0 size 0-3, r1 key icon -> plate
# Squad panel: the leader's squad traits stand in two columns 38 px apart on at most two rows (two traits of the job, two
# of the one before), so "Attack Up" ran into the next one. The panel alone shows short names, as the original does (攻撃↑).
TRAIT, LURE = 0x0203F3D0, 28         # r0 trait number -> its record: name pointer, job, kind, family (0-9 as below, 28)
SHORT_TRAITS = ["ATK↑", "DEF↑", "HP↑", "MP↑", "MATK↑", "MDEF↑", "ACC↑", "AGI↑", "Luck↑", "EXP↑", "Lure"]
MESSAGE_LINE = 0x0204A314            # r0 window, r1 string, r2 flag: types one line
MESSAGE_NAME = 0x0204A35C            # r0 window, r1 string: the name plate's text, 8 px left of where the lines start
SHOUT_IN = 3                         # px (SHOUT_LINE)
STRCAT = 0x0201C950                  # r0 string, r1 string to add (EMPTY_LINE)
LABEL_AT, LABEL_X = 0x0204E684, 19  # r0 menu item, r1 x, r2 y of its label; the x behind the key icon
PAD = f"""
    b pad_name                 @ RESIDENT
    b fix_name                  @ RESIDENT + 4: r0 NUL-terminated buffer, r1 = N, r2 = px; returns max(N, length)
    b set_name                  @ RESIDENT + 8: r0 name, r1 record or 0 (flags of cmp r1, #0 still set)
    b leader_name               @ RESIDENT + 12: r0 squad, r1 buffer
    b tight_text                @ RESIDENT + 16: r1 text layer, r2 text item: DRAW_TEXT; tighter after a TIGHT byte, item names in frame
    b fit_squad                 @ RESIDENT + 20: r0 squad, r1 buffer, r2 name source: SQUAD_NAME, bare if too wide
    b worn_name                 @ RESIDENT + 24: r0 gear, r1 buffer: GEAR_NAME, tight if too wide
    b button_plate              @ RESIDENT + 28: r0 menu item + 0x10 (its label), r1 key icon -> its plate; centres the label
    b pad_format                @ RESIDENT + 32: r0 output [bytes left, pointer], r1 text just written there, r2 bytes
    b message_line              @ RESIDENT + 36: r0 window, r1 string, r2 flag, r6 message box -> MESSAGE_LINE, further in for a shout
    b short_trait               @ RESIDENT + 40: r0 trait number -> pointer to a pointer to its short name
    b message_name              @ RESIDENT + 44: r0 window, r1 name -> MESSAGE_NAME, its x not moved by a shout
    b plate_x                   @ RESIDENT + 48: r1 where the window's lines start -> where its name plate does
    b add_line                  @ RESIDENT + 52: r0 page, r1 line or 0 -> STRCAT, nothing for 0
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
    cmp r8, #{MIN_CUT}
    movlt r8, #{MIN_CUT}
    cmp r2, #{LONG_NAMES}
    moveq r8, #{NAME_FIELD}
    mov r4, #0                  @ bytes
    mov r5, #0                  @ px
    ldr r7, widths_at           @ too far for adr, which keystone then encodes wrong without a word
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
    cmp r12, #192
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
    ldrb r12, [r0, r4]
    strb r12, [r1, r4]
    add r4, r4, #1
    bl wide_px
    add r5, r5, r12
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
    mov r3, r2                  @ target px
    mov r4, #0                  @ bytes
    mov r5, #0                  @ px
    ldr r7, widths_at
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
    cmp r12, #192
    ldrblo r12, [r7, r12]
    movhs r12, #7
    add r4, r4, #1
    add r5, r5, r12
    b measure
wide:
    add r4, r4, #1
    ldrb r12, [r0, r4]
    add r4, r4, #1
    bl wide_px
    add r5, r5, r12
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
set_name:
    moveq r1, #0x02000000       @ no record given: the hero's, 0x020acb78
    orreq r1, r1, #0x000ac000
    orreq r1, r1, #0x00000b00
    orreq r1, r1, #0x00000078
    mov r3, #{NAME_BYTES}                  @ bytes left
letter:
    ldrb r2, [r0], #1
    cmp r2, #0
    beq named
    cmp r2, #0x81
    blo single
    cmp r2, #0xa0
    blo double
    cmp r2, #0xe0
    blo single
double:
    ldrb r12, [r0], #1
    cmp r2, #0x82
    bne keep
    cmp r12, #0x9f              @ 82 4f-9a: full-width digits and letters; from 9f: hiragana
    bhs keep
    sub r12, r12, r12, lsr #7   @ small letters: one less
    sub r2, r12, #0x1f
single:
    subs r3, r3, #1
    blt named
    strb r2, [r1], #1
    b letter
keep:
    subs r3, r3, #2
    blt named
    strb r2, [r1], #1
    strb r12, [r1], #1
    b letter
named:
    mov r2, #0
    strb r2, [r1]
    bx lr
leader_name:
    push {{r4, lr}}
    mov r4, r1
    mov r2, #0
    bl {SQUAD_NAME_FUNC}
seek:
    ldrb r2, [r4]
    cmp r2, #0
    popeq {{r4, pc}}
    cmp r2, #{SQUAD_CUT}
    beq cut
    cmp r2, #0x81
    blo next
    cmp r2, #0xa0
    addlo r4, r4, #1
    cmp r2, #0xe0
    addhs r4, r4, #1
next:
    add r4, r4, #1
    b seek
cut:
    mov r2, #0
    strb r2, [r4]
    pop {{r4, pc}}
tight_text:
    push {{r0, r1, r2, r3, r4, r5, r6, r7, r8, lr}}
    ldr r4, [r2, #4]
    cmp r4, #0
    beq tight_draw
    ldrb r3, [r4]
    cmp r3, #{TIGHT}
    beq tight_set
    ldr r3, [r2, #0x14]         @ x, y: the name on the item panel ends at the frame
    ldr r12, panel_name
    cmp r3, r12
    bne tight_draw
    bl text_px
    subs r5, r5, #{PANEL_ROOM}
    ble tight_draw
    ldr r4, [sp, #8]            @ too wide by r5 px: that much further left, inside the frame's margin
    rsb r3, r5, #64
    strh r3, [r4, #0x14]
    pop {{r0, r1, r2, r3}}
    bl {DRAW_TEXT}
    mov r3, #64
    strh r3, [r4, #0x14]
    pop {{r4, r5, r6, r7, r8, pc}}
tight_set:
    mov r4, r1
    ldrsh r5, [r4, #0x3c]       @ letter spacing of text typed out letter by letter, as list rows are
    sub r3, r5, #1
    strh r3, [r4, #0x3c]
    pop {{r0, r1, r2, r3}}
    bl {DRAW_TEXT}
    strh r5, [r4, #0x3c]
    pop {{r4, r5, r6, r7, r8, pc}}
tight_draw:
    pop {{r0, r1, r2, r3}}
    pop {{r4, r5, r6, r7, r8, lr}}
    b {DRAW_TEXT:#x}
panel_name:
    .word {24 << 16 | 64:#x}
text_px:                      @ r4 = string -> r5 = its px, r4 = behind its NUL; r6, r7, r12 change
    push {{lr}}
    mov r5, #0
    ldr r7, widths_at
text_char:
    ldrb r6, [r4], #1
    cmp r6, #0
    popeq {{pc}}
    cmp r6, #0x81
    blo text_one
    cmp r6, #0xa0
    blo text_two
    cmp r6, #0xe0
    bhs text_two
text_one:
    subs r12, r6, #0x20
    ldrbhs r12, [r7, r12]
    movlo r12, #0
    b text_add
text_two:
    ldrb r12, [r4], #1
    bl wide_px
text_add:
    add r5, r5, r12
    b text_char
fit_squad:
    push {{r4, r5, r6, r7, r8, lr}}
    mov r4, r1
    bl {SQUAD_NAME}
    mov r5, #0                  @ px of the name
    ldr r7, widths_at
squad_char:
    ldrb r6, [r4]
    cmp r6, #0
    popeq {{r4, r5, r6, r7, r8, pc}}
    cmp r6, #{SQUAD_CUT}
    beq squad_end
    mov r8, #1
    cmp r6, #0x81
    blo squad_one
    cmp r6, #0xa0
    blo squad_two
    cmp r6, #0xe0
    bhs squad_two
squad_one:
    sub r12, r6, #0x20
    ldrb r12, [r7, r12]
    b squad_px
squad_two:
    ldrb r12, [r4, #1]
    mov r8, #2
    bl wide_px
squad_px:
    add r5, r5, r12
    add r4, r4, r8
    b squad_char
squad_end:
    cmp r5, #{SQUAD_ROOM}
    movgt r6, #0
    strbgt r6, [r4]
    pop {{r4, r5, r6, r7, r8, pc}}
worn_name:
    push {{r4, r5, r6, r7, r8, lr}}
    mov r8, r1
    bl {GEAR_NAME}
    mov r4, r8
    bl text_px
    cmp r5, #{WORN_ROOM}
    pople {{r4, r5, r6, r7, r8, pc}}
worn_shift:                   @ r4 = behind the NUL: everything one byte on, TIGHT in front
    ldrb r6, [r4, #-1]!
    strb r6, [r4, #1]
    cmp r4, r8
    bhi worn_shift
    mov r6, #{TIGHT}
    strb r6, [r8]
    pop {{r4, r5, r6, r7, r8, pc}}
button_plate:
    sub r12, r1, #1
    cmp r12, #4
    bhs {PLATE_BY_BYTES}        @ no A, B, X or Y on it: as the original
    push {{r4, r5, r6, r7, r8, lr}}
    mov r4, r0
    mov r8, r1
    mov r5, #0                  @ px of the label
    ldr r7, widths_at
button_char:
    ldrb r6, [r0], #1
    cmp r6, #0
    beq button_end
    cmp r6, #0x81
    blo button_one
    cmp r6, #0xa0
    blo button_two
    cmp r6, #0xe0
    bhs button_two
button_one:
    sub r12, r6, #0x20
    ldrb r12, [r7, r12]
    b button_px
button_two:
    ldrb r12, [r0], #1
    bl wide_px
button_px:
    add r5, r5, r12
    b button_char
button_end:
    mov r6, #0                  @ plates 0-3: 28, 44, 60, 76 px
    mov r7, #28
button_wider:
    cmp r5, r7
    blt button_fits
    cmp r6, #3
    addlt r6, r6, #1
    addlt r7, r7, #16
    blt button_wider
button_fits:
    sub r1, r7, r5
    sub r1, r1, #1              @ 1 px frame at each side, and the last letter's gap is not ink
    cmp r1, #0
    movlt r1, #0
    mov r1, r1, asr #1
    add r1, r1, #{LABEL_X}
    sub r0, r4, #0x10
    mov r2, #0
    bl {LABEL_AT}
    mov r0, r6
    mov r1, r8
    pop {{r4, r5, r6, r7, r8, lr}}
    b {PLATE}
pad_format:
    push {{r4, r5, r6, r7, r8, lr}}
    mov r8, r0
    add r3, r2, r2, lsl #2
    add r3, r3, r2, lsl #3
    lsr r3, r3, #1              @ target px: 13 for every two bytes
    mov r4, r1
    mov r5, #0                  @ px
    ldr r7, widths_at
format_measure:
    ldrb r6, [r4], #1
    cmp r6, #0
    beq format_fill
    cmp r6, #0x81
    blo format_narrow
    cmp r6, #0xa0
    blo format_wide
    cmp r6, #0xe0
    bhs format_wide
format_narrow:
    sub r12, r6, #0x20
    cmp r12, #192
    ldrblo r12, [r7, r12]
    movhs r12, #7
    add r5, r5, r12
    b format_measure
format_wide:
    ldrb r12, [r4], #1
    bl wide_px
    add r5, r5, r12
    b format_measure
format_fill:
    subs r12, r3, r5
    pople {{r4, r5, r6, r7, r8, pc}}
    cmp r12, #12
    movgt r12, #12
    ldr r6, [r8]
    subs r6, r6, #1
    poplt {{r4, r5, r6, r7, r8, pc}}
    str r6, [r8]
    ldr r6, [r8, #4]
    add r1, r12, #0xb0
    strb r1, [r6], #1
    str r6, [r8, #4]
    add r5, r5, r12
    b format_fill
message_line:
    ldr r12, [r6, #8]           @ the box's window kind
    cmp r12, #2
    bne unshout_line
    mov r3, #{8 + SHOUT_IN}
    str r3, [r0, #0x38]         @ where the window's lines start: 8 in these boxes, other values in others
    b {MESSAGE_LINE:#x}
unshout_line:
    ldr r3, [r0, #0x38]
    cmp r3, #{8 + SHOUT_IN}
    moveq r3, #8
    str r3, [r0, #0x38]
    b {MESSAGE_LINE:#x}
message_name:
    ldr r3, [r0, #0x38]
    cmp r3, #{8 + SHOUT_IN}
    moveq r3, #8
    str r3, [r0, #0x38]
    b {MESSAGE_NAME:#x}
plate_x:
    cmp r1, #{8 + SHOUT_IN}
    moveq r1, #8
    sub r1, r1, #8
    bx lr
add_line:
    cmp r1, #0
    bxeq lr
    b {STRCAT:#x}
widths_at:
    .word widths
wide_px:                   @ r6, r12 = a two-byte character -> r12 = its advance
    cmp r6, #0x82               @ 82 4f-9a: full-width digits and letters (an item's "+5"), drawn like ASCII
    bne kana
    cmp r12, #0x4f
    blo kana
    cmp r12, #0x9b
    bhs kana
    sub r12, r12, r12, lsr #7   @ small letters: one less
    sub r12, r12, #0x3f         @ the ASCII code - 0x20
    ldrb r12, [r7, r12]
    bx lr
kana:
    mov r12, #13
    bx lr
short_trait:
    push {{r3, lr}}
    bl {TRAIT}
    ldrb r12, [r0, #6]          @ the trait's family
    cmp r12, #{LURE}
    moveq r12, #10
    cmp r12, #10
    addls r0, pc, #4            @ -> short_names; pc is two instructions on
    addls r0, r0, r12, lsl #2
    pop {{r3, pc}}
short_names:
{chr(10).join(f"    .word short_text + {i * 8}" for i in range(11))}
short_text:
{chr(10).join("    .byte " + ", ".join(map(str, name.encode("cp932").ljust(8, bytes(1)))) for name in SHORT_TRAITS)}
widths:
"""
# The game's sprintf pads "%-5S" (member and level lists of the report: name, then "Lv") with two-byte blanks to 10 bytes,
# so the next column moved with the letters of the name. It now pads to the same 65 px with pixel blanks.
PAD_FORMAT = [(0x02060298, 0xE59F16E0, 0xE1A01007),     # mov r1, r7: the text
              (0x0206029C, 0xE1A02006, 0xE0862004),     # add r2, r6, r4: the field's bytes
              (0x020602A0, 0xEBFFFEE9, 0xEB000000 | (RESIDENT + 32 - 0x020602A0 - 8) // 4 & 0xFFFFFF)]
# the item list cut the padded name at 18 bytes itself; PAD ends the string
LIST_CUT = [(0x020C2BDC, 0xE5CD501A, 0xE1A00000)]  # strb r5, [sp, #0x1a] -> nop


def branch(at, to):
    return 0xEA000000 | (to - at - 8) // 4 & 0xFFFFFF


# The member list is "%s            " (name, then the squad behind the portrait): 12 spaces of 7 px in the original, 4 px
# in the English font, which put the squad under the portrait. Seven blanks of 12 px (byte 0xBC) are the same 84 px,
# and 3 px more keep "Macsa's Squad" off the level in front of it (82 px at most: it ends inside the row).
SQUAD_COLUMN = [(0x020F058C + 4 * i, old, new) for i, (old, new) in enumerate(zip(
    struct.unpack("<4I", b"%s            \0\0"), struct.unpack("<4I", b"%s" + b"\xbc" * 7 + b"\xb3" + bytes(6))))]


def branch_link(at, to):
    return branch(at, to) | 0x01000000


# Mission list: mission at 8, squads at 78 and 162 (14 * 5 or 11, + 8); in the other rows columns at 8, 92 and 176.
# Dungeon names need 81 px and mission names 92 px: mission at 4, then 89 and 184, with squads at 100 and 184
# (14 * 6 or 12, + 16). That leaves 72 px for a squad, so this list shows the leader's name alone (leader_name).
# tools/gfx_en.py moves the upright lines of the row sprite to match.
def mission_row(mul_eq):
    """The four words that compute a squad's x, from the `moveq r1` on (the mul at mul_eq + 0xc stays)."""
    return [(mul_eq, 0x03A01005, 0x03A01006), (mul_eq + 4, 0x13A0100B, 0x13A0100C)]  # moveq/movne r1, #6/#12


MISSION_LIST = (mission_row(0x0207881C) + mission_row(0x020788B8)
                + [(at, 0xE2801008, 0xE2801010) for at in (0x0207882C, 0x020788C8)]          # add r1, r0, #16
                + [(at, 0xE3A01008, 0xE3A01004)                                              # mov r1, #4
                   for at in (0x020787F0, 0x02078894, 0x0207891C, 0x020789C0, 0x02078A60, 0x02078B10)]
                + [(at, 0xE3A0105C, 0xE3A01059) for at in (0x02078944, 0x020789D4, 0x02078A80, 0x02078B28)]  # #89
                + [(at, 0xE3A010B0, 0xE3A010B8) for at in (0x02078968, 0x020789F8, 0x02078AA8, 0x02078B50)]  # #184
                + [(at, old, branch_link(at, RESIDENT + 12)) for at, old in (
                    (0x0207880C, 0xEBFEF5F7), (0x020788B0, 0xEBFEF5CE), (0x0207895C, 0xEBFEF5A3),
                    (0x020789F0, 0xEBFEF57E), (0x02078AA0, 0xEBFEF552), (0x02078B48, 0xEBFEF528))])


# Mission menu, the lists of invasions ("%s %s" of dungeon and mission) and explorations (the two names joined without a
# blank by strcpy and strcat): "Flame Labyrinth Mana Source Hunt" is 177 px in a box of 150, so the rows are drawn TIGHT.
# The explorations use the invasions' format too. The mission buttons' text starts at 13 instead of 18 ("Explore").
ROW_FORMATS = (0x020F0E3C, 0x020F0E44, 0x020F0E4C, 0x020F0E54)
ROW_OLD, ROW_NEW = (struct.unpack("<2I", s) for s in (b"%s %s\0\0\0", bytes([TIGHT]) + b"%s %s\0\0"))
SPRINTF = 0x0201C7AC
MISSION_ROWS = ([(at + 4 * i, ROW_OLD[i], ROW_NEW[i]) for at in ROW_FORMATS for i in range(2)]
                + [(0x020D7CD8, 0xE3A01012, 0xE3A0100D)]    # mov r1, #13
                + [(0x020D81F0 + 4 * i, old, new) for i, (old, new) in enumerate((
                    (0xE28D000C, 0xE59F106C),               # ldr r1, [pc, #0x6c]: the exploration table 0x020f0ddc
                    (0xE1A01007, 0xE7912189),               # ldr r2, [r1, sb, lsl #3]
                    (0xEBFD118E, 0xE59F1068),               # ldr r1, [pc, #0x68]: the menu words 0x0209bddc
                    (0xE59F1060, 0xE7913102),               # ldr r3, [r1, r2, lsl #2]: the mission
                    (0xE28D000C, 0xE1A02007),               # mov r2, r7: the dungeon
                    (0xE7912189, 0xE51F1148),               # ldr r1, [pc, #-0x148]: 0x020f0e3c, the format
                    (0xE59F1058, 0xE28D000C),               # add r0, sp, #0xc
                    (0xE7911102, branch_link(0x020D820C, SPRINTF)),
                    (0xEBFD11CE, 0xE1A00000)))])            # nop


# The squad's mission box is 100 px wide: "%s %s\n" of dungeon and "Invasion"/"Exploration", then the mission. The mission
# says which of the two it is, so the first line is the dungeon alone.
MISSION_BOX = [(at + 4 * i, old, new) for at in (0x020F0FC8, 0x020F0FD0) for i, (old, new) in enumerate(zip(
    struct.unpack("<2I", b"%s %s\n\0\0"), struct.unpack("<2I", b"%s\n" + bytes(5))))]

# Status pages: a change of member wipes the numbers with rectangles that began at 48, 55, 183 and 56, over the end of
# "Discontent", "Knowledge", "Toughness" and "Leader Skill". They begin behind the labels now (62 or 190), and end where
# they did; so does the one of the gear page (48, now 52), which cut "Defense". tools/cut_labels.py finds such labels.
STATUS_WIPES = [(0x02068C1C, 0xE3A01030, 0xE3A0103E), (0x02068C28, 0xE1A03001, 0xE3A03022),    # x 62, width 34
                (0x02068C40, 0xE3A01037, 0xE3A0103E), (0x02068C48, 0xE3A03040, 0xE3A03039),    # x 62, width 57
                (0x02068C60, 0xE3A010B7, 0xE3A010BE), (0x02068C68, 0xE3A03040, 0xE3A03039),    # x 190, width 57
                (0x02069AC0, 0xE3A01038, 0xE3A0103E),                                          # x 62
                (0x020693FC, 0xE3A01030, 0xE3A01034), (0x02069408, 0xE1A03001, 0xE3A0302C)]    # x 52, width 44
# The right column's labels (Defense, Toughness, Spirit, Agility) start 4 px further left: "Toughness" touched "108".
STATUS_WIPES += [(at, 0xE3A01088, 0xE3A01084) for at in (0x02068CDC, 0x02068D0C, 0x02068D3C, 0x02068D6C)]
# The party panel (82 px) and the members list (95 px): "MWMWMWMW's Squad" is 105 px, so a wide name stands alone.
FIT_SQUAD = [(at, branch_link(at, SQUAD_NAME), branch_link(at, RESIDENT + 20)) for at in (0x020DC560, 0x020BA9CC)]
# Buttons with a key icon ("(A) Confirm"): the plate was chosen by the label's bytes (4, 6, 8, more), which left short English
# labels at the left end of a wide plate. button_plate measures the label and centres it.
BUTTONS = [(at, branch_link(at, PLATE_BY_BYTES), branch_link(at, RESIDENT + 28)) for at in (0x0204E4D4, 0x0204E5A4)]
# Repair list, "Empty" (its only text): x was (5 - bytes / 2) * 16. The bar is 8-248, the word 31 px, its canvas begins at 80.
EMPTY_LIST = [(0x020D6248, 0xE1A02202, 0xE3A02021)]     # lsl r2, r2, #4 -> mov r2, #33
# Status page: the original's own ASCII label "cost", with a capital like its neighbours.
COST_LABEL = [(0x0209B808, *struct.unpack("<2I", b"costCost"))]
# Message boxes: a page is wiped 220 px wide, but the box holds 224 (its canvas is 232 wide, the text starts at 8) and
# about 170 English lines use the last pixels, which stayed on the next page.
# The name plate is wiped from the lines' x - 8, which a shout moved too (SHOUT_LINE): plate_x wipes from its real edge.
MESSAGE_WIPE = [(0x0204A8D0, 0xE3A030DC, 0xE3A030E0),
                (0x0204A8F4, 0xE2411008, branch_link(0x0204A8F4, RESIDENT + 48))]     # sub r1, r1, #8; lr is saved
# The first line of a spiky shout box (window kind 2) starts on its border, where a Japanese quote mark has blank pixels:
# message_line starts it SHOUT_IN px further in. The name plate is drawn at that x - 8: message_name moves it back first.
SHOUT_LINE = [(0x020CC2D0, branch_link(0x020CC2D0, MESSAGE_LINE), branch_link(0x020CC2D0, RESIDENT + 36)),
              (0x020CC4B4, branch_link(0x020CC4B4, MESSAGE_NAME), branch_link(0x020CC4B4, RESIDENT + 44))]
# A page with fewer English lines than Japanese ones leaves its last strings empty (tools/insert.py, split_page), and the
# getter of a script's strings (0x020496fc) returns 0 for an empty one. The script's line command added that to the page
# with strcat, which read address 0: nothing lies there, so a console stops with a data abort (issue #1, the prologue's
# fifth page). DeSmuME reads zeros and plays on; melonDS stops too (tools/debug/melon.py). add_line adds nothing.
EMPTY_LINE = [(0x020CC17C, branch_link(0x020CC17C, STRCAT), branch_link(0x020CC17C, RESIDENT + 52))]
SQUAD_TRAITS = [(0x020DC670, branch_link(0x020DC670, TRAIT), branch_link(0x020DC670, RESIDENT + 40))]
# Bestiary: a description is wiped 210 px (lines 1-2) and 200 px wide, from 8; English lines have up to 239. The
# column of resistances at 192 is wiped 32 px wide; "Vulnerable" has 53.
BESTIARY_WIPES = [(0x02053AA0, 0xE3A03020, 0xE3A03040),
                  (0x02053CD8, 0xE3A030D2, 0xE3A030F8), (0x02053DE0, 0xE3A030C8, 0xE3A030F8)]

# Bestiary, items owned: three names in stack buffers 16 bytes apart, so "Heavy Clod of Dirt" ran into the next one. Now
# 32 apart: the frame grows by 0x30, and the gear name and record behind the buffers move up as much.
BESTIARY_ITEMS = [(at, word | old, word | new) for old, new, words in (
    (0x64, 0x94, ((0x02053E68, 0xE24DD000), (0x02053E80, 0x028DD000), (0x02054074, 0x028DD000), (0x02054090, 0xE28DD000),
                  (0x020540F0, 0x028DD000), (0x02054110, 0xE28DD000))),                  # sub/add sp
    (0x50, 0x80, ((0x02053E88, 0xE28D0000),)), (0x34, 0x64, ((0x02053EE0, 0xE28D4000),)),  # record, gear name
    (0x10, 0x20, ((0x02054010, 0xE2888000),)),                                            # next name
    (0x14, 0x24, ((0x02054044, 0xE28D0000), (0x02054054, 0xE28D3000), (0x020540BC, 0xE28D0000))),
    (0x24, 0x44, ((0x02054068, 0xE28D0000), (0x0205407C, 0xE28D3000), (0x020540E4, 0xE28D0000)))) for at, word in words]

# Daily report, building rows: three digits go behind the 6-letter label (tools/insert.py, REPORT_TEMPLATE).
REPORT_DIGITS = [(0x020B9AE8, 0xE2800004, 0xE2800006)]  # add r0, r0, #4 -> #6


def call_fix(at, first_words, buffer, px, after):
    """Five words over the head of an inline padding loop: FIX(buffer, NAME_FIELD, px), then on past the loop. `buffer`
    is the instruction that sets r0."""
    new = [buffer, 0xE3A01000 | NAME_FIELD, 0xE3A02000 | px, branch_link(at + 12, RESIDENT + 4), branch(at + 16, after)]
    return [(at + 4 * i, old, word) for i, (old, word) in enumerate(zip(first_words, new))]


# The item lists' rows: name, then count and/or price at fixed bytes of a 64-byte record. The name field grows to
# NAME_FIELD bytes; the columns stand at the old pixel widths (c988 169, ca00 195), ca68's at 160 instead of 143.
def moved(sites, old, new=NAME_FIELD):
    """Words whose low byte is a column's byte offset `old` (+ a few), moved with the column to `new`."""
    return [(at, word, word - old + new) for at, word in sites]


ITEM_COLUMNS = (
    moved([(0x0206C998, 0xE350001A), (0x0206C9CC, 0xE284001A), (0x0206C9E0, 0xE5C40020), (0x0206C9E8, 0xE5C40021),
           (0x0206C9F0, 0xE5C40022), (0x0206CB00, 0xE280001A), (0x0206CB18, 0xE5C0101A)], 0x1A)
    + moved([(0x0206CA10, 0xE350001E), (0x0206CA44, 0xE284001E), (0x0206CA58, 0xE5C40021)], 0x1E)
    + moved([(0x0206CA7C, 0xE3500016), (0x0206CAB0, 0xE2860016), (0x0206CAC8, 0xE286001A), (0x0206CAD0, 0xE5C63019),
             (0x0206CADC, 0xE5C60020), (0x0206CAE4, 0xE5C60021), (0x0206CAEC, 0xE5C60022)], 0x16))

# Padded labels and names that the caller cut at the old byte width; PAD ends the string. The building list's names
# ("Laboratory") also get a 10-byte column. PAD writes up to MIN_CUT + 1 bytes there, more than the 8 in front of the
# list row at sp+0xc: the frame grows by 16 bytes and the name goes on top.
PAD_CUTS = ([(at, old, 0xE1A00000) for at, old in (
    (0x020D7EC8, 0xE5CD000A), (0x020B90A8, 0xE5CD100E), (0x020B90C8, 0xE5CD000E), (0x020B90F4, 0xE5CD000E),
    (0x020B9120, 0xE5CD000E), (0x020B914C, 0xE5CD000E), (0x020BA988, 0xE5CD002A), (0x020C3E44, 0xE5CD0016))]
    + [(0x020D7EBC, 0xE3A02006, 0xE3A0200A),
       (0x020D7E5C, 0xE24DD058, 0xE24DD068),     # sub sp, sp, #0x68
       (0x020D7E7C, 0x028DD058, 0x028DD068),
       (0x020D7E94, 0xE28D5004, 0xE28D5058),     # add r5, sp, #0x58: the name's buffer
       (0x020D7F24, 0xE28DD058, 0xE28DD068)])

# The equip list formats the whole item name (up to NAME_FIELD bytes) at sp+0x20, 32 bytes under the saved registers:
# use the whole 64-byte frame.
EQUIP_NAME = [(at, 0xE28D1020, 0xE28D1000) for at in (0x020B6EA0, 0x020B6EAC)]   # add r1, sp, #0

# Status page while choosing gear, "110 > 110": two centred strings, "   　%3d" and "%3d　   ", whose three spaces are as wide
# as three digits in the original (21 px). English spaces are 4 px: six for the right number. The left one keeps its three
# and so stands 4 px further from its label: "Toughness" ends where three digits begin. (The wide blanks, bytes 0xB0-0xBC,
# won't do: the game's centring counts them as 0 px.)
COMPARE = [(0x0209B710 + 4 * i, old, new) for i, (old, new) in enumerate(zip(
    struct.unpack("<3I", b"   \x81\x40%3d\0\0\0\0"), struct.unpack("<3I", b"      \x81\x40%3d\0")))]
# The worn gear is written from x 88 (128 - 40) in a cell of 68-248: "Unbowed Fangbeast Greatshield" is 162 px. From 84.
WORN_GEAR = [(0x020B625C, 0xE3E01027, 0xE3E0102B), (0x020B6264, 0xE2812022, 0xE2812026)]  # mvn r1, #43; add r2, r1, #38
# With "+5" behind it that name is 174 px and left its end on the pages after it: the six rows (64-byte buffer) go TIGHT.
WORN_GEAR += [(at, branch_link(at, GEAR_NAME), branch_link(at, RESIDENT + 24))
              for at in (0x020B6D18, 0x020B6D4C, 0x020B6D80, 0x020B6DB4, 0x020B6DE8, 0x020B6E1C)]
# The last screen: "Fin." ends at the screen's edge (right-aligned, narrower letters), 4 px further left; the original
# misspells the studio in "2009 AQUIRE" (D18). RIDEON stands under ACQUIRE: 28 px of blanks (two of 12 and a space).
END_SCREEN = [(0x020ED8C8, 0xE3A02080, 0xE3A0207C)]                           # mov r2, #0x80: its right end
END_SCREEN += [(0x020F1C10 + 4 * i, old, new) for i, (old, new) in enumerate(zip(
    struct.unpack("<6I", b"2009 AQUIRE\n     RIDEON\0"),
    struct.unpack("<6I", b"2009 ACQUIRE\n\xBC\xBC RIDEON\0\0")))]

MOV_R0_R4, MOV_R0_R6, ADD_R0_R4_12 =0xE1A00004, 0xE1A00006, 0xE284000C
LOOP_R4 = (0xE59F2050, 0xE59F1050, 0xE1D230D0, 0xE084C000, 0xE7C43000)
PATCHES = {  # module (overlay number): [(address, old word, new word)]
    "arm9": UNALIGNED_CODES + MISSION_LIST + ITEM_COLUMNS + STATUS_WIPES + BESTIARY_WIPES + BESTIARY_ITEMS + MESSAGE_WIPE +COST_LABEL + BUTTONS
    + COMPARE + PAD_FORMAT
    + [(0x0206E39C, 0xEB00069A, branch_link(0x0206E39C, RESIDENT + 16)),            # the one call of DRAW_TEXT
       (PAD_FUNC, 0xE92D4010, branch(PAD_FUNC, RESIDENT)),
       (0x020341FC, 0x059F1028, branch(0x020341FC, RESIDENT + 8))]           # the hero's setter: set_name
    + call_fix(0x0206C9A0, LOOP_R4, MOV_R0_R4, 169, 0x0206C9C8)
    + call_fix(0x0206CA18, (0xE59F2040, 0xE59F1040, 0xE1D230D0, 0xE084C000, 0xE7C43000), MOV_R0_R4, 195, 0x0206CA40)
    + call_fix(0x0206CA84, (0xE59F2068, 0xE59F1068, 0xE1D230D0, 0xE086C000, 0xE7C63000), MOV_R0_R6, 160, 0x0206CAAC),
    5: REPORT_DIGITS,
    6: END_SCREEN + SHOUT_LINE + EMPTY_LINE + SQUAD_TRAITS + EMPTY_LIST + FIT_SQUAD + WORN_GEAR + MISSION_ROWS + MISSION_BOX + NAME_ENTRY + RECRUIT_NAME + NAME_IN_USE + LIST_CUT + SQUAD_COLUMN + PAD_CUTS + EQUIP_NAME
    + moved([(0x020B6EFC, 0xE350001C)], 0x1C)
    + call_fix(0x020B6F04, (0xE59F2048, 0xE59F1048, 0xE1D230D0, 0xE084C000, 0xE2800002), ADD_R0_R4_12, 182, 0x020B6F2C),
}


def assemble(code, at):
    """ARM code at `at`. Keystone now and then raises on code it takes on the next call ("invalid operand", "missing CPU
    feature"), so an error gets two more tries with a new assembler."""
    for attempt in range(3):
        try:
            return bytes(keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM).asm(code, at)[0])
        except keystone.KsError:
            if attempt == 2:
                raise


def resident(font):
    """The code the patches jump to, with the advance of every one-byte glyph (ASCII, half-width kana: the blanks and
    ligatures) of the English font (nftr.Font) behind it."""
    code = assemble(PAD, RESIDENT)
    widths = bytes(font.widths(font.cmap[c])[2] if c in font.cmap else 0 for c in range(0x20, 0xE0))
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
