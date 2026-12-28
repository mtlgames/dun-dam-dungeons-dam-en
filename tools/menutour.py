"""Menu tour: the routes of tools/debug/menus.tsv on one ROM, one shot per key press.

    python -X utf8 tools/menutour.py [NAME ...] [--rom build/dun-dam_en.nds] [--out work/qa/menus] [--jobs 4]
    python -X utf8 tools/menutour.py --rom "rom/Dun-Dam - Dungeons & Dam.nds" --out work/qa/menus_jp     the twins

Each start scene is a cold boot with a full depot, money and books (warp.lua, RICH=1), saved in OUT/_states and made
anew for each ROM. OUT/NAME/ holds log.txt with every string drawn (tools/debug/drawlog.lua), one shot per step
(s00.png is the start; NAME.steps lists the keys) and sheet.png with the shots that differ from the one before. A route
already run on this ROM is skipped. Exit 0 when every scene was reached and every route ran to its end."""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import batches  # noqa: E402
import explore  # noqa: E402
import insert  # noqa: E402
import textcodec  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(SKILL + "/scripts")
import pool  # noqa: E402

MENUS, SCENES = ROOT / "tools/debug/menus.tsv", ROOT / "tools/debug/scenes.tsv"
ORIGINAL = "Dun-Dam - Dungeons & Dam.nds"
# start scenes "late:SCENE": every building, mission and event unlocked; "full:SCENE": also full gear lists, the widest
# names and the most money (warp.lua, PROGRESS and STRESS)
KINDS = {"": [], "late": ["PROGRESS=1", "TOWN_PRESSES=0"], "full": ["PROGRESS=1", "TOWN_PRESSES=0", "STRESS=1"],
         "plus5": ["PROGRESS=1", "TOWN_PRESSES=0", "STRESS=5"]}      # gear at +5, a level lists of worn gear show
# routes whose forced rows or loot make the original read through null pointers too, at the same places (compared 2026-12-28)
MADE_UP = {"report_loot", "report_loot31", "sweep_charms", "sweep_feet", "sweep_tools2"}
WAIT, HOLD = 40, 8
COLUMNS, TILES = 4, 12     # a sheet: whole frames at full size, 1030 px wide
EMU = [sys.executable, "-X", "utf8", SKILL + "/scripts/emu.py"]


def table(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]


def state(folder, scene):
    """The savestate of a start scene (KINDS)."""
    kind, _, name = scene.rpartition(":")
    return folder / kind / f"{name}.dst"


def states(rom, stamp, folder, scenes, jobs):
    """Every start scene as folder/SCENE.dst; the names that could not be reached."""
    if not pool.current(folder / "rom", stamp):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        pool.mark(folder / "rom", stamp)
    rows = {r[0]: r for r in table(SCENES)}
    for kind, extra in KINDS.items():
        some = [s for s in scenes if s.rpartition(":")[0] == kind and not state(folder, s).is_file()]
        if not some:
            continue
        out = folder / kind
        out.mkdir(exist_ok=True)
        listing = out / "scenes.tsv"
        listing.write_text("".join("\t".join(rows[s.rpartition(":")[2]]) + "\n" for s in some), encoding="utf-8",
                           newline="\n")
        extra = [x for v in extra for x in ("--var", v)]
        with open(out / "regen.log", "w", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-X", "utf8", "tools/debug/regen.py", "regen", str(listing), "--rom",
                            str(rom), "--warp", "tools/debug/warp.lua", "--out", str(out), "--jobs", str(jobs),
                            "--frames", "1500", "--var", "RICH=1", *extra], stdin=subprocess.DEVNULL, stdout=log,
                           stderr=subprocess.STDOUT)
    return [s for s in scenes if not state(folder, s).is_file()]


def show_texts(group, japanese):
    """The strings of a group as the game would draw them, with a name and a number in the place of %s and %d, for
    tools/debug/show.lua. "GROUP@PATTERN": found in the id;"GROUP#40" or "GROUP#100-224": the box is so many px wide.
    "5/GROUP...": for a screen that draws every line on its own, five lines (the missing ones blank) for each string."""
    rows, _, group = group.rpartition("/")
    group, _, size = group.partition("#")
    group, _, part = group.partition("@")
    low, _, high = size.partition("-")
    sizes = range(int(low or 0), int(high or low or 999) + 1)
    out = []
    for document in insert.docs():
        for e in document["entries"]:
            if (e["box"] == group and re.search(part, e["id"]) and e.get("en") and e["status"] == "done"
                    and batches.limit(e)[0] in sizes):
                text = e["jp"] if japanese else insert.stored(e, e["en"])
                if group.startswith(insert.BREAK_CODE):
                    text = text.replace("{var:00}", "\n")
                text = textcodec.TOKEN.sub("マクサ" if japanese else "Macsa", text)
                text = re.sub(r"%-?\d*s", "マクサ" if japanese else "Macsa", text)
                text = re.sub(r"%-?\d*[dD]", "12", text).replace("%%", "%")
                data = insert.raw(text, e["id"]).replace(b"\xff\x00\x00\x00", b"\n")
                if b"\xff" not in data and data:
                    out += [*data.split(b"\n"), *[b" "] * 5][:int(rows)] if rows else [data]
    return out


