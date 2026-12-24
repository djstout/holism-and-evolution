"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page, and
the new keeps its count of lines (layout.py goes by line number).

These are words every reading got wrong the same way, so the vote could not see them, and the book's obvious
misprints (listed in proofreading/book-errors.md and in the note on the text).
"""

PROOFREADING = [
    (31, "Iogical purposive", "logical purposive"),
    (53, "had for * a century", "had for a century"),        # a speck
    (77, "THE atom and", "The atom and"),        # the small capitals that open a chapter's text
    (335, "THIs is not", "This is not"),
    (139, "and x, to represent", "and x₁ to represent"),
    (139, "= x, (whole)", "= x₁ (whole)"),
    (139, "ai + bi + Ci + di = Xi.", "a₁ + b₁ + c₁ + d₁ = x₁."),
    (212, "(a + b) ² =", "(a + b)² ="),
    (227, "like A + 6 +", "like A + b +"),
    (330, "o-co ^ pocru ^ i??,", "σωφροσύνη,"),      # printed σωφροσύμη
    (122, "I. Definite material", "1. Definite material"),
]

CORRECTIONS_1927 = []      # none: no later printing is followed
