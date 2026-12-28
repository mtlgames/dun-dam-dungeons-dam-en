"""Dialogue tour: every message page of every event, character and shop script, one shot per page.

    python -X utf8 tools/tour.py [NAME ...] [--rom build/dun-dam_en.nds] [--out work/qa/tour] [--jobs 4]

NAME is event_N, chara_N or shop_N; none = all scripts with messages. Each script runs from a state saved just before
the first event loads (OUT/_state, made anew for each ROM), straight down through both sides of every branch
(tools/debug/tour.lua). OUT/NAME/ holds log.txt and p0001.png on. One emulator plays a batch of scripts, a batch is
saved script by script when it ends, and a script already toured on the same text, code and font is skipped: a killed
run goes on where it stopped. Exit 0 when every script ran to its last message."""
import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import ai33  # noqa: E402
import fbe  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(SKILL + "/scripts")
import pool  # noqa: E402

PACKS = {"event": "EventScriptPack.fbe/001/", "chara": "CharaScriptPack.fbe/001/", "shop": "ShopScriptPack.fbe/001/"}
STATE_FRAME = 940          # the first event loads at about 948
FRAMES = 600, 500          # a run: at most this many frames per script, plus this many per message (epilogue cards
#                            type themselves out, 7 frames a letter, and are played three times)
BATCH = 160                # messages one emulator plays before the next batch
TOUR_LUA = ROOT / "tools/debug/tour.lua"
NULL_LUA = ROOT / "tools/debug/nullread.lua"      # accesses that stop a console, not DeSmuME
# the tour's own: the wait command asks after a scene (0x020ae614) that the tour skipped; the original does the same here
NO_SCENE = "lr=020c59e4", "lr=020c59f4"


def scripts(rom):
    """{name: (pack, number, messages, script and strings)}; only scripts that show messages."""
    parts, out = {}, {}
    for path, data in fbe.rom_leaves(rom):
        for pack, prefix in PACKS.items():
            if path.startswith(prefix):
                number = int(path[len(prefix):].split("/")[0].split("~")[0])
                parts.setdefault((pack, number), []).append(data)
    for (pack, number), datas in parts.items():
        code = next((d for d in datas if d[:4] == b"AI33"), None)
        count = sum(op in (ai33.LINE, ai33.CHOICE) for _, op, _ in ai33.instructions(code)) if code else 0
        if count:
            out[f"{pack}_{number}"] = pack, number, count, b"".join(datas)
    return out


def engine_hash(rom):
    """What every script shares: code, overlays, font and the tour itself."""
    h = hashlib.sha1(bytes(rom.arm9) + bytes(rom.arm9OverlayTable) + TOUR_LUA.read_bytes() + NULL_LUA.read_bytes())
    for overlay in rom.loadArm9Overlays().values():
        h.update(bytes(overlay.data))
    h.update(rom.getFileByName("FontData.NFTR"))
    return h.hexdigest()


def batches(names, count):
    """Lists of names with about BATCH messages each, the long scripts first."""
    out, room = [], []
    for name in sorted(names, key=lambda n: -count(n)):
        at = next((i for i, left in enumerate(room) if left >= count(name)), None)
        if at is None:
            out.append([])
            room.append(BATCH)
            at = len(out) - 1
        out[at].append(name)
        room[at] -= count(name)
    return out


def emu(rom, out, *args):
    return [sys.executable, "-X", "utf8", SKILL + "/scripts/emu.py", str(rom), "--out", str(out), "--debugger", *args]


