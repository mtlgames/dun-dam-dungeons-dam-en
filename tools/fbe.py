"""Containers of this game (docs/re/containers.md): FBE archives, MYU0 record tables and the NDS BIOS
compressions used by .fbec files. `walk()` yields every leaf of the ROM."""
import collections
import heapq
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


def compress_rle(data):
    """NDS BIOS RLE (0x30): greedy runs of 3..130 bytes; matches all 23 ROM streams byte-for-byte."""
    n = len(data)
    if n >= 0x1000000:
        raise ValueError("RLE stream exceeds 24-bit size header")
    out = bytearray([0x30, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF])
    i = 0
    while i < n:
        run = 1
        while i + run < n and run < 130 and data[i + run] == data[i]:
            run += 1
        if run >= 3:
            out.append(0x80 | (run - 3))
            out.append(data[i])
            i += run
        else:
            start = i
            while i < n and i - start < 128:
                r = 1
                while i + r < n and r < 3 and data[i + r] == data[i]:
                    r += 1
                if r >= 3:
                    break
                i += 1
            out.append((i - start) - 1)
            out.extend(data[start:i])
    return bytes(out)


def compress_lz11(data):
    """NDS BIOS LZ11 (0x11): VRAM-safe (disp >= 2) oldest-first greedy longest match; matches all 825 ROM streams."""
    n = len(data)
    if n >= 0x1000000:
        raise ValueError("LZ11 stream exceeds 24-bit size header")
    out = bytearray([0x11, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF])
    i = 0
    max_len = 0x10110
    while i < n:
        flag_pos = len(out)
        out.append(0)
        flags = 0
        for bit in range(7, -1, -1):
            if i >= n:
                break
            best_len = 0
            best_disp = 0
            if i >= 2 and n - i >= 3:
                wstart = i - 0x1000 if i > 0x1000 else 0
                limit = max_len if n - i > max_len else n - i
                # Match length 3 first (oldest position with disp >= 2), then jump to strictly longer matches.
                p = data.find(data[i:i + 3], wstart, i + 1)
                if p != -1:
                    best_len = 3
                    best_disp = i - p
                    while best_len < limit and data[p + best_len] == data[i + best_len]:
                        best_len += 1
                    while best_len < limit:
                        need = best_len + 1
                        p = data.find(data[i:i + need], p + 1, i - 2 + need)
                        if p == -1:
                            break
                        best_len = need
                        best_disp = i - p
                        while best_len < limit and data[p + best_len] == data[i + best_len]:
                            best_len += 1
            if best_len >= 3:
                flags |= 1 << bit
                d = best_disp - 1
                if best_len <= 0x10:
                    out.append(((best_len - 1) << 4) | (d >> 8))
                    out.append(d & 0xFF)
                elif best_len <= 0x110:
                    m = best_len - 0x11
                    out.append(m >> 4)
                    out.append(((m & 0xF) << 4) | (d >> 8))
                    out.append(d & 0xFF)
                else:
                    m = best_len - 0x111
                    out.append(0x10 | (m >> 12))
                    out.append((m >> 4) & 0xFF)
                    out.append(((m & 0xF) << 4) | (d >> 8))
                    out.append(d & 0xFF)
                i += best_len
            else:
                out.append(data[i])
                i += 1
        out[flag_pos] = flags
    return bytes(out)


