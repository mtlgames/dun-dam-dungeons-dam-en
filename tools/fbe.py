"""Containers of this game (docs/re/containers.md): FBE archives, MYU0 record tables and the NDS BIOS
compressions used by .fbec files. `walk()` yields every leaf of the ROM."""
import struct

FBE_MAGIC = b"FBE\x10"
MYU_MAGIC = b"MYU0"


def _size(data):
    n = int.from_bytes(data[1:4], "little")
    return (n, 4) if n else (struct.unpack_from("<I", data, 4)[0], 8)


def _lz10(data):
    size, p = _size(data)
    out = bytearray()
    while len(out) < size:
        flags = data[p]
        p += 1
        for bit in range(7, -1, -1):
            if len(out) >= size:
                break
            if flags >> bit & 1:
                n = (data[p] >> 4) + 3
                disp = ((data[p] & 15) << 8 | data[p + 1]) + 1
                p += 2
                _back(out, disp, n)
            else:
                out.append(data[p])
                p += 1
    return bytes(out[:size]), p


def _lz11(data):
    size, p = _size(data)
    out = bytearray()
    while len(out) < size:
        flags = data[p]
        p += 1
        for bit in range(7, -1, -1):
            if len(out) >= size:
                break
            if not flags >> bit & 1:
                out.append(data[p])
                p += 1
                continue
            kind = data[p] >> 4
            if kind == 0:
                n = ((data[p] & 15) << 4 | data[p + 1] >> 4) + 0x11
                disp = ((data[p + 1] & 15) << 8 | data[p + 2]) + 1
                p += 3
            elif kind == 1:
                n = ((data[p] & 15) << 12 | data[p + 1] << 4 | data[p + 2] >> 4) + 0x111
                disp = ((data[p + 2] & 15) << 8 | data[p + 3]) + 1
                p += 4
            else:
                n = kind + 1
                disp = ((data[p] & 15) << 8 | data[p + 1]) + 1
                p += 2
            _back(out, disp, n)
    return bytes(out[:size]), p


def _back(out, disp, n):
    if disp > len(out):
        raise ValueError("back reference before start")
    for _ in range(n):
        out.append(out[-disp])


def _rle(data):
    size, p = _size(data)
    out = bytearray()
    while len(out) < size:
        flag = data[p]
        p += 1
        if flag & 0x80:
            out += data[p:p + 1] * ((flag & 0x7F) + 3)
            p += 1
        else:
            n = (flag & 0x7F) + 1
            out += data[p:p + n]
            p += n
    return bytes(out[:size]), p


def _huffman(data):
    bits = data[0] & 15
    size, p = _size(data)
    tree = p
    p += (data[tree] + 1) * 2
    out = bytearray()
    node, half, word, mask = tree + 1, None, 0, 0
    while len(out) < size:
        if not mask:
            word = struct.unpack_from("<I", data, p)[0]
            p += 4
            mask = 0x80000000
        right = bool(word & mask)
        mask >>= 1
        entry = data[node]
        child = (node & ~1) + (entry & 0x3F) * 2 + 2 + right
        if entry & (0x40 if right else 0x80):
            value = data[child]
            node = tree + 1
            if bits == 8:
                out.append(value)
            elif half is None:
                half = value
            else:
                out.append(half | value << 4)
                half = None
        else:
            node = child
    return bytes(out), p


_CODECS = {0x10: _lz10, 0x11: _lz11, 0x24: _huffman, 0x28: _huffman, 0x30: _rle}


def decompress(data):
    """(plain, type byte). Raises ValueError unless `data` is one whole compressed stream."""
    if len(data) < 5 or data[0] not in _CODECS:
        raise ValueError("not a BIOS compression header")
    try:
        out, used = _CODECS[data[0]](data)
    except (IndexError, struct.error) as e:
        raise ValueError("truncated stream") from e
    if len(out) != _size(data)[0] or not 0 <= len(data) - used < 16:
        raise ValueError("stream does not cover the data")
    return out, data[0]


def entries(data):
    """[(offset, size)] of an FBE archive."""
    if data[:4] != FBE_MAGIC:
        raise ValueError("not an FBE archive")
    count = struct.unpack_from("<I", data, 12)[0]
    return [struct.unpack_from("<II", data, 16 + 8 * i) for i in range(count)]


def records(data):
    """(record size, [record bytes]) of a MYU0 table."""
    if data[:4] != MYU_MAGIC:
        raise ValueError("not a MYU0 table")
    size, count, _ = struct.unpack_from("<III", data, 4)
    return size, [data[16 + i * size:16 + (i + 1) * size] for i in range(count)]


def strings(data):
    """[raw bytes] of a YMDH string table, each with its zero padding. Text ends at `text_of`."""
    if data[:4] != b"YMDH":
        raise ValueError("not a YMDH table")
    count, start = struct.unpack_from("<II", data, 4)
    offs = list(struct.unpack_from(f"<{count}I", data, start)) + [len(data)]
    return [data[a:b] for a, b in zip(offs, offs[1:])]


# Control codes by their second byte: total length (docs/re/text.md).
CODE_LENGTHS = {0x00: 4, 0x01: 6, 0xFF: 5}


def tokens(raw):
    """[str | bytes] up to the terminating NUL: text runs (cp932) and control codes. Codes hold zero bytes,
    so a NUL only ends the string where a character would start."""
    out, i, start = [], 0, 0
    while i < len(raw) and raw[i]:
        if raw[i] == 0xFF:
            n = CODE_LENGTHS[raw[i + 1]]
            if i > start:
                out.append(bytes(raw[start:i]).decode("cp932"))
            out.append(bytes(raw[i:i + n]))
            i += n
            start = i
        else:
            i += 2 if 0x81 <= raw[i] <= 0x9F or 0xE0 <= raw[i] <= 0xFC else 1
    if i > start:
        out.append(bytes(raw[start:i]).decode("cp932"))
    return out


def text_of(raw):
    """The string's bytes without its terminator and padding."""
    return raw[:sum(len(t) if isinstance(t, bytes) else len(t.encode("cp932")) for t in tokens(raw))]


def walk(name, data):
    """(path, plain bytes) of every leaf: compressed streams are unpacked, archives opened."""
    try:
        data, kind = decompress(data)
        name += f"~{kind:02x}"
    except ValueError:
        pass
    if data[:4] == FBE_MAGIC:
        for i, (off, size) in enumerate(entries(data)):
            yield from walk(f"{name}/{i:03d}", data[off:off + size])
    else:
        yield name, data


def rom_leaves(rom):
    """Every leaf of every NitroFS file, then arm9 and the overlays (they are stored uncompressed)."""
    for i, name in enumerate(rom.filenames.files):
        if not name.endswith((".mods", ".sdat", ".NFTR")):
            yield from walk(name, rom.files[rom.filenames.firstID + i])
    yield "arm9", bytes(rom.arm9)
    for k, overlay in sorted(rom.loadArm9Overlays().items()):
        yield f"overlay{k:02d}", bytes(overlay.data)
