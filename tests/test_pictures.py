"""The tutorial pictures go back into TownBg.fbe and show gfx/pictures/ over the original (tools/pictures.py)."""
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402
import pictures  # noqa: E402

pytestmark = pytest.mark.skipif(not gfx.ROM.exists(), reason="needs the ROM")


def test_every_listed_picture_is_drawn():
    assert set(pictures.patches()) == {int(row[0]) for row in pictures.rows()}


def test_an_empty_patch_changes_nothing():
    empty = Image.new("RGBA", (pictures.W, pictures.H))
    for number in (135, 142, 188):
        screen, tiles, palette = pictures.files()[number][:3]
        assert pictures.write(number, empty, screen, tiles, palette)[:2] == (screen, tiles), number


@pytest.mark.parametrize("number", sorted(pictures.patches()))
def test_the_tiles_show_the_patch_and_nothing_else_moves(number):
    patch = Image.open(pictures.patches()[number]).convert("RGBA")
    screen, tiles, palette = pictures.files()[number][:3]
    new_screen, new_tiles, worst = pictures.write(number, patch, screen, tiles, palette)
    assert (len(new_screen), len(new_tiles)) == (len(screen), len(tiles))
    before, shown = pictures.original(number), pictures.render(new_screen, new_tiles, palette)
    assert shown.tobytes() != before.tobytes()
    assert worst < 100      # the palette is the picture's own: a colour that isn't there takes the nearest one
    changed = patch.getchannel("A")
    if len(tiles) == pictures.UPPER:
        for x in range(pictures.W):
            for y in range(pictures.H):
                if not changed.getpixel((x, y)):
                    assert shown.getpixel((x, y)) == before.getpixel((x, y)), (x, y)
