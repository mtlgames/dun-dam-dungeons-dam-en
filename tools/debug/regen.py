"""The skill's scene_states.py with the emulator in interpreter mode: the warp's exec hooks miss calls under
DeSmuME's JIT, and scene_states.py has no flag for it.

    python -X utf8 tools/debug/regen.py [scene_states.py arguments]
    python -X utf8 tools/debug/regen.py [--rom ROM]   the whole list: every scene from a cold boot, a save the
                                                      game writes itself, and edited copies of it that must load
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import save  # noqa: E402,F401  (tools/debug/save.py, this folder)
from skill import SKILL  # noqa: E402

sys.path.append(SKILL + "/scripts")
import scene_states  # noqa: E402

ORIGINAL = "rom/Dun-Dam - Dungeons & Dam.nds"
TOWN_PHASE = "0x020ae4f0=0x03"
LOAD_ROUTE = "300 -;6 start;300 -;6 start;200 -;6 a;200 -;6 a;200 -;6 a;400 -"  # title > Continue

_run = scene_states.emu_run


def emu_run(rom, out, *args):
    presses = 24 if Path(rom).name == Path(ORIGINAL).name else 26  # warp.lua, through the town tutorial: English 25-28
    return _run(rom, out, "--debugger", "--timeout", "600", "--var", f"TOWN_PRESSES={presses}", *args)


scene_states.emu_run = emu_run


def make_saves(rom):
    """work/saves/: base.dsv, written by the game's own record menu, and the edited stress_*.dsv copies."""
    out = Path("work/saves")
    out.mkdir(parents=True, exist_ok=True)
    run = Path("work/states/_save")
    shutil.rmtree(run, ignore_errors=True)
    code, text = scene_states.emu_run(rom, str(run.resolve()), "--script", "tools/debug/warp.lua", "--var",
                                      "SCENE='menu_record'", "--frames", "4000", "--mash", "80")
    written = list(run.glob("*.dsv"))
    if code or not written:
        sys.exit(f"regen.py: the game wrote no save (emu.py exit {code}): {text[-300:]}")
    base = written[0].read_bytes()
    (out / "base.dsv").write_bytes(base)
    (out / "stress_money.dsv").write_bytes(save.edit(base, money=9999999))
    (out / "stress_name.dsv").write_bytes(save.edit(base, name="ＷＷＷＷＷＷＷＷ"))


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    if argv and argv[0] == "regen":
        sys.argv = [sys.argv[0], *argv]
        return scene_states.main()
    rom = argv[argv.index("--rom") + 1] if "--rom" in argv else ORIGINAL
    make_saves(rom)
    sys.argv = [sys.argv[0], "regen", "tools/debug/scenes.tsv", "--rom", rom, "--warp", "tools/debug/warp.lua",
                "--out", "work/states", "--jobs", "10", "--frames", "1500", "--sav-cases", "work/saves/stress_*.dsv",
                "--sav-route", LOAD_ROUTE, "--sav-flag", TOWN_PHASE]
    return scene_states.main()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