def sort_out(run, out):
    """Moves a batch's shots and its share of the log to OUT/NAME/; the names that ran to their last message."""
    log = run / "log.txt"
    text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
    done = []
    # a script played again (EARLY in tour.lua) counts with its last run, which wrote over the shots of the one before
    parts = dict(re.findall(r"^SCRIPT (\S+)\n(.*?)(?=^SCRIPT |\Z)", text, re.S | re.M))
    for name, part in parts.items():
        folder = out / name
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        for shot in run.glob(f"{name}_p*.png"):
            shot.replace(folder / shot.name[len(name) + 1:])
        (folder / "log.txt").write_text(part.replace(f"{name}_p", "p"), encoding="utf-8", newline="\n")
        if re.search(r"^DONE frame", part, re.M):
            done.append(name)
    return done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--rom", type=Path, default=Path("build/dun-dam_en.nds"))
    ap.add_argument("--out", type=Path, default=Path("work/qa/tour"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    rom = ndspy.rom.NintendoDSRom.fromFile(str(a.rom))
    known, shared = scripts(rom), engine_hash(rom)
    unknown = sorted(set(a.names) - set(known))
    if unknown:
        sys.exit(f"tour.py: no messages in {' '.join(unknown)}")
    names, out = a.names or list(known), a.out.resolve()

    start = out / "_state"
    state, stamp = start / "start.dst", hashlib.sha1(a.rom.read_bytes()).hexdigest()
    if not state.is_file() or not pool.current(start / "rom", stamp):
        start.mkdir(parents=True, exist_ok=True)
        code = pool.run_cmd(emu(a.rom, start / "run", "--script", "tools/debug/warp.lua", "--var", "SCENE='event_5'",
                                "--frames", str(STATE_FRAME), "--state-out", str(state)), start / "run.txt", 300)
        if code or not state.is_file():
            sys.exit(f"tour.py: no start state (exit {code}), see {start / 'run.txt'}")
        pool.mark(start / "rom", stamp)

    def key(name):
        return hashlib.sha1(shared.encode() + known[name][3]).hexdigest()

    def count(name):
        return known[name][2]

    def left():
        return [n for n in names if not pool.current(out / n / "done", key(n))]

    def play(batch):
        run = out / "_run" / batch[0]
        shutil.rmtree(run, ignore_errors=True)
        run.mkdir(parents=True)
        listing = run / "jobs.txt"
        listing.write_text("".join(f"{n} {known[n][0]} {known[n][1]} {count(n)}\n" for n in batch), encoding="ascii",
                           newline="\n")
        total = sum(map(count, batch))
        pool.run_cmd(emu(a.rom, run, "--state-in", str(state), "--script", str(TOUR_LUA), "--script", str(NULL_LUA),
                         "--var", f"JOBS='{listing.as_posix()}'", "--var", f"STATE='{state.as_posix()}'",
                         "--timeout", str(300 + 3 * total),
                         "--frames", str(FRAMES[0] * len(batch) + FRAMES[1] * total)), run / "emu.txt", 600 + 3 * total)
        done = sort_out(run, out)
        for name in done:
            pool.mark(out / name / "done", key(name))
        if len(done) == len(batch):
            shutil.rmtree(run, ignore_errors=True)
        return 0

    todo = left()
    for some in (todo, None):   # what a hung emulator cut off gets a second run; a stuck script stops there again
        groups = {b[0]: b for b in batches(left() if some is None else some, count)}
        pool.run_pool(list(groups), lambda first: play(groups[first]), workers=a.jobs, retries=0,
                      cost=lambda first: sum(map(count, groups[first])))
    bad = left()
    for name in sorted(bad):
        log = out / name / "log.txt"
        said = re.findall(r"^STUCK.*", log.read_text(encoding="utf-8"), re.M) if log.is_file() else []
        print(name, said[-1] if said else "never ran", sep="\t")
    print(f"tour.py: {len(names) - len(bad)} of {len(names)} scripts ran to their last message "
          f"({len(todo)} toured now), rom {a.rom}")
    nulls = [(n, line) for n in names if (out / n / "log.txt").is_file()
             for line in re.findall(r"^NULL.*", (out / n / "log.txt").read_text(encoding="utf-8"), re.M)
             if not line.endswith(NO_SCENE)]
    for name, line in nulls:
        print(name, line, sep="\t")
    print(f"tour.py: {len(nulls)} accesses through a null pointer (tools/debug/nullread.lua)")
    return 1 if bad or nulls else 0


if __name__ == "__main__":
    sys.exit(main())
