<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Anamnesis Edition: Holism and Evolution, by J. C. Smuts, 1926" width="260">
</p>

<h1 align="center">Holism and Evolution</h1>

<p align="center">
  <em>By J. C. Smuts · The Macmillan Company, New York, 1926</em><br>
  An Anamnesis Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/holism-and-evolution/releases/latest/download/Holism.and.Evolution.epub"><b>Anamnesis Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/holism-and-evolution/releases/latest/download/Holism.and.Evolution.pdf"><b>Anamnesis Edition PDF</b></a> ·
  <a href="https://github.com/djstout/holism-and-evolution/releases/latest/download/Holism.and.Evolution.mobi"><b>Kindle MOBI</b></a><br>
  <a href="https://archive.org/download/holismevolution00smut/holismevolution00smut.pdf">Original book (PDF)</a> ·
  <a href="https://github.com/djstout/holism-and-evolution/releases">All releases</a>
</p>

---

*Holism and Evolution* is the book that coined the word "holism". Jan Christiaan Smuts, soldier and statesman of
South Africa, argues that the fundamental factor in the universe is a tendency to make wholes, each more than the sum
of its parts: first the atom, then the cell and the organism, then mind, and at last human personality. He draws on
relativity and the new physics, on Darwin and Bergson, to show matter, life and mind as stages of one creative
evolution, and ends with the universe as a progressive making of wholes. This Anamnesis Edition rebuilds the first
American edition from a scan, so you can read it comfortably on a phone or e-reader, or print it.

## Downloads

### The Anamnesis Edition

| File | Description |
|---|---|
| [**EPUB**](https://github.com/djstout/holism-and-evolution/releases/latest/download/Holism.and.Evolution.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best: the Contents, the notes and the index are links. |
| [**PDF**](https://github.com/djstout/holism-and-evolution/releases/latest/download/Holism.and.Evolution.pdf) | For a computer, or for printing: 373 pages at 6 × 9 inches, with every link working. |
| [**MOBI**](https://github.com/djstout/holism-and-evolution/releases/latest/download/Holism.and.Evolution.mobi) | For a Kindle: its web browser downloads this file straight to the Kindle (a Kindle's browser will not download an EPUB). It reads like the EPUB, with the same links and notes. |

### The original book

| File | Description |
|---|---|
| [**PDF**](https://archive.org/download/holismevolution00smut/holismevolution00smut.pdf) | The book as scanned, page by page. Use it to check anything in this edition. |

It comes from the [Internet Archive's copy](https://archive.org/details/holismevolution00smut), from the library of
the Marine Biological Laboratory, Woods Hole.

## Why this edition

The book is in the public domain, but it is not on Project Gutenberg, Standard Ebooks, Wikisource or Faded Page. There
are only scans, their raw OCR, and commercial e-books.

## What the edition adds

- **The 1926 page numbers.** Each original page is marked, so "go to page" in your reader uses the printed numbers.
- **The Contents, linked.** Every chapter in the Contents is a link to its place.
- **The chapters' Summaries**, set as printed in a smaller type at the head of each chapter.
- **The notes**, each linked to its mark and back.
- **The index, linked.** Every one of its 2,920 page references is a link to that page.
- **The italics.** None of the readings keeps them. They were recovered by measuring the slant of every word on the
  scan; the letters of the algebra were set from the scan by hand.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

## How accurate is it?

No paid OCR was used. The text was read from the scan by free readings: the Internet Archive's OCR of this copy and
of two other scanned copies of the same edition, and Apple Vision's reading of all three. Where
they differ, the reading most of them share was taken, and every place where that did not settle it was checked on
the scan.

- The corrections live in [`scripts/proofreading.py`](scripts/proofreading.py), each checked against the scan. They
  cover misreadings that all the readings shared (the Greek word, the algebra, the first words of chapters set in
  capitals) and the book's one obvious misprint in the text; the index's are in
  [`scripts/index_join.py`](scripts/index_join.py). All are listed in [`proofreading/book-errors.md`](proofreading/book-errors.md)
  with the words as printed.
- Paragraphs, headings, Summaries and notes were laid out from the position of every printed line.
- Every page reference in the index was checked against the words of its page by
  [`scripts/index_check.py`](scripts/index_check.py), and the doubtful ones on the scan.

A misreading that all the readings share can still slip through. Before you quote the book, check the scan: every
page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/holism-and-evolution/issues) with the page number, what the
edition says, and what the scan says. Corrections confirmed against the scan go into the next release.

## Building it yourself

Everything is built from the readings of the scan in `proofreading/readings/` and `original/`, which are never
edited. All corrections live in the scripts and the lists in `proofreading/`, so every change to the text can be
traced.

You'll need Python 3 and Pillow. The PDF needs [WeasyPrint](https://weasyprint.org), and checking needs
[EPUBCheck](https://www.w3.org/publishing/epubcheck/). Remaking the readings of the scan needs macOS (for Apple
Vision), OpenJPEG, and the page images and OCR of the three copies from the Internet Archive (see `scripts/read_scan.py`,
`scripts/read_witnesses.py` and `docs/plan.md`). Their readings and the settled text are already in `proofreading/`, so
the steps from `layout.py` on need none of them.

```sh
python3 scripts/reconcile.py     # the readings compared and settled
python3 scripts/layout.py        # the text laid out from the settled readings and the line geometry
python3 scripts/notes.py         # the footnotes, tied to their marks
python3 scripts/read_slant.py    # the slant of every word on the scan (needs the page images)
python3 scripts/find_italics.py  # the italics, from that slant
python3 scripts/index_draft.py   # the index, column by column, from the scan's word boxes
python3 scripts/index_join.py    # the index, an entry to a line, with its corrections
python3 scripts/index_check.py   # each index reference checked against its page
python3 scripts/build_epub.py    # the EPUB, in a few seconds
python3 scripts/check_epub.py    # XML errors, broken links and leftovers
python3 scripts/build_pdf.py     # the PDF (brew install weasyprint)
epubcheck "build/Holism and Evolution.epub"   # the official validator (brew install epubcheck)
```

### What's where

```
original/        the scan, its OCR (the Internet Archive's hOCR) and its page numbers
artwork/         the cover
scripts/
  read_scan.py         the Apple Vision reading of every page
  read_witnesses.py    Apple Vision's reading of the two other copies
  reconcile.py         the readings compared and settled, word by word (settled.py: the places decided by eye)
  proofreading.py      every correction, checked against the scan
  text.py              the settled text with those corrections, which the other scripts read
  layout.py            paragraphs, headings and notes, from the position of each line
  notes.py             the footnotes
  read_slant.py        measures how much every word on the scan leans
  find_italics.py      turns that into the italics
  index_draft.py       the index's lines, column by column, entries told from their turnovers
  index_join.py        the index, an entry to a line, with the corrections read on the scan
  index_check.py       checks each index reference against the words of its page
  build_epub.py        turns all that into the EPUB
  build_pdf.py         typesets the EPUB as a PDF
  check_epub.py        checks a build and counts known problems
  make_release.py      builds, checks and publishes a GitHub release
  tools/               the Apple Vision helpers the scripts compile
proofreading/    the readings, the settled text, the italics, the index, the book's own mistakes, and the note on
                 the text
docs/            the plan
build/           the EPUB (the PDF is attached to releases instead)
```

## Copyright and sources

**This edition is in the public domain.** The book was published in 1926, so it is in the public domain in the United
States. Smuts died in 1950, so it is in the public domain too in the UK, the EU and other countries that count seventy
years from the author's death.

The scan comes from the [Internet Archive](https://archive.org/details/holismevolution00smut).
