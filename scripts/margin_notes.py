"""The marginal notes, page by page, checked against the Contents.

The book prints a short gloss in the outer margin beside the paragraph it sums up, and its Contents lists the same
glosses, chapter by chapter, as the chapter's argument. So each note as voted (proofreading/margins-reconciled.md,
with its boxes in proofreading/margin-geometry.tsv) is matched to the words of the Contents: where the two agree the
note stands; where they differ the note is listed in proofreading/margin-review.md to be settled on the scan, and
the reading the scan bears out goes in NOTES below.

    python3 scripts/margin_notes.py     # writes proofreading/margin-notes.md and proofreading/margin-review.md

margin-notes.md has one note to a row: PDF page, printed page, the top of the note in pixels, its text.
"""
import csv
import difflib
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile  # noqa: E402
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEOMETRY = ROOT / "proofreading" / "margin-geometry.tsv"
MARGINS = ROOT / "proofreading" / "margins-reconciled.md"
OUT = ROOT / "proofreading" / "margin-notes.md"
REVIEW = ROOT / "proofreading" / "margin-review.md"

GAP = 70        # pixels between one line's foot and the next one's top that part two notes (a note's pitch is ~40)

# The notes of a page, settled on the scan where the vote and the Contents disagree: PDF page -> its notes, top to
# bottom ([] where what was read is not a note: a speck, a pencil mark, a letter of the text). Each is placed by
# Vision's box for it. Line-end hyphens are resolved as the Contents resolves them.
NOTES = {
    1089: ['‘Minds’ of various levels differ in kind.'],
    1203: ['Thing as synthesis of appearances. Problem III.'],
    1432: ['Deity on the side of goodness.'],
    1181: ['Intensity of sensum intuited.'],
    29: ['Alternative courses.'],
    32: ['‘Enjoyed’ and ‘contemplated.’'],
    259: ['Empirical relations.'],
    286: ['Order and the other categories.'],
    1075: ['Secondary qualities.'],
    1080: ['‘Permanent secondary qualities.’'],
    1180: ['Apprehension of secondary qualities.', 'Intrinsic extension and extent'],
    1259: ['Appreciations arise from the community of minds.'],
    1283: ['Progress in truth.'],
    1287: ['Mental error.'],
    1351: ['Other mistaken criteria.'],
    1395: ['The nature of its object.'],
    1422: ['The approach to deity.'],
    1439: ['Conservation of evil.'],
    1440: ['The problem of evil.'],
    22: [],
    33: ['Acts of mind and appearances of things.'],
    35: ['The object distinct from the mind.'],
    37: ['Introspection is not contemplation.'],
    40: ['Experience of togetherness.'],
    42: ['1. Mind and body.', '2. Range of objects.'],
    43: ['3. Fluidity of every experience.', '4. Enjoyments forms of attention.'],
    46: ['5. Mental acts vary with the object.', 'The cognitive relation not unique.'],
    47: ['Transition to problems of Space and Time.'],
    55: ['Extension and duration.'],
    61: [],
    62: ['Infinity and continuity as comprehended.'],
    68: ['Repetition in Space and Time.'],
    96: ['Relation of the perspectives to one another.'],
    101: ['Absolute Space and Time.'],
    114: ['Mental time part of the same Time as physical Time.'],
    133: ['Memory of objects.'],
    137: ['The act of remembering.'],
    168: ['The spatialising of Time.'],
    172: ['Not different as conceptual and perceptual;'],
    183: ['Relation of the generalisations to empirical Space and Time.'],
    188: ['Absolute and relational Space and Time.'],
    192: [],
    195: ['Mathematics and metaphysics of Space.'],
    203: ['Categories and Qualities.'],
    217: ['Being as union of identity and difference.'],
    229: ['Singular universals.'],
    232: ['Mental dispositions.'],
    233: ['Habits of Space-Time.'],
    253: ['The ‘concrete’ universal.'],
    285: [],
    295: ['Qualities do not interpenetrate.'],
    303: ['Transeunt and immanent causality.'],
    305: ['Cause and effect different.'],
    308: ['Causality a limited relation.'],
    329: ['Comparison with Kant’s doctrine.'],
    356: ['The categories indefinable.'],
    357: ['Space-Time not subject to the categories.'],
    363: ['Categorial and empirical.'],
    1029: ['No parallelism of neural and mental processes.'],
    1045: ['Divided consciousness and the unconscious.'],
    1046: [],
    1051: ['Acquired not by analogy but direct experience.'],
    1059: ['Grounds of this formula.'],
    1061: ['Complexities of detail.'],
    1063: ['Mind a form of Time, not Time a form of mind.'],
    1065: ['Qualities as emergents.'],
    1070: ['Misconceptions superseded.'],
    1085: ['The antithesis of mechanical and vital.'],
    1088: [],
    1092: [],
    1095: ['The problems stated.'],
    1100: [],
    1125: ['(4) The object not dependent on the mind.'],
    1138: ['Mind made up of conations.'],
    1159: ['Secondary qualities and the sense-organs.'],
    1168: ['Cautions against misunderstanding.'],
    1172: ['Causality.'],
    1175: ['Causality as between mind and things.'],
    1197: ['Order of growth of the forms of apprehension.'],
    1207: ['Variations of real appearances: (1) due to position in place and time of percipient;'],
    1214: [],
    1231: ['The source of illusory appearances.'],
    1233: ['Their non-mental character; and how they are possible.'],
    1247: ['Public and private, personal and impersonal, experience.'],
    1256: ['Values arise from amalgamation of mind with objects.'],
    1267: ['Reality and truth.', 'Belief.'],
    1284: ['No degrees of truth or reality; but of perfection.'],
    1285: ['Pragmatism.'],
    1286: ['Mental propositions.'],
    1307: ['Meaning of beauty.', 'Beauty partly real, partly illusory.'],
    1319: ['All values included in truth.'],
    1320: [],
    1335: ['Freedom as determination in enjoyment. Problem V.'],
    1340: ['Lower and higher freedom.'],
    1349: ['Freedom and necessity.'],
    1353: ['Summary of the Empirical Problems.'],
    1385: ['Finite gods and infinite God.'],
    1400: ['Assurance of God and of foreign minds.'],
    1402: ['Religious criteria of the conception of God.', '(1) God greater than man;'],
    1403: ['(2) universal;', '(3) different in quality from man;'],
    1405: ['(4) responsive to man,'],
    1409: ['Theism: its strength,'],
    1429: ['Deity not a value but a quality.'],
}
# The book's misprints in the notes, corrected above (listed in proofreading/book-errors.md)
MISPRINTS = {1172: ("Casuality.", "Causality."), 1175: ("Casuality as", "Causality as")}


