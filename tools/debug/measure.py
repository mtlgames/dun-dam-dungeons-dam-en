"""Box limits by text group, from the draw logs of a marker build (tools/debug/drawlog.lua).

    python -X utf8 tools/debug/measure.py RUNDIR [RUNDIR ...]        per group: canvas, position, room, scene
    python -X utf8 tools/debug/measure.py RUNDIR ... --missing       groups no log reached
    python -X utf8 tools/debug/measure.py RUNDIR ... --group BOX     every place one group was drawn
    python -X utf8 tools/debug/measure.py RUNDIR ... --limits docs/box_limits.tsv    one row per string of the groups
                                    in OWN_BOX, whose strings each have a box of their own: least room, at least the
                                    Japanese width (which the game shows), and the Japanese line count
    python -X utf8 tools/debug/measure.py RUNDIR ... --shots work/qa/shots/boxes     one screenshot per group

RUNDIR holds one folder per scene with log.txt (scene_states.py's _run, or any emu.py --out folder's parent).
room = from the string's x to the next string on the same row of the same canvas, else to the canvas edge. A frame or
an icon drawn over the canvas may leave less: look at the scene's shot before writing the limit to docs/boxes.tsv."""
import argparse
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import font_en  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402
import nftr  # noqa: E402
import textcodec  # noqa: E402

NARROW = {v: k for k, v in insert.FULL_WIDTH.items()}
OWN_BOX = ("code_", "myu0_result_", "ymdh_result_036", "myu0_DataBase_007")
SCREEN, MESSAGE = 256, 224   # px: the screen, a message line
# Panel art narrower than its canvas, read off shots of a build with 44-column rulers (build.py --marker --columns 44):
# canvas size, x range of the text, pixels the panel leaves.
PANELS = [
    ((128, 16), (0, 0), 72),        # (A) (B) (X) key tags: the art grows with the text up to here
    ((64, 64), (0, 0), 60),         # yes / no / options window
    ((256, 192), (24, 24), 212),    # item window: description, weight
    ((256, 192), (64, 64), 172),    # item window: name, attack
    ((256, 192), (100, 144), 96),   # item window, right column; member skills, right column
    ((256, 184), (118, 130), 96),   # mission of a party
    ((256, 184), (-99, 60), 72),    # buttons beside the party, drawn centred
]
# Strings of a group that go to a smaller box than the rest of it: group, their Japanese, pixels. Read off shots too.
SMALLER = [
    ("myu0_chara_000", r"(神殿|ダム|酒場|鍛冶屋|研究所|養生所|倉庫|郊外|岩男)\u3000?", 44),    # town map buttons
    ("ymdh_night_dgn", r"貯水量|閉じる|放水", 69),                                           # dam panel at night
    # the 112x16 tag over the enemy party on the upper screen
    ("ymdh_night_dgn", r"敵パーティ|ボス|ボスパーティ|ゲート|抜け穴|(罠|解除|解錠|宝箱|鉱脈|採掘中|薬品使用).*", 112),
]
# Menu strings no draw log reached have only their Japanese width; these take the box of the labels of the same kind that
# were seen (pixels, lines). To confirm on screen in phase 8.
KIN = {
    72: ((r"arm9@0x0209b(788|7c8|860|880|888|924)|overlay06@0x020ee(a6c|c08)|overlay12@0x020b(cfac|cfcc|d004)"), 1),      # key tags (128x16)
    96: ((r"arm9@0x0209b930"), 1),                                                         # like <Cloth Gear>
    38: ((r"overlay06@0x020ee(92c|94c|9c4|9fc)"), 1),                                       # actions, party panel
    64: ((r"overlay06@0x020ee(a5c|b30)"), 1),                                               # item kinds (128x16 at 64)
    30: ((r"arm9@0x0209b(75c|770|774)|overlay06@0x020ee9(04|0c|14|18)"), 1),               # one-character slot labels
    40: ((r"overlay10@0x020df74c|ResultPhase\.fbe/036:[12]"), 1),
    95: ((r"ResultPhase\.fbe/036:[3-6]"), 1),                                               # mood, report at 160,104
    34: ((r"ResultPhase\.fbe/036:[789]"), 1),                                               # weather at 222,22
    65: ((r"ResultPhase\.fbe/036:1[0-5]"), 1),                                              # item kinds at 178,19
    225: ((r"ResultPhase\.fbe/036:(1[89]|2[0-6])"), 1),                                     # a line of the report
    # Texts with names or numbers in them: %s counts 90 px, the names in use are at most 56.
    210: ((r"arm9@0x0209b580"), 1),   # item name with prefix and "+N"
    132: ((r"arm9@0x0209a4c0"), 1),
    224: ((r"arm9@0x0209bb90|overlay06@0x020ee(c38|f4c)|overlay06@0x020ef158|overlay12@0x020bd(6ac|728)"), 3),
    220: ((r"overlay06@0x020ef584"), 2),  # the same message box; the source has at most two lines
}
KIN[16] = (r"arm9@0x0209b6(ac|b0|b4|b8|bc)", 1)      # " 1" to " 5" behind a skill's name (80 px) in a column of 112
# The missing-persons board joins "Raid " + number + " defense" + ": went missing" on a line of 224 px, or a dungeon's
# name + ": went missing" ("%s%d%s%s", "%s%s" at overlay 6 0x020f1558).
KIN[42] = (r"overlay06@0x020ee944", 1)         # the button of Change Jobs: "Cancel" stands 60 px to its right
KIN[252] = (r"overlay06@0x020eef00", 1)        # the help bar below that list
KIN[50] = (r"overlay06@0x020ee(908|b18)", 1)
KIN[90] = (r"overlay06@0x020eeca4", 1)
# Mission names stand in the mission list's second column, x = 89 to 181 (tools/engine.py, MISSION_LIST).
KIN[92] = (r"arm9@0x0209b(960|96c|984|990|99c|9cc|9f0|a2c|a38|a44)", 1)
KIN[81] = (r"arm9@0x0209b(948|954)", 1)      # "Town Defense", "Repair Work": the first column, x = 4 to 85
# The same for a table whose record fields go to different boxes: (group, field number): pixels.
FIELDS = {
    ("myu0_DataBase_015", 0): 80,     # skill name: the 80x80 party panel
    ("myu0_DataBase_015", 6): 142,    # its effect: right half of the member screen
    ("myu0_DataBase_028", 0): 48,     # goes before an item name ("%s%s+%D") and brings the 4 px blank between them
    ("myu0_DataBase_028", 1): 172,    # its effect: item window
    ("myu0_DataBase_028", 2): 172,
}


