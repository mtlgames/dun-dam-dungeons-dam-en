import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import fbe  # noqa: E402


def test_tokens_keep_codes_that_hold_zero_bytes():
    raw = "「".encode("cp932") + b"\xff\x00\x04\x00" + "！".encode("cp932") + bytes(8)
    assert fbe.tokens(raw) == ["「", b"\xff\x00\x04\x00", "！"]
    assert fbe.text_of(raw) == raw[:-8]


def test_rle_and_lz11_streams():
    assert fbe.decompress(bytes([0x30, 8, 0, 0, 0x85, 0x41])) == (b"A" * 8, 0x30)
    assert fbe.decompress(bytes([0x11, 8, 0, 0, 0x40, 0x41, 0x60, 0x00])) == (b"A" * 8, 0x11)


def test_walk_opens_nested_archives():
    def pack(*parts):
        head = b"FBE\x10" + bytes(8) + len(parts).to_bytes(4, "little")
        off, table, body = 16 + 8 * len(parts), b"", b""
        for p in parts:
            table += off.to_bytes(4, "little") + len(p).to_bytes(4, "little")
            off += len(p)
            body += p
        return head + table + body

    assert list(fbe.walk("a", pack(b"one", pack(b"two")))) == [("a/000", b"one"), ("a/001/000", b"two")]
