"""Identity build: unpacking and repacking NitroFS, every FBE archive, and every compressed stream with no edits
gives the original ROM image back byte-for-byte."""
import collections
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import fbe  # noqa: E402
import ndsrom  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="needs the original ROM in rom/")


def _count(node, counts):
    tag = node[0]
    if tag == "fbe":
        counts["fbe"] += 1
        for child in node[2]:
            _count(child, counts)
    elif tag == "comp":
        counts[f"comp_{node[1]:02x}"] += 1
        _count(node[2], counts)


def test_container_identity():
    orig = build.ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    counts = collections.Counter()
    for i, name in enumerate(rom.filenames.files):
        if name.endswith((".mods", ".sdat", ".NFTR")):
            continue
        fid = rom.filenames.firstID + i
        raw = rom.files[fid]
        tree = fbe.unpack(raw)
        _count(tree, counts)
        repacked = fbe.pack(tree)
        assert repacked == raw, f"{name} did not repack byte-identically"
        rom.files[fid] = repacked
    assert counts["fbe"] == 6455
    assert counts["comp_11"] == 825
    assert counts["comp_24"] == 2
    assert counts["comp_30"] == 23
    assert ndsrom.save(rom, orig) == orig
    assert build.build(orig) == orig