def limits(found, entries):
    """{entry id: (px, lines)}. found: {group: {place: hits}} as in main(); a string drawn after another one on its line
    ("inside") has what the marker before it left, so only its Japanese width counts there."""
    font, room = nftr.load(), {}
    for places in found.values():
        for (w, h, x, _, space, _, where), hits in places.items():
            space = min([space] + [px for size, (lo, hi), px in PANELS if size == (w, h) and lo <= x <= hi])
            if where == "start":
                for _, ident, _ in hits:
                    room[ident] = min(room.get(ident, space), space)
    own = {i: e for i, e in entries.items() if e["box"].startswith(OWN_BOX)}
    twins = collections.defaultdict(list)   # a label no log reached (wireless menu) has the box of the same label elsewhere
    for ident in own.keys() & room.keys():
        twins[own[ident]["jp"].strip()].append(room[ident])
    out = {}
    for ident, e in own.items():
        shown = [marker.PRINTF.sub("", textcodec.TOKEN.sub("", line)) for line in re.split(r"\n|\{var:00\}", e["jp"])]
        px = max([room.get(ident) or min(twins[e["jp"].strip()], default=0)] + [font.width(line) for line in shown])
        rows = len(shown)
        if px > SCREEN:   # a line wider than the screen: its window breaks it
            px, rows = MESSAGE, rows - 1 + -(-px // MESSAGE)
        out[ident] = next(((kin, n) for kin, (ids, n) in KIN.items() if re.fullmatch(ids, ident)), (px, rows))
    for ident, e in entries.items():
        smaller = [px for box, jp, px in SMALLER if e["box"] == box and re.fullmatch(jp, e["jp"])]
        smaller += [FIELDS[e["box"], field] for _, field, *_ in e.get("slots", ()) if (e["box"], field) in FIELDS]
        if smaller:
            out[ident] = min(smaller), 1
        name, _, n = ident.rpartition(":")
        if name == "EventScriptPack.fbe/001/210~11/001" and int(n) < 192:  # epilogue cards: each entry is one line of a card
            out[ident] = MESSAGE, 1
    for n in (45, 256):  # the corrected staff-roll lines: the roll spans the screen (its `%DEFAULT RIGHT 256 16`)
        out[f"Ending.fbe/003:{n}"] = SCREEN, 1
    return out


def draws(folder):
    """[(frame, canvas, width, height, x, y, line spacing, text)] of one log."""
    out = []
    log = folder / "log.txt"
    if log.is_file():
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.search(r"DRAW (\d+) (\w+) (\d+) (\d+) (-?\d+) (-?\d+) (\w+) (-?\d+) (-?\d+) ([0-9a-f]+)$", line)
            if m:
                text = bytes.fromhex(m[10]).decode("cp932", "replace").translate(NARROW)
                out.append((int(m[1]), m[2], int(m[3]), int(m[4]), int(m[5]), int(m[6]), int(m[9]), text))
    return out


def shot_after(folder, frame, first=30, near=130):
    """The first screenshot `first` to `near` frames after `frame` (explore.py's f000123.png, final.png), or None."""
    shots = {int(p.stem[1:]): p for p in folder.glob("f*.png") if p.stem[1:].isdigit()}
    log = folder / "log.txt"
    last = re.findall(r"final frame (\d+)", log.read_text(encoding="utf-8", errors="replace")) if log.is_file() else []
    if last and (folder / "final.png").is_file():
        shots.setdefault(int(last[-1]), folder / "final.png")
    return next((shots[f] for f in sorted(shots) if frame + first <= f <= frame + near), None)


def pick_shots(found, folders, out):
    """Copies one shot per group to out/GROUP.png: a frame soon after one of its strings was drawn, seen most often."""
    out.mkdir(parents=True, exist_ok=True)
    for g, places in sorted(found.items()):
        votes = collections.defaultdict(set)
        for (*_, where), hits in places.items():
            for scene, number, frame in hits:
                shot = next((s for f in folders if f.name == scene and (s := shot_after(f, frame))), None)
                if shot:
                    votes[shot].add((where == "start", number))
        if votes:
            best = max(sorted(votes), key=lambda s: (sum(start for start, _ in votes[s]), len(votes[s])))
            (out / f"{g}.png").write_bytes(best.read_bytes())
            print(g, best.as_posix(), " ".join(n for _, n in sorted(votes[best], reverse=True)[:4]), sep="\t")
        else:
            print(g, "NO SHOT", sep="\t")


def heads(text, known):
    """(position, marker number) in a drawn string: three characters, then the ruler from column 4 on. The ruler is
    skipped, so its own digits don't count as a number; a continuation line starts with column 1."""
    out, at = [], 0
    while at + 3 <= len(text):
        line = text[at:]
        start = len(marker.common_ruler("", line))
        if start >= 4 and (at == 0 or text[at - 1] == "\n"):
            at += start
        elif text[at:at + 3] in known and (line[3:4] == "4" or not line[:3].isdigit() and not line[3:4].isalnum()):
            out.append((at, text[at:at + 3]))
            at += len(marker.common_ruler(text[at:at + 3], line))
        else:
            at += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+", type=Path)
    ap.add_argument("--missing", action="store_true")
    ap.add_argument("--group")
    ap.add_argument("--limits", type=Path)
    ap.add_argument("--shots", type=Path)
    a = ap.parse_args()
    documents = insert.docs()
    entries = {e["id"]: e for d in documents for e in d["entries"]}
    by_number = {n: entries[i] for i, n in marker.numbers(documents).items()}
    narrow = nftr.Font(font_en.build(nftr.load().data))
    found = collections.defaultdict(lambda: collections.defaultdict(set))
    for run in a.runs:
        for folder in sorted(p for p in run.iterdir() if p.is_dir()):
            rows = draws(folder)
            for frame, canvas, w, h, x, y, spacing, text in rows:
                nexts = [x2 for f2, c2, _, _, x2, y2, _, _ in rows if c2 == canvas and y2 == y and x2 > x
                         and abs(f2 - frame) < 30]
                for at, number in heads(text, by_number):
                    line = text[at:].split("\n")[0].replace("\ufffd", "")   # "[marker] 100/100": what follows it needs its room too
                    after = narrow.width(line[len(marker.common_ruler(number, line)):])
                    place = (w, h, x, y, min(nexts, default=w) - x - after, spacing, "start" if at == 0 else "inside")
                    found[by_number[number]["box"]][place].add((folder.name, number, frame))
    groups = collections.Counter(e["box"] for e in by_number.values())
    if a.missing:
        for g in sorted(set(groups) - set(found)):
            print(g, groups[g], sep="\t")
        return
    if a.shots:
        return pick_shots(found, [f for run in a.runs for f in run.iterdir() if f.is_dir()], a.shots)
    if a.limits:
        by_id = {g: {p: {(s, by_number[n]["id"], f) for s, n, f in hits} for p, hits in places.items()}
                 for g, places in found.items()}
        table = limits(by_id, {e["id"]: e for e in by_number.values()})
        head = f"# measure.py --limits: id, px per line, lines ({len(table)} strings of {', '.join(OWN_BOX)})\n"
        a.limits.write_text(head + "".join(f"{i}\t{px}\t{n}\n" for i, (px, n) in table.items()), encoding="utf-8",
                            newline="\n")
        print(f"{len(table)} strings -> {a.limits}")
        return
    for g in sorted(found):
        if a.group and g != a.group:
            continue
        rooms = sorted(found[g].items(), key=lambda t: t[0][4])
        print(f"{g}\t{groups[g]} strings, {len(rooms)} places")
        for (w, h, x, y, room, spacing, where), hits in rooms if a.group else rooms[:3]:
            scene, number, frame = sorted(hits)[0]
            print(f"   room {room:4d}  canvas {w}x{h}  at {x},{y}  +{spacing}  {where}  {number} {scene} f{frame}"
                  f"  ({len(hits)})")


if __name__ == "__main__":
    main()
