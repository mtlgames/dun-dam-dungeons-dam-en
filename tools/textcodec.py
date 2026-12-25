"""Lossless Shift-JIS (cp932) + Dun-Dam control-code codec.

Guarantees `encode(decode(raw)) == raw` for every byte sequence in the ROM:
- Known control codes (docs/re/text.md):
    ff 00 XX 00          -> {var:XX}         (when byte 3 is 0x00)
    ff 01 AA BB CC DD    -> {ctl:AABBCCDD}
    ff ff AA BB CC       -> {end:AABBCC}     (5-byte span closer in ResultPhase)
- Valid canonical cp932 characters (roundtrip identically through cp932.encode).
- Any non-canonical cp932 sequence, unknown 0xFF byte, or stray control byte
  becomes `[XX]` (matching tools/tbl.py).
- A literal `[XX]` (two hex digits in brackets) or `{var:...}`/`{ctl:...}`/`{end:...}`
  in source bytes has its opening bracket escaped as `[5B]` / `[7B]` so encode
  is strictly inverse to decode.
"""
import re

import fbe

TOKEN = re.compile(r"\{(var|ctl|end):([0-9A-Fa-f]+)\}|\[([0-9A-Fa-f]{2})\]")
LITERAL_BRACE = re.compile(r"\{(?:var|ctl|end):[0-9A-Fa-f]+\}")
LITERAL_HEX_BRACKET = re.compile(r"\[[0-9A-Fa-f]{2}\]")


def decode_bytes(raw: bytes) -> str:
    """Decode raw string bytes (without trailing NUL terminator) into editable text."""
    out = []
    i = 0
    n = len(raw)
    while i < n:
        b = raw[i]
        if b == 0xFF and i + 1 < n and raw[i + 1] in fbe.CODE_LENGTHS:
            sub = raw[i + 1]
            length = fbe.CODE_LENGTHS[sub]
            if i + length <= n:
                chunk = raw[i:i + length]
                if sub == 0x00 and chunk[3] == 0x00:
                    out.append(f"{{var:{chunk[2]:02X}}}")
                    i += length
                    continue
                if sub == 0x01:
                    out.append(f"{{ctl:{chunk[2:].hex().upper()}}}")
                    i += length
                    continue
                if sub == 0xFF:
                    out.append(f"{{end:{chunk[2:].hex().upper()}}}")
                    i += length
                    continue
        if b in (0x0A, 0x0D) or 0x20 <= b <= 0x7E or 0xA1 <= b <= 0xDF:
            ch = bytes((b,)).decode("cp932")
            # Guard against a literal sequence that would parse back as a token.
            if b == 0x5B and LITERAL_HEX_BRACKET.match(raw[i:i + 4].decode("ascii", "ignore")):
                out.append("[5B]")
                i += 1
                continue
            if b == 0x7B and LITERAL_BRACE.match(raw[i:i + 20].decode("ascii", "ignore")):
                out.append("[7B]")
                i += 1
                continue
            out.append(ch)
            i += 1
            continue
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and i + 1 < n:
            pair = bytes(raw[i:i + 2])
            try:
                ch = pair.decode("cp932")
                if ch.encode("cp932") == pair:
                    out.append(ch)
                    i += 2
                    continue
            except UnicodeDecodeError:
                pass
        out.append(f"[{b:02X}]")
        i += 1
    return "".join(out)


def encode_text(text: str) -> bytes:
    """Inverse of `decode_bytes`: encode text + tokens back to raw cp932 + control-code bytes."""
    out = bytearray()
    i = 0
    n = len(text)
    while i < n:
        m = TOKEN.match(text, i)
        if m:
            if m[3] is not None:
                out.append(int(m[3], 16))
            else:
                tag, arg = m[1], m[2]
                data = bytes.fromhex(arg)
                if tag == "var":
                    if len(data) != 1:
                        raise ValueError(f"{{var:{arg}}} needs 1 byte in {text!r}")
                    out.extend((0xFF, 0x00, data[0], 0x00))
                elif tag == "ctl":
                    if len(data) != 4:
                        raise ValueError(f"{{ctl:{arg}}} needs 4 bytes in {text!r}")
                    out.extend((0xFF, 0x01))
                    out.extend(data)
                elif tag == "end":
                    if len(data) != 3:
                        raise ValueError(f"{{end:{arg}}} needs 3 bytes in {text!r}")
                    out.extend((0xFF, 0xFF))
                    out.extend(data)
            i = m.end()
            continue
        out.extend(text[i].encode("cp932"))
        i += 1
    return bytes(out)


def strip_nul(raw: bytes) -> bytes:
    """Return the bytes up to the terminating NUL (skipping zero bytes inside known control codes)."""
    i = 0
    n = len(raw)
    while i < n and raw[i] != 0:
        if raw[i] == 0xFF and i + 1 < n and raw[i + 1] in fbe.CODE_LENGTHS:
            i += fbe.CODE_LENGTHS[raw[i + 1]]
        elif 0x81 <= raw[i] <= 0x9F or 0xE0 <= raw[i] <= 0xFC:
            i += 2
        else:
            i += 1
    return bytes(raw[:i])
