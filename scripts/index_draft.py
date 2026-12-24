"""Draft of the index (PDF 1451–1457, Volume II) in reading order, column by column.

The Archive's hOCR now and then runs a line of the left column on into the right one, so its lines (and the vote's
text, which follows them) can interleave the columns. Here the hOCR's words are placed by their boxes: each page is
split at the gutter, the words of each column are grouped into lines by height, and the columns are read left then
right. Each word is then replaced by the vote's reading where the two line up (the vote corrects the Archive's
misreadings). Output: proofreading/index-draft.md, one printed line to a line, with page markers.
"""
import difflib
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile  # noqa: E402
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INDEX_PAGES = sorted(reconcile.INDEX)


def hocr_words(pdf):
    base = reconcile.volume(pdf)
    page = reconcile.HOCR[base].read_text(encoding="utf-8").split('<div class="ocr_page"')[1:][pdf - base]
    out = []
    for m in re.finditer(r'class="ocrx_word"[^>]*title="bbox (\d+) (\d+) (\d+) (\d+)[^"]*"[^>]*>([^<]*)<', page):
        w = html.unescape(m.group(5)).strip()
        if w:
            out.append((tuple(int(x) for x in m.groups()[:4]), w))
    return out


def gutter(words):
    """The x between the columns: the widest band in the middle third that no word covers."""
    xs = [b for b, _ in words]
    lo, hi = min(b[0] for b in xs), max(b[2] for b in xs)
    best, at = 0, (lo + hi) // 2
    for x in range(lo + (hi - lo) // 3, hi - (hi - lo) // 3, 4):
        if not any(b[0] <= x <= b[2] for b in xs):
            run = 0
            while x + run < hi and not any(b[0] <= x + run <= b[2] for b in xs):
                run += 4
            if run > best:
                best, at = run, x + run // 2
    return at


def column_lines(words):
    """The column's lines: the words taken from left to right, each joining the line whose last word stands nearest
    its height (so a skewed scan's line, which climbs or falls across the column, stays one line)."""
    lines = []
    for b, w in sorted(words, key=lambda t: t[0][0]):
        mid, h = (b[1] + b[3]) / 2, b[3] - b[1]
        near = min(lines, key=lambda l: abs(l["last"] - mid), default=None)
        if near and abs(near["last"] - mid) < 0.6 * h and near["right"] < b[2]:
            near["words"].append((b, w))
            near["last"], near["right"] = mid, b[2]
        else:
            lines.append({"mid": mid, "last": mid, "right": b[2], "words": [(b, w)]})
    lines.sort(key=lambda l: min((b[1] + b[3]) / 2 for b, _ in l["words"][:1]))
    return [" ".join(w for _, w in sorted(l["words"], key=lambda t: t[0][0])) for l in lines]


VISION_BOXES = ROOT / "proofreading" / "readings" / "vision-boxes"
HEAD = re.compile(r"[\dIS^]{2,3}|INDEX|[\dIS^]{2,3} INDEX|INDEX [\dIS^]{2,3}")


def indents(pdf, cols, gutter):
    """For each line of each column, whether it is a turnover line, set in from the column's edge. The hOCR's boxes
    lose a line's first word now and then, so the edge is read from Vision's boxes, matched to the line by its text:
    the hanging indent is about 2 per cent of the page's width."""
    rows = []
    for row in (VISION_BOXES / f"{pdf:04d}.tsv").read_text(encoding="utf-8").splitlines():
        b, t = row.split("\t", 1)
        rows.append((float(b.split()[0]), t))
    import crops
    split = gutter / crops.page_image(pdf).size[0]
    out = []
    for c, lines in enumerate(cols):
        xs = []
        side = [r for r in rows if (r[0] < split) == (c == 0)]
        for l in lines:
            best = max(side, key=lambda r: difflib.SequenceMatcher(None, k(l[:25]), k(r[1][:25])).ratio())
            xs.append(None if HEAD.fullmatch(l) else best[0])
        seen = [x for x in xs if x is not None]
        edge = min(seen) if seen else 0
        body = [l for l, x in zip(lines, xs) if x is not None]
        if seen and sum(x - edge < 0.01 for x in seen) > 0.85 * len(seen) and body and not re.match(r"[A-Z]", body[0]):
            edge -= 0.02                             # a column of turnover lines only (one long entry)
        # an entry begins with a capital (or a quotation mark): a line beginning in lower case or with a figure is
        # always a turnover, whatever box it matched
        out += [x is not None and (x - edge > 0.01 or bool(re.match(r"[a-z0-9(\\;,.-]", l))) for l, x in zip(lines, xs)]
    return out


def k(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    pages = text.load()
    out, prev = [], ""
    for pdf in INDEX_PAGES:
        words = hocr_words(pdf)
        g = gutter(words)
        cols = [[t for t in words if (t[0][0] + t[0][2]) / 2 < g], [t for t in words if (t[0][0] + t[0][2]) / 2 >= g]]
        lines = column_lines(cols[0]) + column_lines(cols[1])
        turned = indents(pdf, [column_lines(cols[0]), column_lines(cols[1])], g)
        voted = pages[pdf].split()
        indent = ["  " if t else "" for t in turned]
        ia = [(i, w) for i, l in enumerate(lines) for w in l.split()]
        sm = difflib.SequenceMatcher(None, [k(w) for _, w in ia], [k(w) for w in voted], autojunk=False)
        new = [[] for _ in lines]
        for op, a1, a2, b1, b2 in sm.get_opcodes():
            if op == "equal" or (op == "replace" and a2 - a1 == b2 - b1):
                for a, b in zip(range(a1, a2), range(b1, b2)):
                    new[ia[a][0]].append(voted[b])
            elif op != "insert":
                for a in range(a1, a2):
                    new[ia[a][0]].append(ia[a][1])
        # an entry begins with a capital after a line that ends with a page reference ("12", "205 n.", "See Cell."); a
        # line in lower case or beginning with a figure, or after a line that breaks off, is a turnover (the boxes
        # place the hanging indent only roughly, so the words decide)
        texts = [" ".join(ws) for ws in new]
        indent = []
        for t in texts:
            if not t or "INDEX" in t or t == str(pdf - 16):     # the running head, the page number
                indent.append("")
                continue
            entry = re.match(r"[A-ZÀ-Ö“‘*]", t) and not t.startswith("See ") and \
                not re.match(r"[\dIlOoS]+(?:-[\dIlOoS]+)?[,;.]", t) and \
                (not prev or re.search(r"(\d|\b[nf]\.|ff\.|\)|\.|\b[IlOS]*[IlO][IlOS]*|\S*\d|\bn)[.)]?\s*$", prev))
            indent.append("" if entry else "  ")
            prev = t
        out.append(f"<!-- Page {pdf} -->\n")
        out += [ind + " ".join(ws) for ind, ws in zip(indent, new) if ws]
        out.append("")
    (ROOT / "proofreading" / "index-draft.md").write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
