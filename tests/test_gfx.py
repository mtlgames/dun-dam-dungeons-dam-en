"""The English sprites go back into the tile leaves and show exactly gfx/en/ (tools/gfx_en.py)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402
import gfx_en  # noqa: E402

pytestmark = pytest.mark.skipif(not gfx.ROM.exists(), reason="needs the ROM")


def sets():
    return list(dict.fromkeys(row[0] for row in gfx_en.rows()))


def leaf(key):
    name, ncer, tiles = gfx_en.split(key)
    return gfx_en.files(name)[ncer], gfx_en.files(name)[tiles], tiles


def test_every_row_has_an_image():
    missing = [f"{key}:{cell}" for key, cell, *_ in gfx_en.rows() if not gfx_en.png(key, cell).exists()]
    assert not missing
    assert len({(key, cell) for key, cell, *_ in gfx_en.rows()}) == len(gfx_en.rows())


def test_original_images_give_original_tiles():
    for key in sets():
        _, old, _ = leaf(key)
        cells = {cell: gfx_en.originals(key)[cell] for k, cell, *_ in gfx_en.rows() if k == key}
        assert gfx_en.write(key, cells, old) == old, key


def test_english_tiles_show_the_english_images():
    made = gfx_en.leaves()
    assert len(made) == len(sets())
    for key in sets():
        ncer, old, path = leaf(key)
        new = made[path](old)
        assert len(new) == len(old), key
        shown, want = gfx.cell_images(ncer, new), gfx_en.images(key)
        for cell, before in enumerate(gfx_en.originals(key)):
            expect = want.get(cell, before)
            if expect is None:
                assert shown[cell] is None
                continue
            assert shown[cell].tobytes() == expect.tobytes(), f"{key}:{cell}"
        assert all(want[c].tobytes() != gfx_en.originals(key)[c].tobytes() for c in want), key
