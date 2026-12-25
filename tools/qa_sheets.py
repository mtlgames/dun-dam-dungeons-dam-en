"""Contact sheets for the visual review (qa_gate.py, vqa.py) from the dialogue tour and the menu tours.

    python -X utf8 tools/qa_sheets.py [--tour work/qa/tour] [--menus work/qa/menus] [--menus-jp work/qa/menus_jp]
                                      [--out work/qa/sheets] [--out-jp work/qa/sheets_jp]

OUT/dialogue_PACK_NNN_sheet_K.png: message pages as text boxes at double size, each under its script and page (a page
of a choice shows the window on the lower screen too). OUT/menu_NAME_sheet_K.png: the menu tour's sheets; OUT-JP holds
the original's sheet of the same name. A sheet whose picture did not change keeps its file. Sheets of scripts or routes
that are gone are deleted."""
import argparse
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BOX = 0, 104, 256, 192          # name plate and message box, upper screen
WHOLE = 0, 0, 256, 192          # narration: text anywhere on the upper screen
LOWER = 0, 192, 256, 384        # the choice window
ZOOM, COLUMNS, LABEL = 2, 2, 14
HEIGHT = 1900                   # px: a sheet is not taller (readers shrink larger images)
MARGIN = 6


def number(name):
    return int(name.rsplit("_", 1)[1])


def tiles(folder):
    """[(label, picture)] of one toured script."""
    log = (folder / "log.txt").read_text(encoding="utf-8", errors="replace")
    out, choice = [], False
    narration = {int(n) for n in re.findall(r"^NOMARK \S+ page (\d+)", log, re.M)}
    for kind, value in re.findall(r"^(ROW|PAGE) (\S+)", log, re.M):
        if kind == "ROW":
            choice = choice or value == "CHOICE"
            continue
        shot, page = Image.open(folder / value).convert("RGB"), int(value[1:5])
        label = f"{folder.name} {value[:5]}"
        if page in narration:
            out.append((label, shot.crop(WHOLE)))
        else:
            out.append((label, shot.crop(BOX)))
            if choice:
                out.append((label + " choice", shot.crop(LOWER)))
        choice = False
    return out


def draw(rows):
    """One sheet: rows of COLUMNS tiles, zoomed, a label over each."""
    w = COLUMNS * (256 * ZOOM + MARGIN) - MARGIN
    h = sum(max(p.height for _, p in row) * ZOOM + LABEL + MARGIN for row in rows)
    sheet, y = Image.new("RGB", (w, h), (72, 0, 64)), 0
    pen = ImageDraw.Draw(sheet)
    for row in rows:
        for i, (label, picture) in enumerate(row):
            x = i * (256 * ZOOM + MARGIN)
            pen.text((x + 2, y + 1), label, fill=(255, 255, 0))
            sheet.paste(picture.resize((picture.width * ZOOM, picture.height * ZOOM), Image.NEAREST), (x, y + LABEL))
        y += max(p.height for _, p in row) * ZOOM + LABEL + MARGIN
    return sheet


def pages(all_tiles):
    """Rows of tiles, cut into sheets of at most HEIGHT."""
    rows = [all_tiles[i:i + COLUMNS] for i in range(0, len(all_tiles), COLUMNS)]
    out, used = [[]], 0
    for row in rows:
        h = max(p.height for _, p in row) * ZOOM + LABEL + MARGIN
        if out[-1] and used + h > HEIGHT:
            out.append([])
            used = 0
        out[-1].append(row)
        used += h
    return [s for s in out if s]


def save(sheet, path, written):
    written.add(path.name)
    data = io.BytesIO()
    sheet.save(data, "PNG")
    if not path.is_file() or path.read_bytes() != data.getvalue():
        path.write_bytes(data.getvalue())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tour", type=Path, default=Path("work/qa/tour"))
    ap.add_argument("--menus", type=Path, default=Path("work/qa/menus"))
    ap.add_argument("--menus-jp", type=Path, default=Path("work/qa/menus_jp"))
    ap.add_argument("--out", type=Path, default=Path("work/qa/sheets"))
    ap.add_argument("--out-jp", type=Path, default=Path("work/qa/sheets_jp"))
    a = ap.parse_args()
    for folder in (a.out, a.out_jp):
        folder.mkdir(parents=True, exist_ok=True)
    written, twins = set(), set()
    # short scripts share a sheet: a group starts with one script and takes the next ones until it is full
    for pack in ("event", "chara", "shop"):
        group, first = [], None
        folders = sorted((p for p in a.tour.glob(f"{pack}_*") if (p / "done").is_file()), key=lambda p: number(p.name))
        for i, folder in enumerate(folders):
            first = first or folder.name
            group += tiles(folder)
            full = len(pages(group)) > 1 or len(group) >= 16
            if full or i == len(folders) - 1:
                for k, rows in enumerate(pages(group), 1):
                    save(draw(rows), a.out / f"dialogue_{pack}_{number(first):03d}_sheet_{k}.png", written)
                group, first = [], None
    for source, out, names in ((a.menus, a.out, written), (a.menus_jp, a.out_jp, twins)):
        for path in sorted(source.glob("*/sheet_*.png")):
            if path.parent.name[0] != "_":
                save(Image.open(path), out / f"menu_{path.parent.name}_{path.name}", names)
    for folder, names in ((a.out, written), (a.out_jp, twins)):
        for old in folder.glob("*_sheet_*.png"):
            if old.name not in names:
                old.unlink()
    print(f"qa_sheets.py: {len(written)} sheets in {a.out}, {len(twins)} of the original in {a.out_jp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
