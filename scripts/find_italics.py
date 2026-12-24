#!/usr/bin/env python3
"""Find the book's italics from the slant of each word on the scan, and mark them in the text.

    python3 scripts/find_italics.py

read_slant.py scores every hOCR word on the scan by how much it leans. A word is italic when it scores HIGH, or LOW
next to an italic word; words the text has in capitals are not (small capitals lean a little). The hOCR's words are
aligned with the settled text of the page (scripts/text.py) so the flags fall on its words, and each run of italic
words becomes a phrase. The phrases are then found, in order, in the page as proofreading/text-notes.md has it, and set
between asterisks.

Writes proofreading/italics.md (| PDF | phrase | found | mark |): a proofreading list. Put `drop` in the last column
of a wrong row, or add a missed phrase with `keep`; a rerun remembers both. And writes proofreading/text-final.md, the
text with its italics: the source of the build.
"""
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SLANT = ROOT / "proofreading" / "readings" / "slant"
SOURCE = ROOT / "proofreading" / "text-notes.md"
LIST = ROOT / "proofreading" / "italics.md"
OUT = ROOT / "proofreading" / "text-final.md"

# On this scan upright words score about 0.8 (few above 1.0), italic about 1.3, with a trough at 1.05-1.15
HIGH, LOW = 1.12, 1.04
LEANING = 1.3
LOW_CAPITAL = 1.0    # italic capitals (W, M, V) lean less
GREEK = re.compile(r"[α-ωΑ-Ωἀ-ῼ]")     # the Greek is upright: its letters lean as they are drawn
TOKEN = re.compile(r"[A-Za-zÀ-žĀ-ſḀ-ỿœæ0-9α-ωἀ-ῼ]+")


def norm(w):
    """For aligning the hOCR's words with the text's: lower case, without accents (ā, š, ū, ö)."""
    return "".join(c for c in unicodedata.normalize("NFKD", w.lower()) if not unicodedata.combining(c))


def slant(pdf):
    f = SLANT / f"{pdf:04d}.tsv"
    if not f.exists():
        return []
    out = []
    for row in f.read_text(encoding="utf-8").splitlines():
        if not row.strip():
            continue                     # a blank page
        sc, x0, y0, x1, y1, w = row.split("\t", 5)
        out.append((None if sc == "-" else float(sc), w))
    return out


