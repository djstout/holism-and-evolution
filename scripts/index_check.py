#!/usr/bin/env python3
"""Check the index (pp. 347–362) against the text: for each page an entry cites, look for a word of its heading (or
of the sub-entry, for a sub-entry) on that page, or on the pages "ff." covers. A miss is worth a look on the scan; it
is not always a mistake, since an entry can name a matter the page treats in other words.

    python3 scripts/index_check.py     # lists the misses
"""
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX = ROOT / "proofreading" / "index.md"


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def pages():
    """Each page's text, by its printed page."""
    t = TEXT.read_text(encoding="utf-8")
    return {reconcile.printed_page(int(n)): fold(b)
            for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}


def main():
    text = pages()
    src = re.sub(r"<!--.*?-->|\{page \d+\}", "", INDEX.read_text(encoding="utf-8"), flags=re.S)
    misses, refs, head = [], 0, ""
    for line in src.splitlines():
        if not line.strip():
            continue
        if not line.startswith("+ "):                   # an entry (a "+ " line carries one on from the page before)
            words = re.findall(r"[A-Za-zÀ-ž’-]{4,}", re.sub(r"\d.*", "", line.replace("*", "")))
            head = fold(words[0])[:6] if words else ""
        # the entry runs on in parts, each after a semicolon: a reference is checked against the heading and the
        # words of its own part
        for part in line.split(";"):
            words = re.findall(r"[A-Za-zÀ-ž’-]{4,}", re.sub(r"\d", " ", part.replace("*", "")))
            keys = {fold(w)[:6] for w in words[:4]} | {head}
            keys = {k for k in keys if len(k) >= 4} - {"theory", "concep", "relati", "principle"}
            for m in re.finditer(r"(?<![\w.])(\d{1,3})(?:-(\d{1,3}))?(,? (?:ff\.|etc\.))?(?![\w])", part):
                a = int(m.group(1))
                if m.group(2):
                    last = int(m.group(2)) if len(m.group(2)) == len(m.group(1)) else int(m.group(1)[:-len(m.group(2))] + m.group(2))
                else:
                    last = a + 3 if m.group(3) else a
                refs += 1
                if not any(k in text.get(q, "") for q in range(a, last + 1) for k in keys):
                    misses.append(f"{line[:30]} | {part.strip()[:50]}: {m.group(0)}")
    print(f"{refs} references; {len(misses)} where the heading's words aren't found:")
    for x in misses:
        print("  " + x)


if __name__ == "__main__":
    main()
