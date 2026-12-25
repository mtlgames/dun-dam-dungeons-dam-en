"""Disassembly helper for this ROM (RE only).

    python -X utf8 tools/armdis.py dis ADDR [COUNT] [--ov N]  ARM disassembly, literals and strings annotated
    python -X utf8 tools/armdis.py xref ADDR                  literal-pool words and BL calls pointing at ADDR
    python -X utf8 tools/armdis.py func ADDR [--ov N]         from ADDR to the first return

Overlays all load at 0x020AEDC0, so an address there needs --ov (default 6)."""
import struct
import sys

import capstone
import ndspy.rom

import gfx

BASE_OV = 0x020AEDC0


def modules():
    rom = ndspy.rom.NintendoDSRom.fromFile(gfx.ROM)
    mods = {"arm9": (rom.arm9RamAddress, bytes(rom.arm9))}
    for k, o in rom.loadArm9Overlays().items():
        if len(o.data) > 0x100:
            mods[k] = (o.ramAddress, bytes(o.data))
    return mods


def read(mods, addr, ov):
    for key in ("arm9", ov):
        base, data = mods[key]
        if base <= addr < base + len(data):
            return base, data
    return None, None


def note(mods, value, ov):
    base, data = read(mods, value, ov)
    if data is None:
        return ""
    raw = data[value - base:value - base + 60].split(b"\0")[0]
    if len(raw) >= 3:
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            return ""
        if text.isprintable():
            return repr(text)
    return ""


def dis(mods, addr, count, ov, stop_at_return=False):
    base, data = read(mods, addr, ov)
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    for n in range(count):
        off = addr + 4 * n - base
        if off + 4 > len(data):
            break
        word = data[off:off + 4]
        ins = next(md.disasm(word, addr + 4 * n), None)
        if ins is None:
            print(f"{addr + 4 * n:08x}  .word {struct.unpack('<I', word)[0]:08x}")
            continue
        extra = ""
        if ins.mnemonic.startswith("ldr") and "[pc" in ins.op_str:
            disp = int(ins.op_str.split("#")[1].rstrip("]"), 0) if "#" in ins.op_str else 0
            at = ins.address + 8 + disp - base
            value = struct.unpack_from("<I", data, at)[0]
            extra = f"  ; ={value:#010x} {note(mods, value, ov)}"
        print(f"{ins.address:08x}  {ins.mnemonic:8}{ins.op_str}{extra}")
        if stop_at_return and ((ins.mnemonic in ("pop", "ldm") and "pc" in ins.op_str)
                               or (ins.mnemonic == "bx" and ins.op_str == "lr")):
            break


def xref(mods, target):
    for key, (base, data) in mods.items():
        for off in range(0, len(data) - 3, 4):
            w = struct.unpack_from("<I", data, off)[0]
            here = base + off
            if w == target:
                print(key, f"{here:08x} word")
            elif w >> 25 & 7 == 5 and w >> 28 != 15:
                imm = w & 0xFFFFFF
                if here + 8 + 4 * (imm - (imm >> 23 << 24)) == target:
                    print(key, f"{here:08x} {'bl' if w >> 24 & 1 else 'b'}")


def main(argv):
    ov = 6
    if "--ov" in argv:
        i = argv.index("--ov")
        ov = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    cmd, addr = argv[0], int(argv[1], 16)
    mods = modules()
    if cmd == "xref":
        xref(mods, addr)
    else:
        dis(mods, addr, int(argv[2]) if len(argv) > 2 else 200 if cmd == "func" else 40, ov, cmd == "func")


if __name__ == "__main__":
    main(sys.argv[1:])