def compress_huffman4(data):
    """NDS BIOS 4-bit Huffman (0x24); matches both ROM streams byte-for-byte."""
    n = len(data)
    if n >= 0x1000000:
        raise ValueError("Huffman stream exceeds 24-bit size header")
    nibbles = []
    for b in data:
        nibbles.append(b & 0xF)
        nibbles.append(b >> 4)
    freq = collections.Counter(nibbles)
    if not freq:
        freq[0] = 0
        freq[1] = 0
    elif len(freq) == 1:
        freq[next(iter(freq)) ^ 1] = 0
    heap = []
    tie = 0
    for sym, w in freq.items():
        heapq.heappush(heap, (w, tie, sym))
        tie += 1
    while len(heap) > 1:
        w1, _, n1 = heapq.heappop(heap)
        w2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (w1 + w2, tie, (n1, n2)))
        tie += 1
    root = heap[0][2]

    codes = {}

    def walk_codes(node, bits, length):
        if isinstance(node, int):
            codes[node] = (bits, length)
        else:
            walk_codes(node[0], bits << 1, length + 1)
            walk_codes(node[1], (bits << 1) | 1, length + 1)

    walk_codes(root, 0, 0)

    tree = bytearray([0, 0])
    queue = collections.deque([(root, 1)])
    while queue:
        node, idx = queue.popleft()
        left, right = node
        pair_pos = len(tree)
        off = (pair_pos - (idx & ~1) - 2) // 2
        val = off
        if isinstance(left, int):
            val |= 0x80
            tree.append(left)
        else:
            tree.append(0)
        if isinstance(right, int):
            val |= 0x40
            tree.append(right)
        else:
            tree.append(0)
        tree[idx] = val
        if not isinstance(left, int):
            queue.append((left, pair_pos))
        if not isinstance(right, int):
            queue.append((right, pair_pos + 1))
    tree[0] = (len(tree) // 2) - 1

    out = bytearray([0x24, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF])
    out.extend(tree)
    word = 0
    bits_left = 32
    for sym in nibbles:
        code, clen = codes[sym]
        for b in range(clen - 1, -1, -1):
            bits_left -= 1
            if (code >> b) & 1:
                word |= 1 << bits_left
            if bits_left == 0:
                out.extend(struct.pack("<I", word))
                word = 0
                bits_left = 32
    if bits_left < 32:
        out.extend(struct.pack("<I", word))
    return bytes(out)


_ENCODERS = {0x11: compress_lz11, 0x24: compress_huffman4, 0x30: compress_rle}


def compress(data, kind):
    """Compress `data` with NDS BIOS codec `kind` (0x11 LZ11, 0x24 4-bit Huffman, 0x30 RLE)."""
    if kind not in _ENCODERS:
        raise ValueError(f"unsupported compression type {kind:#x}")
    return _ENCODERS[kind](data)


def entries(data):
    """[(offset, size)] of an FBE archive."""
    if data[:4] != FBE_MAGIC:
        raise ValueError("not an FBE archive")
    count = struct.unpack_from("<I", data, 12)[0]
    return [struct.unpack_from("<II", data, 16 + 8 * i) for i in range(count)]


def unpack_fbe(data):
    """(align, [entry bytes]) of an FBE archive."""
    if data[:4] != FBE_MAGIC:
        raise ValueError("not an FBE archive")
    _, align, count = struct.unpack_from("<III", data, 4)
    return align, [data[off:off + size] for off, size in (struct.unpack_from("<II", data, 16 + 8 * i) for i in range(count))]


def pack_fbe(items, align=4):
    """Build an FBE archive from `items`, zero-padding the table and each entry to `align`."""
    if align < 1 or align & (align - 1):
        raise ValueError(f"alignment must be a power of 2, got {align}")

    def pad(buf):
        rem = len(buf) % align
        if rem:
            buf.extend(b"\x00" * (align - rem))

    table = bytearray(16 + 8 * len(items))
    body = bytearray()
    pad(table)
    base = len(table)
    for i, item in enumerate(items):
        off = base + len(body)
        struct.pack_into("<II", table, 16 + 8 * i, off, len(item))
        body.extend(item)
        pad(body)
    total = base + len(body)
    table[:4] = FBE_MAGIC
    struct.pack_into("<III", table, 4, total, align, len(items))
    return bytes(table + body)


def unpack(data):
    """Recursively unpack compressed streams and FBE archives into a tree of tuples."""
    try:
        plain, kind = decompress(data)
        return ("comp", kind, unpack(plain))
    except ValueError:
        pass
    if data[:4] == FBE_MAGIC:
        align, items = unpack_fbe(data)
        return ("fbe", align, [unpack(item) for item in items])
    return ("raw", data)


def pack(node):
    """Inverse of `unpack`: rebuild FBE archives and recompress BIOS streams."""
    tag = node[0]
    if tag == "raw":
        return node[1]
    if tag == "fbe":
        return pack_fbe([pack(child) for child in node[2]], node[1])
    if tag == "comp":
        return compress(pack(node[2]), node[1])
    raise ValueError(f"unknown node tag {tag!r}")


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