def voted():
    """{PDF page: [(top, bottom, text)]} for every note as voted, its lines joined."""
    g = defaultdict(list)
    with GEOMETRY.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            g[int(r["pdf"])].append((int(r["y0"]), int(r["y1"])))
    pages = {int(n): x.split("\n") for n, x in
             re.findall(r"<!-- Page (\d+) -->\n\n(.*?)\n\n---", MARGINS.read_text(encoding="utf-8"), re.S)}
    out = {}
    for p, lines in pages.items():
        boxes = g[p]
        notes = []
        if len(boxes) != len(lines):        # a settled reading broke a line in two: one note, to settle on the scan
            out[p] = [(boxes[0][0], boxes[-1][1], " ".join(l.strip() for l in lines) + " ⟨lines?⟩")]
            continue
        for (y0, y1), l in sorted(zip(boxes, lines)):
            l = l.strip()
            if not l:
                continue
            if notes and y0 - notes[-1][1] < GAP:
                t = notes[-1][2]
                t = t[:-1] + l if t.endswith("-") and re.match(r"[a-z]", l) else t + " " + l
                notes[-1] = (notes[-1][0], y1, t)
            else:
                notes.append((y0, y1, l))
        out[p] = notes
    return out


def contents():
    """The words of each volume's Contents, in order, as one string."""
    pages = text.load()
    vol = {}
    for base, rng in ((0, range(13, 21)), (1000, range(1011, 1020))):
        t = ""
        for p in rng:
            for l in pages.get(p, "").splitlines():
                l = l.strip()
                if re.fullmatch(r"(CHAPTER [IVXL]+|PAGE|CONTENTS|[A-Z][A-Z ,.;:’'-]+)", l):
                    t += " | "
                    continue
                t = t[:-1] + l if t.endswith("-") and re.match(r"[a-z]", l) else t + " " + l
        vol[base] = re.sub(r"\s+", " ", t)
    return vol


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("-", " ")).split()