def sheets(folder, shots):
    """Contact sheets of the shots that show something new on this route."""
    kept, seen = [], set()
    for shot in shots:
        image = Image.open(shot).convert("RGB")
        look = hashlib.sha1(image.tobytes()).digest()
        if look not in seen:
            seen.add(look)
            kept.append(image)
    for n in range(0, len(kept), TILES):
        tiles = kept[n:n + TILES]
        columns = min(COLUMNS, len(tiles))
        w, h = tiles[0].size
        sheet = Image.new("RGB", (columns * (w + 2) - 2, -(-len(tiles) // columns) * (h + 2) - 2), (72, 0, 64))
        for i, tile in enumerate(tiles):
            sheet.paste(tile, (i % columns * (w + 2), i // columns * (h + 2)))
        sheet.save(folder / (f"sheet_{n // TILES + 1}.png"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--rom", type=Path, default=Path("build/dun-dam_en.nds"))
    ap.add_argument("--out", type=Path, default=Path("work/qa/menus"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    routes = {name: (scene, helpers, keys) for name, scene, helpers, keys in table(MENUS)}
    unknown = sorted(set(a.names) - set(routes))
    if unknown:
        sys.exit(f"menutour.py: not in {MENUS.name}: {' '.join(unknown)}")
    names, out = a.names or list(routes), a.out.resolve()
    stamp, japanese = hashlib.sha1(a.rom.read_bytes()).hexdigest(), a.rom.name == ORIGINAL
    unreached = states(a.rom, stamp, out / "_states", sorted({routes[n][0] for n in names}), a.jobs)

    def run(name):
        scene, helpers, keys = routes[name]
        folder = out / name
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        todo = [("-", 10)] + explore.steps(keys, WAIT)
        route, ends, frame = [], [], 0
        for key, wait in todo:
            route += [f"{HOLD} {key}", f"{wait} -"]
            frame += HOLD + wait
            ends.append(frame - 2)
        (folder / "route.txt").write_text("\n".join(route) + "\n", encoding="ascii", newline="\n")
        (folder / "steps").write_text("\n".join(f"s{i:02d} {k}" for i, (k, _) in enumerate(todo)) + "\n",
                                      encoding="ascii", newline="\n")
        parts = [h for h in helpers.split("+") if h != "-"]
        swap = [h for h in parts if h != "loot"]
        load, shows = "dofile(ROOT .. 'tools/debug/{}.lua')\n", ""
        for s in [s for s in swap if s.startswith("poke:")]:      # poke:ADDRESS=BITS or poke:ADDRESS==VALUE, all hex
            swap.remove(s)
            address, _, bits = s.partition(":")[2].partition("=")
            shows += (f"POKE = {{ 0x{address}, 0x{bits.lstrip('=')}, {str(bits[0] == '=').lower()} }}\n"
                      + load.format("poke"))
        for i, s in enumerate([s for s in swap if s.startswith("show:")]):
            swap.remove(s)
            _, group, x, ys, *size = s.split(":")                # show:GROUP:X:Y[-Y][:[WIDTHx]HEIGHT of the canvas]
            width, _, height = "".join(size).rpartition("x")
            y1, _, y2 = ys.partition("-")
            text = folder / f"show{i}.txt"
            text.write_text("".join(f"{t.hex()}\n" for t in show_texts(group, japanese)), encoding="ascii", newline="\n")
            shows += (f"SHOW = {{ file = [[{text}]], x = {x}, y1 = {y1}, y2 = {y2 or y1}, "
                      f"w = {width or 'nil'}, h = {height or 'nil'}, step = {16 if '/' in group else 'nil'} }}\n"
                      + load.format("show"))
        lua = folder / "route.lua"
        lua.write_text(shows + load.format("drawlog") + load.format("nullread") +load.format("loot") * ("loot" in parts) +
                       "".join(f"SWAP = '{s}'\n" + load.format("swap") for s in swap), encoding="utf-8", newline="\n")
        code = pool.run_cmd([*EMU, str(a.rom), "--out", str(folder), "--debugger", "--state-in",
                             str(state(out / "_states", scene)), "--route", str(folder / "route.txt"), "--script",
                             str(lua), "--frames", str(frame), "--shots", ",".join(map(str, ends)), "--timeout",
                             "600"], folder / "emu.txt", 900)
        shots = [folder / f"f{f:06d}.png" for f in ends]
        if code or not all(s.is_file() for s in shots):
            return code or 3
        for i, shot in enumerate(shots):
            shot.replace(folder / f"s{i:02d}.png")
        sheets(folder, [folder / f"s{i:02d}.png" for i in range(len(shots))])
        return 0

    def key(name):
        parts = [h for h in routes[name][1].split("+") if h != "-"]
        kinds = {h.partition(":")[0] for h in parts}
        used = {"drawlog", "nullread", "warp"} | {k if k in ("loot", "show", "poke") else "swap" for k in kinds}
        text = "\t".join(routes[name]) + "".join((ROOT / f"tools/debug/{f}.lua").read_text(encoding="utf-8")
                                                 for f in sorted(used))
        return hashlib.sha1((stamp + text).encode()).hexdigest()

    ready = [n for n in names if routes[n][0] not in unreached]
    results = pool.run_pool(ready, run, workers=a.jobs, key=key, marker=lambda n: out / n / "done")
    bad = {n: r for n, r in results.items() if r.startswith("FAIL")}
    for scene in unreached:
        print(scene, "scene not reached", sep="\t")
    for name, result in sorted(bad.items()):
        print(name, result, sep="\t")
    print(f"menutour.py: {len(results) - len(bad)} of {len(names)} routes ran, rom {a.rom}")
    nulls = [(n, line) for n in names if (out / n / "log.txt").is_file()
             for line in re.findall(r"^NULL.*", (out / n / "log.txt").read_text(encoding="utf-8"), re.M)
             if n not in MADE_UP]
    for name, line in nulls:
        print(name, line, sep="\t")
    print(f"menutour.py: {len(nulls)} accesses through a null pointer (tools/debug/nullread.lua)")
    return 1 if bad or unreached or nulls else 0


if __name__ == "__main__":
    sys.exit(main())
