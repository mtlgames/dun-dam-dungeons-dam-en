import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools" / "debug"))
import save  # noqa: E402


def blank():
    data = bytearray(0x2000)
    data[:4], data[0x20:0x24] = b"DDSH", b"RCWB"
    struct.pack_into("<I", data, save.SUM_AT, save.checksum(data))
    return bytes(data)


def test_edit_writes_fields_and_checksum():
    out = save.edit(blank(), money=1234, name="ＷＷ")
    assert struct.unpack_from("<I", out, save.MONEY)[0] == 1234
    assert struct.unpack_from("<8H", out, save.NAME) == (0x8276, 0x8276, 1, 1, 1, 1, 1, 1)
    assert struct.unpack_from("<I", out, save.SUM_AT)[0] == save.checksum(out)


def test_edit_refuses_a_bad_checksum():
    with pytest.raises(ValueError):
        save.edit(blank()[:0x40] + b"\x01" + blank()[0x41:], money=1)
