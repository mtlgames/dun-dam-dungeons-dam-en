"""The title the console's menu shows (NDS banner): the English name in all six language slots."""
from ndspy import _common

TITLE = "Dun-Dam\nDungeons & Dam\nACQUIRE"
SLOTS = 0x240, 6, 0x100     # first title, how many (Japanese to Spanish), bytes each
CHECKED = 0x20, 0x840       # what the version 1 checksum at +2 covers


def apply(rom):
    banner = bytearray(rom.iconBanner)
    if banner[:2] != b"\x01\x00":
        raise ValueError(f"banner version {bytes(banner[:2])}: only version 1 is handled")
    first, count, size = SLOTS
    title = TITLE.encode("utf-16le").ljust(size, b"\0")
    for slot in range(count):
        banner[first + slot * size:first + (slot + 1) * size] = title
    banner[2:4] = _common.crc16(banner[CHECKED[0]:CHECKED[1]]).to_bytes(2, "little")
    rom.iconBanner = bytes(banner)
