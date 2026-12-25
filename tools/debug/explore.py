"""Press keys from a scene's savestate and see what every step draws: finds the way to a menu, one run instead of a
turn-by-turn session.

    python -X utf8 tools/debug/explore.py STATE.dst "KEYS" [--rom ROM] [--out DIR] [--wait 40] [--lua FILE]

KEYS: comma-separated, each pressed 8 frames then --wait frames of nothing: a, b, x, y, l, r, up, down, left, right,
start, select, tX:Y (touch), - (nothing), key*N (N times), key/60 (wait 60 after it), (a,b)*N (the group N times). Writes DIR/sheet.png (one tile
per step, named by step) and log.txt with the DRAW lines (tools/debug/drawlog.lua, tools/debug/measure.py reads them).
The state must come from the same ROM. Use it on the marker build to reach text groups."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def steps(keys, wait):
    out = []
    # "(a,b*2)*3" stands for a,b*2,a,b*2,a,b*2
    keys = re.sub(r"\(([^()]*)\)\*(\d+)", lambda m: ",".join([m[1]] * int(m[2])), keys)
    for part in keys.split(","):
        m = re.fullmatch(r"([a-z]+|t\d+:\d+|-)(?:\*(\d+))?(?:/(\d+))?", part.strip())
        if not m:
            sys.exit(f"explore.py: bad step {part!r}")
        out += [(m[1].replace(":", ","), int(m[3] or wait))] * int(m[2] or 1)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("state")
    ap.add_argument("keys")
    ap.add_argument("--rom", default="build/marker.nds")
    ap.add_argument("--out", default="work/qa/explore")
    ap.add_argument("--wait", type=int, default=40)
    ap.add_argument("--cols", type=int, default=7)
    ap.add_argument("--lua", default="", help="another Lua file to load, as a repo path")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("f*.png"):
        old.unlink()
    todo = steps(a.keys, a.wait)
    route, shots, frame = ["10 -"], [], 10
    for key, wait in todo:
        route += [f"8 {key}", f"{wait} -"]
        frame += 8 + wait
        shots.append(frame - 2)
    (out / "route.txt").write_text("\n".join(route) + "\n", encoding="ascii")
    lua = out / "explore.lua"
    files = ["tools/debug/drawlog.lua"] + ([a.lua] if a.lua else [])
    lua.write_text("".join(f"dofile(ROOT .. '{f}')\n" for f in files), encoding="ascii", newline="\n")
    cmd = [sys.executable, "-X", "utf8", SKILL + "/scripts/emu.py", a.rom, "--out", str(out), "--debugger",
           "--state-in", a.state, "--route", str(out / "route.txt"), "--script", str(lua), "--frames", str(frame),
           "--shots", ",".join(map(str, shots)), "--timeout", "300"]
    run = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if run.returncode:
        print(run.stdout[-800:], run.stderr[-800:])
        return run.returncode
    pngs = [str(out / f"f{f:06d}.png") for f in shots]
    pngs = [p for p in pngs if Path(p).is_file()]
    return subprocess.run([sys.executable, "-X", "utf8", SKILL + "/scripts/sheet.py", *pngs, "--cols", str(a.cols),
                           "--div", "1", "--max", "28", "--out", str(out / "sheet.png")]).returncode


if __name__ == "__main__":
    sys.exit(main())