def letters(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def best(note, words):
    """The run of the Contents' words most like the note, and how alike (0 to 1)."""
    n = norm(note)
    if not n:
        return "", 0.0
    top = ("", 0.0)
    flat = [w for w in words]
    keys = [" ".join(norm(w)) for w in flat]
    for i in range(len(flat)):
        for k in (len(n) - 1, len(n), len(n) + 1, len(n) + 2):
            if k <= 0 or i + k > len(flat):
                continue
            cand = " ".join(x for x in keys[i:i + k] if x)
            r = difflib.SequenceMatcher(None, " ".join(n), cand).ratio()
            if r > top[1]:
                top = (" ".join(flat[i:i + k]), r)
    return top


def page_height(p):
    page = reconcile.HOCR[reconcile.volume(p)].read_text(encoding="utf-8").split('<div class="ocr_page"')[1:][
        p - reconcile.volume(p)]
    return int(re.search(r"bbox \d+ \d+ \d+ (\d+)", page).group(1))


def vision_tops(p):
    """The tops, in the hOCR's pixels, of the notes Vision found in the page's margin."""
    rows = reconcile.vision_rows(p)
    col = reconcile.column([(b[0], b[2]) for b, _ in rows], 1.0)
    rows = sorted(((b, t) for b, t in rows if reconcile.in_part(b[0], b[2], col, 1.0, "margin")
                   and re.search(r"[A-Za-z]{2}", t)), key=lambda r: r[0][1])
    groups, last = [], None
    for b, t in rows:
        if last is None or b[1] - last > 0.02:
            groups.append([b[1], t])
        else:
            groups[-1][1] += " " + t
        last = b[3]
    H = page_height(p)
    return [(int(y * H), t) for y, t in groups]


def place(texts, groups):
    """Each settled note's top: the group Vision read most like it, in order down the page."""
    out, start = [], 0
    for t in texts:
        best = max(range(start, len(groups)), default=None,
                   key=lambda k: difflib.SequenceMatcher(None, letters(t), letters(groups[k][1])).ratio())
        if best is None:
            return None
        out.append(groups[best][0])
        start = best + 1
    return out


def main():
    notes = voted()
    for p, texts in NOTES.items():
        if not texts:
            notes[p] = []
            continue
        tops = place(texts, vision_tops(p)) or place(texts, [(y0, t) for y0, _, t in notes.get(p, [])])
        if not tops:
            sys.exit(f"PDF {p}: {len(texts)} notes settled, but {len(tops)} found by Vision and the vote")
        notes[p] = [(y, y, t) for y, t in zip(tops, texts)]
    # the vote's boxes for the margin are now and then wrong (a note's box taken from another line): each note is
    # placed by the box of Vision's line most like it, where there is one
    for p in notes:
        if p in NOTES:
            continue
        groups = vision_tops(p)
        start, placed = 0, []
        for y0, y1, t in notes[p]:
            k = max(range(start, len(groups)), default=None,
                    key=lambda k: difflib.SequenceMatcher(None, letters(t), letters(groups[k][1])).ratio())
            if k is not None and len(letters(t)) >= 2 and \
                    difflib.SequenceMatcher(None, letters(t), letters(groups[k][1])).ratio() >= 0.6:
                placed.append((groups[k][0], y1, t))
                start = k + 1
            else:
                placed.append((y0, y1, t))
        notes[p] = placed
    cont = {b: c.split() for b, c in contents().items()}
    rows, review = [], []
    for p in sorted(notes):
        for j, (y0, y1, t) in enumerate(notes[p]):
            if len(letters(t)) < 2:          # a speck or a stray mark, not a note
                continue
            if p not in NOTES:
                match, r = best(t, cont[reconcile.volume(p)])
                match = re.sub(r"^[\W\d]*?(?=[A-Za-z(‘“\d])|[\s|•]+$", "", match).rstrip(" .,;:")
                if letters(match) == letters(t):
                    # the same words: a word broken at the line end is set as the Contents sets it (space-time,
                    # but spatialising); the note keeps its own stop
                    form = match[:1].upper() + match[1:] if t[:1].isupper() else match
                    lead = re.match(r"[(‘“]*", t).group(0)
                    form = lead + form[len(re.match(r"[(‘“]*", form).group(0)):]
                    t = form + (t[-1] if t[-1] in ".,;:" else "")
                else:
                    review.append(f"| {p} | {j} | {t} | {match} | {r:.2f} |")
                # the readings take a note's last full stop for a comma: every one of the 33 so read is a stop on
                # the scan (the notes that do end in a comma, running on to the next, are settled in NOTES)
                t = re.sub(r",(’?)$", r".\1", t)
            rows.append(f"| {p} | {reconcile.printed_page(p)} | {y0} | {t} |")
    OUT.write_text("# The marginal notes\n\nBy scripts/margin_notes.py, from the vote, each checked against the "
                   "Contents (and on the scan where the two differ).\n\n| PDF | p. | top | note |\n|---|---|---|---|\n"
                   + "\n".join(rows) + "\n", encoding="utf-8")
    REVIEW.write_text("# Marginal notes the Contents does not bear out word for word\n\nSettle each on the scan (NOTES in "
                      "scripts/margin_notes.py).\n\n| PDF | n | as voted | nearest in the Contents | likeness |\n"
                      "|---|---|---|---|---|\n" + "\n".join(review) + "\n", encoding="utf-8")
    print(len(rows), "notes;", len(review), "to settle on the scan")


if __name__ == "__main__":
    main()
