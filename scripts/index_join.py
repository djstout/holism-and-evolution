#!/usr/bin/env python3
"""The index (pp. 347–362, PDF 363–378), an entry to a line, from proofreading/index-draft.md (index_draft.py).

Each entry's turnover lines are joined to it: a word broken at a line end is joined (keeping the hyphen where the book
prints the word with one), and a range broken at its hyphen (13-/14) is kept whole. The readings' misreadings of
figures (I and l for 1, O and o for 0, S for 5) are put right within page references, and the corrections read on
the scan (FIXES) applied. Output: proofreading/index.md, with page markers.

    python3 scripts/index_join.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRAFT = ROOT / "proofreading" / "index-draft.md"
TEXT = ROOT / "proofreading" / "text-final.md"
OUT = ROOT / "proofreading" / "index.md"

# (text as joined, text as printed), each checked on the scan and found once
FIXES = [
    ("Sexual Selection, 13-14, plants and", "Sexual Selection, 13-14; plants and"),
    ("placing and spacing-of atoms", "placing and spacing of atoms"),
    ("137, 138, 30S> 306-7", "137, 138, 305, 306-7"),
    ("143-4, '^S2>i i7S» 180-81", "143-4, 153, 175, 180-81"),
    ("entities, iS7-9> 1705 the Vitalistic", "entities, 157-9, 170; the Vitalistic"),
    ("112, 3273 a form", "112, 327; a form"),
    ("Evolution, 10- II, 132-3", "Evolution, 10-11, 132-3"),
    ("156, i57> 169", "156, 157, 169"),
    ("73 -4> 75;", "73-4, 75;"),
    ("51, $ 6,326,", "51, 56, 326,"),
    ("70-71, 73 \\", "70-71, 73"),
    ("312,^1 314-15", "312, 314-15"),
    ("Relativity > 23;", "Relativity, 23;"),
    ("93, > 94;", "93, 94;"),
    ("98, loij 104, no,", "98, 101, 104, 110,"),
    ("18, no, 111", "18, 110, 111"),
    ("9-1 1", "9-11"),
    ("aim of,5 294", "aim of, 294"),
    ("thef ideal", "the ideal"),
    ("of life and mind, SS, 163-70", "of life and mind, 155, 163-70"),
    ("principles of Life and mind", "principles of life and mind"),
    ("the select! veness", "the selectiveness"),
    ("body-andmind", "body-and-mind"),
    ("19thcentury", "19th-century"),
    ("J^lan vital", "Élan vital"),
    ("Genèral Theory", "General Theory"),
    ("EUmination", "Elimination"),
    ("Phccdo (Plato)", "*Phædo* (Plato)"),
    ("Rontgen", "Röntgen"),
    ("173; i Vitalistic", "173; Vitalistic"),
    # the book's misprints, put right (book-errors.md)
    ("Guelincx, 272", "Geulincx, 272"),
    ("law of, 11-12 13,", "law of, 11-12, 13,"),
    ("Scheiden, 62", "Schleiden, 62"),
    ("Genetics, 563;", "Genetics, 63;"),
    ("never absolute, 25-6: the", "never absolute, 25-6; the"),
    ("Uranium, 41: its", "Uranium, 41; its"),
]

# lines of the draft its rules take wrongly, each checked on the scan: turnover lines that look like entries, and specks
TURNOVERS = {"Mendelism, 194, 195-6; possible"}
SPECKS = {"I"}

DIGITS = str.maketrans("IliІOoSs", "11110055")


def figures(entry):
    """A page reference misread: 1I0, I3S-6, 32I n. A token of figures and look-alikes after a comma, semicolon or
    the entry's opening words, with at least one real figure or two look-alikes, is a page reference."""
    def one(m):
        tok = m.group(2)
        if re.fullmatch(r"[\dIliІOoSs]+(?:-[\dIliІOoSs]+)?", tok) and (re.search(r"\d", tok) or re.search(r"[Il]", tok)):
            return m.group(1) + tok.translate(DIGITS)
        return m.group(0)
    return re.sub(r"([,;] |, |\} )([\dIliІOoSs-]+)(?=[,;.: ]|$)", one, entry)


def main():
    words = set(re.findall(r"\b\w+-\w+\b", TEXT.read_text(encoding="utf-8")))
    out, page = [], None
    for line in DRAFT.read_text(encoding="utf-8").splitlines():
        m = re.match(r"<!-- Page (\d+) -->", line)
        if m:
            out.append(line)
            continue
        if line.strip() in TURNOVERS:
            line = "  " + line.strip()
        if line.strip() in SPECKS:
            continue
        if not line.strip() or "INDEX" in line or re.fullmatch(r"\s*3[4-6][\d^o]", line):
            continue
        if line.startswith("  ") and out and not out[-1].startswith("<!--"):
            t, last = line.strip(), out[-1]
            if last.endswith("-") and re.search(r"\d-$", last) and re.match(r"\d", t):
                out[-1] = last + t                                  # a range broken at its hyphen
            elif last.endswith("-") and re.search(r"[A-Za-z]-$", last):
                a = re.search(r"([\w’]+)-$", last).group(1)
                b = re.match(r"[\w’]+", t).group(0)
                keep = f"{a}-{b}" in words
                out[-1] = last[:-1] + ("-" if keep else "") + t
            else:
                out[-1] = last + " " + t
        elif line.startswith("  "):            # a page opens within an entry: joined, with the page marked within it
            marker, t = out.pop(), line.strip()
            page = re.search(r"\d+", marker).group()
            last = out[-1]
            if re.search(r"[A-Za-z]-$", last):
                b = re.match(r"[\w’]+", t).group(0)
                out[-1] = last[:-1] + b + "{page " + page + "}" + t[len(b):]
            else:
                out[-1] = last + "{page " + page + "} " + t
        else:
            t = line.strip()
            # the first entry of each letter opens in small capitals: ABSOLUTE Values
            out.append(re.sub(r"^([A-Z])([A-Z’]+)\b", lambda m: m.group(1) + m.group(2).lower(), t))
    text = "\n".join(out) + "\n"
    text = re.sub(r"; ;", ";", text)
    text = re.sub(r"(?<=\w) -(?=(?:direction|regulation|physical)\b)", "-", text)     # self -direction
    # the readings take li for U or h now and then: HoUstic, hfe, appHed, universahty
    for a, b in [("HoUstic", "Holistic"), ("hoUstic", "holistic"), ("Hohstic", "Holistic"), ("individuaUty", "individuality"),
                 ("universahty", "universality"), ("appHed", "applied"), ("spht", "split"), ("hfe", "life"),
                 ("developnaents", "developments"), ("Ufe", "Life"), (" «.", " n.")]:
        text = text.replace(a, b)
    text = re.sub(r" ([,;])", r"\1", text)
    text = "\n".join(figures(l) for l in text.splitlines()) + "\n"
    for old, new in FIXES:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    OUT.write_text(text, encoding="utf-8")
    print(OUT.relative_to(ROOT), text.count("\n") - text.count("<!--"), "lines")


if __name__ == "__main__":
    main()
