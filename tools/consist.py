"""Same Japanese, different English: lines the per-batch checks can't compare.

    python -X utf8 tools/consist.py [--min 6] [--group ymdh_event]    each Japanese text with 2+ English versions
    python -X utf8 tools/consist.py --latin                           lines that hold only full-width Latin or signs and
                                                                      have no English: ASCII versions to work/tl/fix_latin.tsv
"""
import argparse
import re
import sys
import unicodedata
from collections import defaultdict

import batches


def latin():
    """`Ａ.ＮＯ！` counts as no Japanese for batches.py, but the font draws its letters full-width."""
    rows = []
    for key, e in batches.index().items():
        jp = batches.TOKEN.sub("", e["jp"])
        if e["status"] == "todo" and not e["en"] and not batches.JAPANESE.search(jp) and jp.strip(batches.BLANK):
            en = unicodedata.normalize("NFKC", e["jp"]).replace("「", '"').replace("」", '"').replace("『", "'").replace("』", "'")
            en = en.replace("―", "--").replace("−", "-").replace("......", "...").replace("”", '"')
            en = "." if en == "。" else en.replace("。", "").rstrip()  # the report sets "。" after a list
            en = re.sub(r"^([A-D])\.(?=\S)", r"\1. ", en)
            if en != e["jp"] and e["box"] not in batches.marker.KEYBOARDS:
                rows.append((key, e["box"], e["jp"], en))
    (batches.TL / "fix_latin.tsv").write_text("".join(f"{r[0]}\t{r[3]}\n" for r in rows), encoding="utf-8", newline="\n")
    for text in sorted({(r[1], r[2], r[3]) for r in rows}):
        print(*text, sep="\t")
    print(len(rows), "rows")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min", type=int, default=6, help="shortest Japanese to compare")
    ap.add_argument("--group", default="", help="only boxes that start so")
    ap.add_argument("--latin", action="store_true")
    a = ap.parse_args()
    if a.latin:
        return latin()
    seen = defaultdict(lambda: defaultdict(list))
    for key, e in batches.index().items():
        if e.get("en") and e["status"] != "data" and e["box"].startswith(a.group) and len(e["jp"]) >= a.min:
            seen[e["jp"]][" ".join(e["en"].replace("\\n", " ").split())].append(key)
    rows = [(jp, ens) for jp, ens in seen.items() if len(ens) > 1]
    for jp, ens in rows:
        print(jp)
        for en, keys in sorted(ens.items(), key=lambda r: -len(r[1])):
            print(f"    {en}   [{len(keys)}: {' '.join(keys[:3])}]")
    print(len(rows), "texts with several versions")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
