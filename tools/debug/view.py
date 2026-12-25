"""String viewer: show any strings of a ROM in the game's own dialogue box.

    python -X utf8 tools/debug/view.py ID [ID ...] [--rom ROM] [--out DIR] [--pages N]

ID is one of
    EventScriptPack.fbe/001/002~11/001:5   string 5 of a YMDH leaf (the paths of fbe.py), or :5-9
    overlay06@0x020f19b8                   a NUL-ended string of arm9 or an overlay, by address
The strings fill the box of one host event in turn (name plate, then lines). --pages presses A that many times
and keeps every shot. The proof shot is DIR/final.png."""
import argparse
import subprocess
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import fbe  # noqa: E402
from skill import SKILL  # noqa: E402

BOOT_FRAMES = 1500


def strings(rom, ids):
    """The raw text (no terminator) of each id, in order."""
    leaves, modules, out = dict(fbe.rom_leaves(rom)), None, []
    for ident in ids:
        if "@" in ident:
            name, _, addr = ident.partition("@")
            if modules is None:
                modules = {"arm9": (rom.arm9RamAddress, bytes(rom.arm9))}
                for k, o in rom.loadArm9Overlays().items():
                    modules[f"overlay{k:02d}"] = (o.ramAddress, bytes(o.data))
            base, data = modules[name]
            out.append(fbe.text_of(data[int(addr, 16) - base:][:512]))
            continue
        path, _, span = ident.rpartition(":")
        lo, _, hi = span.partition("-")
        table = fbe.strings(leaves[path])
        out += [fbe.text_of(table[i]) for i in range(int(lo), int(hi or lo) + 1)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default="rom/Dun-Dam - Dungeons & Dam.nds")
    ap.add_argument("--out", default="work/qa/view")
    ap.add_argument("--pages", type=int, default=0)
    a = ap.parse_args()
    texts = strings(ndspy.rom.NintendoDSRom.fromFile(a.rom), a.ids)
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    listing = out / "strings.hex"
    listing.write_text("".join(t.hex() + "\n" for t in texts), encoding="ascii")
    cmd = [sys.executable, "-X", "utf8", SKILL + "/scripts/emu.py", a.rom, "--out", str(out), "--debugger",
           "--script", "tools/debug/warp.lua", "--var", "SCENE='view'", "--var", f"STRINGS='{listing.as_posix()}'",
           "--var", f"PAGES={a.pages}", "--frames", str(BOOT_FRAMES + 16 * a.pages), "--smoke"]
    if a.pages:
        cmd += ["--shot-every", "16"]
    code = subprocess.run(cmd).returncode
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace") if (out / "log.txt").exists() else ""
    if not code and "VIEW " not in log:
        print("view.py: the host event never loaded")
        return 1
    return code


if __name__ == "__main__":
    sys.exit(main())
