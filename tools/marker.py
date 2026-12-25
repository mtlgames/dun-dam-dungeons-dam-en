"""Marker texts: every untranslated string becomes its own number plus a ruler, so a screenshot names the string and
shows how far its box draws.

    "3F2.........A.........B....."   3F2 = the string's number in base 36; A, B, C... stand at pixel 60, 120, 180...

A ruler dot-digit column is 6 px. Control codes and printf forms stay at the end of the line.

    python -X utf8 tools/marker.py find 3F2 [...]      the strings with these numbers"""
import re
import string
import sys

import insert
import textcodec

DIGITS = string.digits + string.ascii_uppercase
PRINTF = re.compile(r"%[-0-9]*[a-zA-Z]")
COLUMN = 6
# Single characters the player types from: a marker there would type garbage into the name (docs/re/text.md, Names).
KEYBOARDS = {"myu0_name_entry_004", "myu0_name_entry_005"}


def code36(n):
    out = ""
    while n or len(out) < 3:
        n, d = divmod(n, 36)
        out = DIGITS[d] + out
    return out


def numbers(documents):
    """{entry id: number text} of every string the game shows. Numbers depend only on script/'s order and ids."""
    ids = [e["id"] for d in documents for e in d["entries"] if e["status"] in ("todo", "done")
           and e["box"] not in KEYBOARDS]
    return {ident: code36(i) for i, ident in enumerate(ids)}


def ruler(head, columns):
    """`head`, then a digit per 6 px column and a letter at every tenth."""
    out = head
    for i in range(len(head) + 1, columns + 1):
        out += string.ascii_uppercase[(i // 10 - 1) % 26] if i % 10 == 0 else str(i % 10)
    return out


def common_ruler(head, line):
    """The part of `line` that is `head` and its ruler."""
    n = len(head)
    want = ruler(head, len(line))
    while n < len(line) and line[n] == want[n]:
        n += 1
    return line[:n]


def text(entry, number, font, scale=1.0, columns=0):
    """The marker of one entry: the pixel width of each Japanese line times `scale`, or `columns` ruler columns."""
    if insert.is_name(entry):
        return ruler(number, insert.NAME_LENGTH if columns or scale > 1 else 4)
    lines = []
    for i, line in enumerate(entry["jp"].split("\n")):
        keep = [m[0] for m in textcodec.TOKEN.finditer(line)] + PRINTF.findall(line)
        plain = PRINTF.sub("", textcodec.TOKEN.sub("", line))
        head = number if i == 0 else ""
        want = columns or int(font.width(plain) * scale) // COLUMN
        lines.append(ruler(head, want) + "".join(keep))
    out = "\n".join(lines)
    return out[:entry["max"]] if entry["max"] else out


def main():
    documents = insert.docs()
    want = {a.upper() for a in sys.argv[2:]}
    found = numbers(documents)
    for d in documents:
        for e in d["entries"]:
            if found.get(e["id"]) in want:
                print(found[e["id"]], e["id"], e["box"], repr(e["jp"]), sep="\t")


if __name__ == "__main__":
    main()
