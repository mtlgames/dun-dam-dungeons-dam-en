"""Play a route in melonDS (Windows): it checks memory protection and alignment like the console, DeSmuME does not.

    python -X utf8 tools/debug/melon.py ROM --exe melonDS.exe --out DIR --keys "-*8,enter,a*30" [--wait 1.0] [--fps 180]

KEYS: a, b, x, enter (Start), up, down, left, right, - (nothing); key*N repeats. Each is held 0.08 s, then --wait
seconds pass and DIR/NN.png is shot. Works on a copy of the exe and the ROM in DIR/run, with the interpreter (JIT off),
needs no focus, and closes only the process it started. DIR/run/log.txt holds melonDS's own messages. Exit 1 when the
last --still shots (default 6) are the same picture: a freeze."""
import argparse
import ctypes
import re
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image, ImageChops

KEYS = {"a": (0x41, 65), "b": (0x42, 66), "x": (0x58, 88), "enter": (0x0D, 16777220), "left": (0x25, 16777234),
        "up": (0x26, 16777235), "right": (0x27, 16777236), "down": (0x28, 16777237)}
NAMES = {"a": "A", "b": "B", "x": "X", "enter": "Start", "left": "Left", "up": "Up", "right": "Right", "down": "Down"}
CONFIG = """LimitFPS = true
TargetFPS = {fps}
AudioSync = false
PauseLostFocus = false
[Emu]
ConsoleType = 0
DirectBoot = true
ExternalBIOSEnable = false
[JIT]
Enable = false
[Screen]
UseGL = false
[3D]
Renderer = 0
[Instance0]
EnableCheats = false
[Instance0.Audio]
Volume = 0
[Instance0.Keyboard]
{keys}
[Instance0.Window0]
Enabled = true
ShowOSD = false
"""
user, gdi = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
for f, res, args in ((user.GetDC, wintypes.HDC, [wintypes.HWND]), (gdi.CreateCompatibleDC, wintypes.HDC, [wintypes.HDC]),
                     (gdi.CreateCompatibleBitmap, wintypes.HBITMAP, [wintypes.HDC, ctypes.c_int, ctypes.c_int]),
                     (gdi.SelectObject, wintypes.HGDIOBJ, [wintypes.HDC, wintypes.HGDIOBJ]),
                     (gdi.DeleteObject, wintypes.BOOL, [wintypes.HGDIOBJ]), (gdi.DeleteDC, wintypes.BOOL, [wintypes.HDC]),
                     (user.ReleaseDC, ctypes.c_int, [wintypes.HWND, wintypes.HDC]),
                     (user.PrintWindow, wintypes.BOOL, [wintypes.HWND, wintypes.HDC, wintypes.UINT]),
                     (gdi.GetDIBits, ctypes.c_int, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                                                    ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]),
                     (user.PostMessageW, wintypes.BOOL, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM])):
    f.restype, f.argtypes = res, args


def windows(pid):
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(wintypes.HWND(hwnd)):
            found.append(hwnd)
        return True
    user.EnumWindows(each, 0)
    return found


def shot(hwnd):
    r = wintypes.RECT()
    user.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(r))
    w, h = r.right, r.bottom
    dc = user.GetDC(hwnd)
    mem, bmp = gdi.CreateCompatibleDC(dc), gdi.CreateCompatibleBitmap(dc, w, h)
    old = gdi.SelectObject(mem, bmp)
    user.PrintWindow(hwnd, mem, 3)      # client area, also when covered
    gdi.SelectObject(mem, old)
    head = (ctypes.c_uint32 * 10)(40, w, 2**32 - h, 32 << 16 | 1, 0, 0, 0, 0, 0, 0)
    data = ctypes.create_string_buffer(w * h * 4)
    gdi.GetDIBits(mem, bmp, 0, h, data, head, 0)
    gdi.DeleteObject(bmp), gdi.DeleteDC(mem), user.ReleaseDC(hwnd, dc)
    return Image.frombuffer("RGB", (w, h), data, "raw", "BGRX", 0, 1).copy()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("--exe", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--keys", required=True)
    ap.add_argument("--wait", type=float, default=1.0)
    ap.add_argument("--fps", type=float, default=180)
    ap.add_argument("--still", type=int, default=6)
    ap.add_argument("--sav", help="start with this DeSmuME .dsv (work/saves); its 122-byte footer is cut off")
    a = ap.parse_args()
    run = Path(a.out).resolve() / "run"
    run.mkdir(parents=True, exist_ok=True)
    exe = run / "melonDS.exe"
    if not exe.exists():
        shutil.copy2(a.exe, exe)
    shutil.copyfile(a.rom, run / "game.nds")
    (run / "game.sav").unlink(missing_ok=True)      # this script's own copy: always a new game
    if a.sav:
        (run / "game.sav").write_bytes(Path(a.sav).read_bytes()[:-122])
    (run / "melonDS.toml").write_text(CONFIG.format(
        fps=a.fps, keys="\n".join(f"{NAMES[k]} = {v[1]}" for k, v in KEYS.items())), encoding="utf-8")
    presses = []
    for part in a.keys.split(","):
        m = re.fullmatch(r"([a-z]+|-)(?:\*(\d+))?", part.strip())
        if not m or m[1] != "-" and m[1] not in KEYS:
            sys.exit(f"melon.py: bad key {part!r}")
        presses += [m[1]] * int(m[2] or 1)
    with open(run / "log.txt", "w", encoding="utf-8") as log:
        p = subprocess.Popen([exe, "-b", "always", run / "game.nds"], cwd=run, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        try:
            hwnd, end = None, time.time() + 20
            while not hwnd and time.time() < end:
                time.sleep(0.3)
                hwnd = max(windows(p.pid), key=lambda h: shot(h).size[1] if shot(h) else 0, default=None)
            if not hwnd:
                sys.exit("melon.py: no window")
            print("pid", p.pid)
            shots = []
            for n, key in enumerate(presses):
                if key != "-":
                    user.PostMessageW(hwnd, 0x100, KEYS[key][0], 1)
                    time.sleep(0.08)
                    user.PostMessageW(hwnd, 0x101, KEYS[key][0], 0xC0000001)
                time.sleep(a.wait)
                if p.poll() is not None:
                    sys.exit(f"melon.py: melonDS ended with {p.returncode} at step {n}")
                shots.append(shot(hwnd))
                shots[-1].save(Path(a.out) / f"{n:03d}.png")
        finally:
            p.kill()
            p.wait()
    tail = shots[-a.still:]
    if len(tail) == a.still and all(ImageChops.difference(tail[0], s).getbbox() is None for s in tail[1:]):
        print(f"FROZEN: the last {a.still} shots are the same")
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()
