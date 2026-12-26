"""The English sprites go back into the tile leaves and show exactly gfx/en/ (tools/gfx_en.py)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402
import gfx_en  # noqa: E402
import leafcache  # noqa: E402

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
        shown, want = gfx_en.cell_images(key, new), gfx_en.images(key)
        for cell, before in enumerate(gfx_en.originals(key)):
            expect = want.get(cell, before)
            if expect is None:
                assert shown[cell] is None
                continue
            assert shown[cell].tobytes() == expect.tobytes(), f"{key}:{cell}"
        assert all(want[c].tobytes() != gfx_en.originals(key)[c].tobytes() for c in want), key


def test_the_mission_list_lines_move():
    old = dict(leafcache.leaves(gfx_en.MISSION_ROW.split("/")[0]))[gfx_en.MISSION_ROW]
    new = gfx_en.move_lines(old)
    changed = sum(a != b for a, b in zip(old, new))
    assert changed == 2 * 15 * len(gfx_en.MISSION_LINES)
    assert sorted(new) == sorted(old)  # pixels only change places
    with pytest.raises(ValueError):
        gfx_en.move_lines(new)  # the lines are no longer where they were


def test_the_a_sprite_moves_in_three_frames():
    old = dict(leafcache.leaves(gfx_en.KEY_CELLS[0].split("/")[0]))
    for path in gfx_en.KEY_CELLS:
        new = gfx_en.move_key(old[path])
        assert [b - a for a, b in zip(old[path], new) if a != b] == [gfx_en.KEY_RIGHT] * 3, path


def test_title_buttons_have_no_japanese_pixels_left():
    """The lettering objects alone: a leftover pixel with the plate's index is hidden in a flattened cell, not in the game."""
    ncer, old, path = leaf(gfx_en.LAYERED)
    new = gfx_en.leaves()[path](old)
    shift, table = gfx.cells(ncer)
    cells = [cell for key, cell, *_ in gfx_en.rows() if key == gfx_en.LAYERED]
    assert len(cells) == 21
    for cell in cells:
        letters = gfx.draw_cell(table[cell][:4], shift, new)
        assert {v for _, v in letters.getcolors()} == {0, 1, 9}, cell  # outline and face
        # in the first state of the short words the fourth object has the plate's palette row: no lettering there
        if any(o[4] in (6, 30, 38, 46, 70) for o in table[cell][:4]):
            assert letters.crop((96, 0, 128, 16)).getbbox() is None, cell
