import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import fbe  # noqa: E402


def test_tokens_keep_codes_that_hold_zero_bytes():
    raw = "「".encode("cp932") + b"\xff\x00\x04\x00" + "！".encode("cp932") + bytes(8)
    assert fbe.tokens(raw) == ["「", b"\xff\x00\x04\x00", "！"]
    assert fbe.text_of(raw) == raw[:-8]


def test_rle_and_lz11_streams():
    assert fbe.decompress(bytes([0x30, 8, 0, 0, 0x85, 0x41])) == (b"A" * 8, 0x30)
    assert fbe.decompress(bytes([0x11, 8, 0, 0, 0x40, 0x41, 0x60, 0x00])) == (b"A" * 8, 0x11)


@pytest.mark.parametrize("kind", [0x11, 0x24, 0x30])
@pytest.mark.parametrize("payload", [
    b"A",
    b"A" * 16,
    b"A" * 300,
    bytes(range(256)),
    b"FBE\x10" + b"\x00" * 40 + b"\xcc" * 64 + b"hello world! " * 30,
])
def test_compression_roundtrips(kind, payload):
    comp = fbe.compress(payload, kind)
    assert comp[0] == kind
    assert fbe.decompress(comp) == (payload, kind)


def test_pack_fbe_alignments():
    items = [b"a", b"bcdef", b""]
    for align in (4, 16):
        arc = fbe.pack_fbe(items, align)
        assert arc[:4] == fbe.FBE_MAGIC
        assert fbe.unpack_fbe(arc) == (align, items)
        assert all(off % align == 0 for off, _ in fbe.entries(arc))


def test_walk_opens_nested_archives():
    arc = fbe.pack_fbe([b"one", fbe.pack_fbe([b"two"], align=4)], align=4)
    assert list(fbe.walk("a", arc)) == [("a/000", b"one"), ("a/001/000", b"two")]
    assert fbe.pack(fbe.unpack(arc)) == arc
