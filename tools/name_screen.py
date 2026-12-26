"""The name entry screen's data for English names (the code side is tools/engine.py, NAME_ENTRY).

- The Latin keyboard (NameEntryData/006) comes up first: it changes places with the hiragana one (004), and so do the
  two tab labels (the pointers to them in overlay 6, both sets). Its symbol keys become blanks: a symbol takes two bytes
  of the stored name and cuts a long name short.
- The wall tiles behind the name have room for 5 letters: the two screen maps (002, 003) get 8 cells, at tiles 8-23.
- The box of the page labels is 32 px wide, "Katakana" 47: it gets two tiles more."""
import struct

import insert
import leafcache

FILE = "NameEntryData.fbec"
LEAF = FILE + "~11/"
KANA, LATIN = LEAF + "004", LEAF + "006"
MAPS = (LEAF + "002", LEAF + "003")
BLANK = b"\x81\x40"          # the full-width space, the keyboard's own blank key
ROWS, FIRST_CELL, OLD_FIRST, CELLS = (1, 2), 8, 11, 8
TAB_ROWS, TAB_END = range(4, 11), 29     # the box of the page labels: its right edge is in column 29, moved to 31
TAB_POINTERS = ((0x38C1C, 0x38C24), (0x395B0, 0x395B8))  # overlay 6 file offsets: first and third tab label
# the labels they point at, "かな" and "英数"; the build may have moved a longer English one to the resident block
TAB_LABELS = ((0x020F15C4, 0x020F15D4), (0x020F15E8, 0x020F15F8))


def latin_page(old):
    """The page's string pool (from the key "Ａ" on, one two-byte string per key) with the symbols blanked."""
    at = old.index("Ａ\0".encode("cp932"))
    pool = old[at:].split(b"\0")
    return old[:at] + b"\0".join(BLANK if s[:1] == b"\x81" else s for s in pool)


def widen(old):
    """The screen map with the cell of columns 11-12 repeated over columns 8-23, and the tab box two tiles wider."""
    data = bytearray(old)
    for row in ROWS:
        cell = struct.unpack_from("<2H", data, (row * 32 + OLD_FIRST) * 2)
        for k in range(CELLS):
            struct.pack_into("<2H", data, (row * 32 + FIRST_CELL + 2 * k) * 2, *cell)
    for row in TAB_ROWS:
        end = struct.unpack_from("<3H", data, (row * 32 + TAB_END - 2) * 2)
        struct.pack_into("<3H", data, (row * 32 + TAB_END) * 2, *end)
    return bytes(data)


def swap_tabs(rom):
    overlay = rom.loadArm9Overlays([6])[6]
    data = bytearray(rom.files[overlay.fileID])
    for (a, b), labels in zip(TAB_POINTERS, TAB_LABELS):
        for at, label in zip((a, b), labels):
            found = struct.unpack_from("<I", data, at)[0]
            if found != label and found < insert.ARENA_LO:
                raise ValueError(f"name_screen.py: overlay 6 + {at:#x} holds {found:#010x}, expected {label:#010x}")
        data[a:a + 4], data[b:b + 4] = data[b:b + 4], data[a:a + 4]
    rom.files[overlay.fileID] = bytes(data)


def apply(rom):
    """Change the file and the labels in the ndspy ROM."""
    swap_tabs(rom)
    original = dict(leafcache.leaves(FILE))
    new = {KANA: lambda old: latin_page(original[LATIN]), LATIN: lambda old: original[KANA]}
    new |= {path: widen for path in MAPS}
    rom.setFileByName(FILE, insert.rebuild(FILE, rom.getFileByName(FILE), new))
    if new:  # rebuild takes out what it wrote
        raise ValueError(f"name_screen.py: no such leaves: {', '.join(new)}")
