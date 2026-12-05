#!/usr/bin/env python3
"""
Shared text folding for artist and album names.

club.py and render_report.py both need to decide when two spellings mean the
same thing. They used to each carry their own version, which drifted: one
expanded "&" to "and" and the other dropped it, so the spreadsheet's
"Love and Hate" scored 0.818 against the report's "Love & Hate" and fell under
the fuzzy threshold. One implementation, used by both, is the fix.
"""

from __future__ import annotations

import re
import unicodedata


def fold(value, drop_articles: tuple[str, ...] = ("the",)) -> list[str]:
    """Reduce a name to comparable lowercase tokens.

    Strips accents, drops parenthetical asides (band attributions, club
    annotations), reads "&" and "+" as the word "and", and removes a leading
    article. Callers join the tokens however they need: underscores for a
    filename slug, spaces for comparison.
    """
    s = unicodedata.normalize("NFKD", str(value))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("’", "'").replace("…", "...")
    s = re.sub(r"\([^)]*\)", " ", s)
    s = s.lower()
    s = re.sub(r"\s*[&+]\s*", " and ", s)
    tokens = re.sub(r"[^a-z0-9]+", " ", s).split()
    while tokens and tokens[0] in drop_articles:
        tokens = tokens[1:]
    return tokens


def slug(value) -> str:
    """Name -> filename stem: mars_volta, of_montreal."""
    return "_".join(fold(value))


def compare_key(value) -> str:
    """Name -> comparison key. Also drops a leading 'a'."""
    return " ".join(fold(value, drop_articles=("the", "a")))
