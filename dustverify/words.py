"""The word rule (the spec, §6.3 Words), on Unicode 16.0's character
properties, which dustverify/wordtables.py holds.

A word is a maximal run of non-whitespace grapheme clusters that holds a
letter or number, each cluster judged by its first code point, its starter.
"""

from bisect import bisect_right

from .wordtables import ENDS, EXTENDS, LETTER, MASKS, PREPEND, SPACE, STARTS


def classes(cp):
    """The code point's classes, as wordtables' bits."""
    return MASKS[bisect_right(STARTS, cp) - 1]


def code_points(units):
    """UTF-16 units as (unit offset, code point) pairs; an unpaired surrogate
    is a code point of its own."""
    out = []
    i, n = 0, len(units)
    while i < n:
        u = units[i]
        if 0xD800 <= u <= 0xDBFF and i + 1 < n and 0xDC00 <= units[i + 1] <= 0xDFFF:
            out.append((i, 0x10000 + ((u - 0xD800) << 10) + (units[i + 1] - 0xDC00)))
            i += 2
        else:
            out.append((i, u))
            i += 1
    return out


def words(units):
    """Each word's start, the UTF-16 offset of its first unit, in order."""
    out = []
    start = None
    holds = False
    extendable = prepended = False
    for off, cp in code_points(units):
        c = classes(cp)
        joins = not c & ENDS and (prepended or (c & EXTENDS and extendable))
        prepended = bool(c & PREPEND)
        if joins:
            continue
        extendable = not c & ENDS
        if c & SPACE:
            if start is not None and holds:
                out.append(start)
            start, holds = None, False
            continue
        if start is None:
            start = off
        holds = holds or bool(c & LETTER)
    if start is not None and holds:
        out.append(start)
    return out


def count(text):
    """The word count of a Python string (lone surrogates allowed)."""
    from .codec import utf16_units
    return len(words(utf16_units(text)))