def flags(words):
    """Italic flags on (score, token) pairs: high scorers, then fairly high neighbours."""
    n = len(words)
    # capitals are small capitals; "Cf" leans because the note's figure stands in its box; figures are never italic
    # (but a word in capitals that leans far is italic: A.S.P. read as one word, a note's figure read as X before XP.)
    caps = [(t.lstrip("0123456789").isupper() and len(t.lstrip("0123456789")) > 1 and (sc is None or sc < 1.2))
            or t == "Cf" or t.isdigit() or GREEK.search(t) is not None for sc, t in words]
    # a short word in A or W (A, As, We, Awe) leans by its diagonal strokes, and so does a lone a or we: they seed a
    # phrase only when they lean far more
    f = [sc is not None and sc >= (LEANING if t[:1] in "AW" and len(t) <= 3 or t in ("a", "we") else HIGH) and not caps[i]
         for i, (sc, t) in enumerate(words)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            sc = words[i][0]
            low = LOW_CAPITAL if words[i][1][:1].isupper() else LOW
            if f[i] or sc is None or sc < low or caps[i]:
                continue
            if (i and f[i - 1]) or (i + 1 < n and f[i + 1]):
                f[i] = changed = True
    return f


def page_phrases(pdf, text):
    """The italic phrases of a page, in order, as runs of the settled text's tokens."""
    sw = []
    for sc, w in slant(pdf):
        for t in TOKEN.findall(w):
            sw.append((sc, t))
    if not sw:
        return []
    fl = flags(sw)
    # the settled text's tokens, with the words broken at line ends joined
    joined = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    toks = [(m.group(), m.start(), m.end()) for m in TOKEN.finditer(joined)]
    a = [norm(t) for _, t in sw]
    b = [norm(t) for t, _, _ in toks]
    # a hyphenated word is one token in the text but two in the hOCR: let either half carry the flag
    tf = [False] * len(toks)
    sm = SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                tf[j1 + k] = fl[i1 + k]
        elif tag == "replace" and i2 - i1 == j2 - j1:       # misread words, one for one ("Hw" for "Hu")
            for k in range(i2 - i1):
                tf[j1 + k] = fl[i1 + k]
        elif tag == "replace":
            for j in range(j1, j2):
                tf[j] = any(fl[i1:i2]) and all(fl[i1:i2]) and len(b[j]) > 0 and any(
                    b[j].startswith(a[i]) or b[j].endswith(a[i]) for i in range(i1, i2))
    tf = [f and not GREEK.search(t) for f, (t, _, _) in zip(tf, toks)]
    phrases, run = [], []
    for (t, s, e), f in zip(toks, tf):
        if f and not (t.isupper() and len(t) > 1) and not re.fullmatch(r"[IVX]+\.?", t.strip()):   # V's strokes lean
            if run and re.search(r"[.;:!?—)(\"“”]|\n\n", joined[run[-1][2]:s]):   # an italic run stops at a sentence
                phrases.append(run)
                run = []
            run.append((t, s, e))
        elif run:
            phrases.append(run)
            run = []
    if run:
        phrases.append(run)
    # each phrase with the words beside it on the page, to place a short one (as, is, not) where the scan has it
    out = []
    for r in phrases:
        k0 = next(k for k, t in enumerate(toks) if t[1] == r[0][1])
        k1 = k0 + len(r) - 1
        # a note's figure stands against its first word in the settled text (1Note sur …): it is not part of the phrase
        out.append((re.sub(r"^\d+(?=[^\d\s])", "", re.sub(r"\s+", " ", joined[r[0][1]:r[-1][2]])),
                    toks[k0 - 1][0] if k0 else "", toks[k1 + 1][0] if k1 + 1 < len(toks) else ""))
    return out


def phrase_rx(phrase):
    # a word the hOCR reads whole may be hyphenated in the text (Table-Talk)
    parts = ["-?".join(re.escape(c) for c in p) if "-" not in p else re.escape(p) for p in phrase.split(" ")]
    return re.compile(r"(?<![\w*])" + r"(?:\s+|\s*\[\^\d+\]\s*)".join(parts) + r"(?![\w*])")


class _Span:
    """A match's group as a match: start(), end(), group()."""
    def __init__(self, m, g):
        self.m, self.g = m, g

    def start(self):
        return self.m.start(self.g)

    def end(self):
        return self.m.end(self.g)

    def group(self):
        return self.m.group(self.g)


def read_marks():
    marks = {}
    if LIST.exists():
        for row in LIST.read_text(encoding="utf-8").splitlines():
            c = [x.strip() for x in row.strip("|").split("|")]
            if len(c) == 4 and c[0].isdigit() and c[3] in ("drop", "keep"):
                marks[int(c[0]), c[1]] = c[3]
    return marks


# the journals' abbreviations, which the book sets wholly in italic; the slant often misses their first capitals
JOURNAL = re.compile(r"(?<![\w*])\*?(?:(?:Proc|Amer|Am|J|P|A)\*?\.\*? \*?)?S\*?\.\*? \*?P\*?\.\*?(?: \*?R\*?\.\*?)?(?!\w)")


def table_heads(text):
    """A table's headings are italic as set by hand (proofreading/hand.md): no phrase starred within them."""
    def cell(c):
        c = c.strip()
        return f"*{c.replace('*', '')}*" if c.startswith("*") else c.replace("*", "")
    return re.sub(r"(?m)^\{th\} (.*)$", lambda m: "{th} " + " | ".join(cell(c) for c in m.group(1).split("|")), text)


def journals(text):
    out = []
    for line in text.split("\n"):
        def whole(m):
            if "*" not in m.group() or line[:m.start()].count("*") % 2:     # all upright, or within a longer span
                return m.group()
            inner = m.group().replace("*", "")
            if m.group().count("*") % 2:            # a longer span opens here and runs on: it opens with the abbreviation
                return "*" + inner
            return "*" + inner + "*"
        out.append(JOURNAL.sub(whole, line))
    return "\n".join(out)


def whole_italic(text, pattern, wrap):
    """Set each match of pattern (which may hold stray asterisks) in italic by wrap, unless it stands within a longer
    italic span: then it only loses its stray asterisks, keeping the span's opening or closing one."""
    out = []
    for line in text.split("\n"):
        def one(m):
            inner = m.group().replace("*", "")
            inside = line[:m.start()].replace("**", "").count("*") % 2
            odd = m.group().count("*") % 2
            if inside:
                return inner + "*" if odd else inner
            return "*" + inner if odd else wrap(inner)
        out.append(re.sub(pattern, one, line))
    return "\n".join(out)


# pages whose text the layout moved (none here)
MOVED = {}

# italics the slant cannot place, set by hand after checking the scan: (old, new), each found once
BY_HAND = [
    ("say that a + b + c + d = x (mixture)", "say that *a* + *b* + *c* + *d* = *x* (mixture)"),
    ("mixture a + b + c + d = x we", "mixture *a* + *b* + *c* + *d* = *x* we"),
    ("(a + b)² = a² + 2ab + b².", "(*a* + *b*)² = *a*² + 2*ab* + *b*²."),
    ("like A + b + c + d, where b, c and d represent", "like A + *b* + *c* + *d*, where *b*, *c* and *d* represent"),
    ("dominant character a are", "dominant character *a* are"),
    ("with a characters, and b characters, and mixed a and b characters",
     "with *a* characters, and *b* characters, and mixed *a* and *b* characters"),
    ("pure a’s and pure b’s respectively", "pure *a*’s and pure *b*’s respectively"),
    ("pure a’s and b’s and mixed ab’s", "pure *a*’s and *b*’s and mixed *ab*’s"),
    ("Irene, Transvaal,", "*Irene, Transvaal,*"),
]


def main():
    marks = read_marks()
    pages = page_text.load()
    src = SOURCE.read_text(encoding="utf-8")
    parts = re.split(r"(<!-- Page \d+ -->)", src)
    found_by = {int(re.search(r"\d+", parts[k]).group()): None for k in range(1, len(parts), 2)}
    for pdf in found_by:
        found_by[pdf] = page_phrases(pdf, pages.get(pdf, ""))
    for a, b in MOVED.items():
        found_by[b] = found_by[a] + found_by[b]
        found_by[a] = []
    rows, out, found_n, missed = [], [parts[0]], 0, 0
    for k in range(1, len(parts), 2):
        pdf = int(re.search(r"\d+", parts[k]).group())
        body = parts[k + 1]
        found = found_by[pdf]
        phrases = [ph for ph, _, _ in found]
        context = [(prev, nxt) for _, prev, nxt in found]
        phrases += [ph for (p, ph), m in marks.items() if p == pdf and m == "keep" and ph not in phrases]
        context += [("", "")] * (len(phrases) - len(context))
        pos = 0
        for ph, (prev, nxt) in zip(phrases, context):
            mark = marks.get((pdf, ph), "")
            if mark == "drop":
                rows.append((pdf, ph, "", "drop"))
                continue
            if "⟨" in ph:          # a keep with context: only the part in ⟨⟩ is italic
                before, inner, after = re.match(r"(.*)⟨(.*)⟩(.*)", ph).groups()
                hits = [h for h in re.finditer(re.escape(before) + "(" + re.escape(inner) + ")" + re.escape(after), body)]
                if len(hits) != 1:
                    rows.append((pdf, ph, f"{len(hits)} found", mark))
                    missed += 1
                    continue
                a, b = hits[0].span(1)
                body = body[:a] + "*" + body[a:b] + "*" + body[b:]
                found_n += 1
                rows.append((pdf, ph, "", mark))
                continue
            m = None
            if prev or nxt:         # first where the words beside it on the scan stand beside it here
                rx = re.compile((re.escape(prev) + r"\W{1,12}" if prev else "") + "(" + phrase_rx(ph).pattern + ")"
                                + (r"\W{1,12}" + re.escape(nxt) if nxt else ""))
                hits = [h for h in rx.finditer(body)]
                hits = [h for h in hits if h.start(1) >= pos] or hits
                if hits:
                    m = _Span(hits[0], 1)
            if not m:
                m = phrase_rx(ph).search(body, pos)
            if not m:
                m = phrase_rx(ph).search(body)
            if not m and out[-1].count("\n[^") and phrase_rx(ph).search(out[-1]):
                # in a note carried over from the page before: its end is joined to that page
                prev_body = out[-1]
                mm = list(phrase_rx(ph).finditer(prev_body))[-1]
                out[-1] = prev_body[:mm.start()] + "*" + mm.group() + "*" + prev_body[mm.end():]
                found_n += 1
                rows.append((pdf, ph, "", mark))
                continue
            if not m and len(ph.split()) >= 4:
                # a long phrase in a note carried over from a page before: its end is joined to that page's note
                # (a word of it may already stand in asterisks of its own)
                loose = re.compile(r"\*?" + r"\*?\s+\*?".join(re.escape(w) for w in ph.split(" ")) + r"\*?")
                for j in range(len(out) - 1, max(0, len(out) - 6), -2):
                    hits = list(loose.finditer(out[j]))
                    if len(hits) == 1:
                        mm = hits[0]
                        out[j] = out[j][:mm.start()] + "*" + mm.group().replace("*", "") + "*" + out[j][mm.end():]
                        break
                else:
                    hits = []
                if hits:
                    found_n += 1
                    rows.append((pdf, ph, "", mark))
                    continue
            if not m:
                rows.append((pdf, ph, "not found", mark))
                missed += 1
                continue
            body = body[:m.start()] + "*" + m.group() + "*" + body[m.end():]
            pos = m.end() + 2
            found_n += 1
            rows.append((pdf, ph, "", mark))
        out += [parts[k], body]
    text = "".join(out)
    text = re.sub(r"\* +\*", " ", text)              # two phrases side by side: one
    # an abbreviation in italic capitals, which the stop after each letter breaks into phrases: *A. S. P.*, *Proc. S. P. R.*
    text = re.sub(r"\*([A-Z][a-z]{0,6})\*\. (?=\*[A-Z])", r"*\1. *", text)
    while re.search(r"\. \*\*", text):
        text = re.sub(r"\. \*\*", ". ", text)
    text = re.sub(r"\*([^*\n]*?\b[A-Z][a-z]{0,6})\*\.(?=[,;:)])", r"*\1.*", text)
    text = re.sub(r"\*\. \*", ". ", text)       # two italic phrases a stop parts: one (the stop is italic too)
    text = table_heads(journals(text))
    text = re.sub(r"\*\*", "", text)
    # a lone capital initial: upright (W. H. Myers, Mrs. A. V. B.); its strokes lean, and it stands beside italics
    text = re.sub(r"(?<![\w*])\*([A-Z])\*(?=\.)", r"\1", text)
    text = re.sub(r"\b(\w{1,4})\*\. \*(?=[a-z])", r"\1. ", text)     # an abbreviation in italic: op. cit.
    # "a priori" and "a posteriori" are always italic but where they are quoted as words ('a priori'); the slant finds
    # the priori and misses the a
    text = re.sub(r"(?<![‘*\w])a \*(priori|posteriori)\*", r"*a \1*", text)
    text = re.sub(r"(?<![‘*\w])a (priori|posteriori)(?![’*\w])", r"*a \1*", text)
    # an italic phrase that opens a quotation closes after its closing quote: *The Analysis of ‘Tremendum’*
    text = re.sub(r"\*([^*\n]*‘[^’*\n]*)\*’", r"*\1’*", text)
    text = re.sub(r"\*(op\. cit|loc\. cit)\*\.", r"*\1.*", text)      # the stop of op. cit. is italic too
    # a point-instant: its point italic, its instant upright (aA, a₁A)
    text = re.sub(r"(?<![\w*])\*([a-z][₀-₉]?)([A-Z][₀-₉]?)\*(?![\w*])", r"*\1*\2", text)
    for old, new in BY_HAND:
        # the slant may have set some of the letters already: match the phrase with or without its asterisks
        pat = r"\*?" + r"\*?".join(re.escape(c) for c in old) + r"\*?"
        assert len(re.findall(pat, text)) == 1, old
        text = re.sub(pat, lambda m: new, text)
    text = re.sub(r"\*([a-z])\*\.\*([a-z])\*\.", r"*\1.\2.*", text)     # e.g., i.e.: one italic run
    # the book sets i.e. and e.g. in italic throughout, as one run (the slant catches them only in part); a lowercase
    # letter that is a variable, with its primes and subscripts (e₁, e′ₘ, π₂, p₁₂, e″_{E1}), is italic too, and so is a
    # lone t (a moment of time). Neither is touched within a longer italic span.
    text = whole_italic(text, r"(?<![\w*])\*?[iIeE]\*?\.\*?[eg]\*?\.\*?(?![\w])", lambda t: f"*{t}*")
    text = whole_italic(text, r"(?<![\w*’])\*?[a-zπψθ]\*?(?:[′″]\*?)*(?:(?:[₀-₉ₙₘ₊]|_\{[^}*]*\})\*?)+(?![\w])|"
                              r"(?<![\w*’])\*?[a-zπψθ]\*?(?:[′″]\*?)+(?![\w])",
                        lambda t: f"*{t[0]}*{t[1:]}")
    text = whole_italic(text, r"(?<=[ (])[stx](?=[ ,.;:)”])", lambda t: f"*{t}*")
    # the book's lettered points, (a), (b): the letter italic, as printed
    text = re.sub(r"\(\*?([a-e])\*?\)", r"(*\1*)", text)
    def cell(c):
        c = c.strip()
        return f"*{c.replace('*', '')}*" if c.startswith("*") else c.replace("*", "")
    return re.sub(r"(?m)^\{th\} (.*)$", lambda m: "{th} " + " | ".join(cell(c) for c in m.group(1).split("|")), text)


def journals(text):
    out = []
    for line in text.split("\n"):
        def whole(m):
            if "*" not in m.group() or line[:m.start()].count("*") % 2:     # all upright, or within a longer span
                return m.group()
            inner = m.group().replace("*", "")
            if m.group().count("*") % 2:            # a longer span opens here and runs on: it opens with the abbreviation
                return "*" + inner
            return "*" + inner + "*"
        out.append(JOURNAL.sub(whole, line))
    return "\n".join(out)


def whole_italic(text, pattern, wrap):
    """Set each match of pattern (which may hold stray asterisks) in italic by wrap, unless it stands within a longer
    italic span: then it only loses its stray asterisks, keeping the span's opening or closing one."""
    out = []
    for line in text.split("\n"):
        def one(m):
            inner = m.group().replace("*", "")
            inside = line[:m.start()].replace("**", "").count("*") % 2
            odd = m.group().count("*") % 2
            if inside:
                return inner + "*" if odd else inner
            return "*" + inner if odd else wrap(inner)
        out.append(re.sub(pattern, one, line))
    return "\n".join(out)


# pages whose text the layout moved (none here)
MOVED = {}

# italics the slant cannot place, set by hand after checking the scan: (old, new), each found once
BY_HAND = [
    ("say that a + b + c + d = x (mixture)", "say that *a* + *b* + *c* + *d* = *x* (mixture)"),
    ("mixture a + b + c + d = x we", "mixture *a* + *b* + *c* + *d* = *x* we"),
    ("(a + b)² = a² + 2ab + b².", "(*a* + *b*)² = *a*² + 2*ab* + *b*²."),
    ("like A + b + c + d, where b, c and d represent", "like A + *b* + *c* + *d*, where *b*, *c* and *d* represent"),
    ("dominant character a are", "dominant character *a* are"),
    ("with a characters, and b characters, and mixed a and b characters",
     "with *a* characters, and *b* characters, and mixed *a* and *b* characters"),
    ("pure a’s and pure b’s respectively", "pure *a*’s and pure *b*’s respectively"),
    ("pure a’s and b’s and mixed ab’s", "pure *a*’s and *b*’s and mixed *ab*’s"),
    ("Irene, Transvaal,", "*Irene, Transvaal,*"),
]


def main():
    marks = read_marks()
    pages = page_text.load()
    src = SOURCE.read_text(encoding="utf-8")
    parts = re.split(r"(<!-- Page \d+ -->)", src)
    found_by = {int(re.search(r"\d+", parts[k]).group()): None for k in range(1, len(parts), 2)}
    for pdf in found_by:
        found_by[pdf] = page_phrases(pdf, pages.get(pdf, ""))
    for a, b in MOVED.items():
        found_by[b] = found_by[a] + found_by[b]
        found_by[a] = []
    rows, out, found_n, missed = [], [parts[0]], 0, 0
    for k in range(1, len(parts), 2):
        pdf = int(re.search(r"\d+", parts[k]).group())
        body = parts[k + 1]
        found = found_by[pdf]
        phrases = [ph for ph, _, _ in found]
        context = [(prev, nxt) for _, prev, nxt in found]
        phrases += [ph for (p, ph), m in marks.items() if p == pdf and m == "keep" and ph not in phrases]
        context += [("", "")] * (len(phrases) - len(context))
        pos = 0
        for ph, (prev, nxt) in zip(phrases, context):
            mark = marks.get((pdf, ph), "")
            if mark == "drop":
                rows.append((pdf, ph, "", "drop"))
                continue
            if "⟨" in ph:          # a keep with context: only the part in ⟨⟩ is italic
                before, inner, after = re.match(r"(.*)⟨(.*)⟩(.*)", ph).groups()
                hits = [h for h in re.finditer(re.escape(before) + "(" + re.escape(inner) + ")" + re.escape(after), body)]
                if len(hits) != 1:
                    rows.append((pdf, ph, f"{len(hits)} found", mark))
                    missed += 1
                    continue
                a, b = hits[0].span(1)
                body = body[:a] + "*" + body[a:b] + "*" + body[b:]
                found_n += 1
                rows.append((pdf, ph, "", mark))
                continue
            m = None
            if prev or nxt:         # first where the words beside it on the scan stand beside it here
                rx = re.compile((re.escape(prev) + r"\W{1,12}" if prev else "") + "(" + phrase_rx(ph).pattern + ")"
                                + (r"\W{1,12}" + re.escape(nxt) if nxt else ""))
                hits = [h for h in rx.finditer(body)]
                hits = [h for h in hits if h.start(1) >= pos] or hits
                if hits:
                    m = _Span(hits[0], 1)
            if not m:
                m = phrase_rx(ph).search(body, pos)
            if not m:
                m = phrase_rx(ph).search(body)
            if not m and out[-1].count("\n[^") and phrase_rx(ph).search(out[-1]):
                # in a note carried over from the page before: its end is joined to that page
                prev_body = out[-1]
                mm = list(phrase_rx(ph).finditer(prev_body))[-1]
                out[-1] = prev_body[:mm.start()] + "*" + mm.group() + "*" + prev_body[mm.end():]
                found_n += 1
                rows.append((pdf, ph, "", mark))
                continue
            if not m and len(ph.split()) >= 4:
                # a long phrase in a note carried over from a page before: its end is joined to that page's note
                # (a word of it may already stand in asterisks of its own)
                loose = re.compile(r"\*?" + r"\*?\s+\*?".join(re.escape(w) for w in ph.split(" ")) + r"\*?")
                for j in range(len(out) - 1, max(0, len(out) - 6), -2):
                    hits = list(loose.finditer(out[j]))
                    if len(hits) == 1:
                        mm = hits[0]
                        out[j] = out[j][:mm.start()] + "*" + mm.group().replace("*", "") + "*" + out[j][mm.end():]
                        break
                else:
                    hits = []
                if hits:
                    found_n += 1
                    rows.append((pdf, ph, "", mark))
                    continue
            if not m:
                rows.append((pdf, ph, "not found", mark))
                missed += 1
                continue
            body = body[:m.start()] + "*" + m.group() + "*" + body[m.end():]
            pos = m.end() + 2
            found_n += 1
            rows.append((pdf, ph, "", mark))
        out += [parts[k], body]
    text = "".join(out)
    text = re.sub(r"\* +\*", " ", text)              # two phrases side by side: one
    # an abbreviation in italic capitals, which the stop after each letter breaks into phrases: *A. S. P.*, *Proc. S. P. R.*
    text = re.sub(r"\*([A-Z][a-z]{0,6})\*\. (?=\*[A-Z])", r"*\1. *", text)
    while re.search(r"\. \*\*", text):
        text = re.sub(r"\. \*\*", ". ", text)
    text = re.sub(r"\*([^*\n]*?\b[A-Z][a-z]{0,6})\*\.(?=[,;:)])", r"*\1.*", text)
    text = re.sub(r"\*\. \*", ". ", text)       # two italic phrases a stop parts: one (the stop is italic too)
    text = table_heads(journals(text))
    text = re.sub(r"\*\*", "", text)
    # a lone capital initial: upright (W. H. Myers, Mrs. A. V. B.); its strokes lean, and it stands beside italics
    text = re.sub(r"(?<![\w*])\*([A-Z])\*(?=\.)", r"\1", text)
    text = re.sub(r"\b(\w{1,4})\*\. \*(?=[a-z])", r"\1. ", text)     # an abbreviation in italic: op. cit.
    # "a priori" and "a posteriori" are always italic but where they are quoted as words ('a priori'); the slant finds
    # the priori and misses the a
    text = re.sub(r"(?<![‘*\w])a \*(priori|posteriori)\*", r"*a \1*", text)
    text = re.sub(r"(?<![‘*\w])a (priori|posteriori)(?![’*\w])", r"*a \1*", text)
    # an italic phrase that opens a quotation closes after its closing quote: *The Analysis of ‘Tremendum’*
    text = re.sub(r"\*([^*\n]*‘[^’*\n]*)\*’", r"*\1’*", text)
    text = re.sub(r"\*(op\. cit|loc\. cit)\*\.", r"*\1.*", text)      # the stop of op. cit. is italic too
    # a point-instant: its point italic, its instant upright (aA, a₁A)
    text = re.sub(r"(?<![\w*])\*([a-z][₀-₉]?)([A-Z][₀-₉]?)\*(?![\w*])", r"*\1*\2", text)
    for old, new in BY_HAND:
        # the slant may have set some of the letters already: match the phrase with or without its asterisks
        pat = r"\*?" + r"\*?".join(re.escape(c) for c in old) + r"\*?"
        assert len(re.findall(pat, text)) == 1, old
        text = re.sub(pat, lambda m: new, text)
    text = re.sub(r"\*([a-z])\*\.\*([a-z])\*\.", r"*\1.\2.*", text)     # e.g., i.e.: one italic run
    # the book sets i.e. and e.g. in italic throughout, as one run (the slant catches them only in part); a lowercase
    # letter that is a variable, with its primes and subscripts (e₁, e′ₘ, π₂, p₁₂, e″_{E1}), is italic too, and so is a
    # lone t (a moment of time). Neither is touched within a longer italic span.
    text = whole_italic(text, r"(?<![\w*])\*?[iIeE]\*?\.\*?[eg]\*?\.\*?(?![\w])", lambda t: f"*{t}*")
    text = whole_italic(text, r"(?<![\w*’])\*?[a-zπψθ]\*?(?:[′″]\*?)*(?:(?:[₀-₉ₙₘ₊]|_\{[^}*]*\})\*?)+(?![\w])|"
                              r"(?<![\w*’])\*?[a-zπψθ]\*?(?:[′″]\*?)+(?![\w])",
                        lambda t: f"*{t[0]}*{t[1:]}")
    text = whole_italic(text, r"(?<=[ (])[stx](?=[ ,.;:)”])", lambda t: f"*{t}*")
    text = re.sub(r"\*([te])\. (We)\*", r"*\1*. \2", text)        # a variable that ends a sentence
    text = text.replace("*e″_{Em*}", "*e*″_{Em}").replace("Bk. III: Proœm.)", "Bk. III: *Proœm.*)")
    # variables the slant ran together (pp. 50, 448): each in italic, apart
    text = text.replace("conditions *a, b*, c, etc.", "conditions *a*, *b*, *c*, etc.")
    text = text.replace("along *ba, ba*′, and *ba*″", "along *ba*, *ba′*, and *ba″*")
    text = text.replace("*bx, bx*′, and *bx*″", "*bx*, *bx′*, and *bx″*").replace("lines *ab, a′b, a″b*", "lines *ab*, *a′b*, *a″b*")
    # the one footnote (p. 49), whose small type the slant does not score
    text = text.replace("[^1]: (b) It might", "[^1]: (*b*) It might").replace("though certain things seem to have certain",
                                                                           "though certain things *seem* to have certain")
    # the run-in headings set in bold (layout.BOLD_RUN_IN), each at the head of its paragraph
    from layout import BOLD_RUN_IN
    for h in BOLD_RUN_IN:
        pat = re.compile(r"^(\+ )?" + re.escape(h).replace("\\ ", r"\*? \*?") + r"(?= )", re.M)
        text, n = pat.subn(lambda m: (m.group(1) or "") + "**" + h + "**", text, count=1)
        if not n:
            sys.exit(f"BOLD_RUN_IN not found at a paragraph's head: {h!r}")
    OUT.write_text(text, encoding="utf-8")
    LIST.write_text("# Italics found on the scan\n\nBy scripts/find_italics.py from the slant of each word. Mark a wrong "
                    "row `drop`, add a missed phrase as `keep`.\n\n| PDF | phrase | found | mark |\n|---|---|---|---|\n"
                    + "\n".join(f"| {p} | {ph} | {f} | {m} |" for p, ph, f, m in rows) + "\n", encoding="utf-8")
    print(f"{found_n} italic phrases set; {missed} not found in the text")


if __name__ == "__main__":
    main()
