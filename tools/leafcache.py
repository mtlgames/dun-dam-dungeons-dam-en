"""Unpacked leaves of the original ROM's files, kept in work/cache/ so that sweeps don't unpack them again.

    python -X utf8 tools/leafcache.py          fill the cache for every file, on several processes
"""
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import ndspy.rom

import fbe

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Dun-Dam - Dungeons & Dam.nds"
CACHE = ROOT / "work/cache"
SKIP = (".mods", ".sdat", ".NFTR")


@lru_cache(1)
def rom():
    return ndspy.rom.NintendoDSRom.fromFile(ROM)


def leaves(name):
    """[(path, bytes)] of a NitroFS file."""
    path = CACHE / f"{name.replace('/', '_')}.pickle"
    if path.exists():  # pickle is safe here: only this script writes work/cache, which is never downloaded or committed
        return pickle.loads(path.read_bytes())
    found = [(p, bytes(d)) for p, d in fbe.walk(name, rom().files[rom().filenames.idOf(name)])]
    CACHE.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(f".{os.getpid()}")
    part.write_bytes(pickle.dumps(found))
    os.replace(part, path)
    return found


def names():
    """Files by size, largest first, so that one big file doesn't start last."""
    files = [n for n in rom().filenames.files if not n.endswith(SKIP)]
    return sorted(files, key=lambda n: -len(rom().files[rom().filenames.idOf(n)]))


def fill(name):
    return name, len(leaves(name))


if __name__ == "__main__":
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 4) // 2)) as pool:
        print(sum(n for _, n in pool.map(fill, names())), "leaves in", CACHE)
    sys.exit(0)
