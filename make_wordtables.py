"""Writes dustverify/wordtables.py, the word rule's character classes, from
the Unicode 16.0.0 character database.

    python3 -I make_wordtables.py UCD_DIR

UCD_DIR holds these files of https://www.unicode.org/Public/16.0.0/ucd/,
flat: DerivedCoreProperties.txt, PropList.txt, DerivedGeneralCategory.txt
(from extracted/) and emoji-data.txt (from emoji/). The classes are the
spec's §6.3 Words, word for word; the module records each file's SHA-256.
"""

import hashlib
import os
import sys

FILES = ("DerivedCoreProperties.txt", "PropList.txt", "DerivedGeneralCategory.txt", "emoji-data.txt")
SERVED = {"DerivedCoreProperties.txt": "DerivedCoreProperties.txt", "PropList.txt": "PropList.txt",
          "DerivedGeneralCategory.txt": "extracted/DerivedGeneralCategory.txt",
          "emoji-data.txt": "emoji/emoji-data.txt"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dustverify", "wordtables.py")

EXTENDS, PREPEND, ENDS, SPACE, LETTER = 1, 2, 4, 8, 16

# The table is drawn from Unicode's data files, so their notice travels with it.
UNICODE_NOTICE = """\
UNICODE LICENSE V3

COPYRIGHT AND PERMISSION NOTICE

Copyright © 1991-2026 Unicode, Inc.

NOTICE TO USER: Carefully read the following legal agreement. BY
DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.

Permission is hereby granted, free of charge, to any person obtaining a
copy of data files and any associated documentation (the "Data Files") or
software and any associated documentation (the "Software") to deal in the
Data Files or Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, and/or sell
copies of the Data Files or Software, and to permit persons to whom the
Data Files or Software are furnished to do so, provided that either (a)
this copyright and permission notice appear with all copies of the Data
Files or Software, or (b) this copyright and permission notice appear in
associated Documentation.

THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
THIRD PARTY RIGHTS.

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
FILES OR SOFTWARE.

Except as contained in this notice, the name of a copyright holder shall
not be used in advertising or otherwise to promote the sale, use or other
dealings in these Data Files or Software without prior written
authorization of the copyright holder.
"""


def spans(*pairs):
    out = set()
    for lo, hi in pairs:
        out.update(range(lo, hi + 1))
    return out


# §6.3's lists, as the spec gives them.
EXTRA_EXTENDS = {0x200D, 0x0E33, 0x0EB3}
NOT_EXTENDS = spans((0x102B, 0x102C), (0x1038, 0x1038), (0x1062, 0x1064), (0x1067, 0x106D), (0x1083, 0x1083),
                    (0x1087, 0x108C), (0x108F, 0x108F), (0x109A, 0x109C), (0x1A61, 0x1A61), (0x1A63, 0x1A64),
                    (0xAA7B, 0xAA7B), (0xAA7D, 0xAA7D), (0x11720, 0x11721))
PREPENDS = spans((0x0600, 0x0605), (0x06DD, 0x06DD), (0x070F, 0x070F), (0x0890, 0x0891), (0x08E2, 0x08E2),
                 (0x0D4E, 0x0D4E), (0x110BD, 0x110BD), (0x110CD, 0x110CD), (0x111C2, 0x111C3),
                 (0x113D1, 0x113D1), (0x1193F, 0x1193F), (0x11941, 0x11941), (0x11A84, 0x11A89),
                 (0x11D46, 0x11D46), (0x11F02, 0x11F02))


def read(path):
    """{property value: set of code points} from one UCD file."""
    props = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            codes, value = (x.strip() for x in line.split(";")[:2])
            lo, _, hi = codes.partition("..")
            props.setdefault(value, set()).update(range(int(lo, 16), int(hi or lo, 16) + 1))
    return props


def main(argv):
    if len(argv) != 1 or not os.path.isdir(argv[0]):
        print(__doc__.strip(), file=sys.stderr)
        return 64
    ucd = argv[0]
    for name in FILES:
        marker = "Emoji Version 16.0 " if name == "emoji-data.txt" else name[:-4] + "-16.0.0.txt"
        with open(os.path.join(ucd, name), encoding="utf-8") as f:
            if marker not in "".join(f.readline() for _ in range(10)):
                print("REFUSED: %s isn't Unicode 16.0.0's" % name, file=sys.stderr)
                return 2
    core, props, gc, emoji = (read(os.path.join(ucd, name)) for name in FILES)

    extends = (gc["Mc"] | core["Grapheme_Extend"] | emoji["Emoji_Modifier"] | EXTRA_EXTENDS) - NOT_EXTENDS
    prepend = PREPENDS - extends
    ends = (gc["Cc"] | gc["Cf"] | gc["Zl"] | gc["Zp"]) - extends - prepend
    space = props["White_Space"]
    letter = core["Alphabetic"] | gc["Nd"] | gc["Nl"] | gc["No"]

    masks = bytearray(0x110000)
    for bit, cps in ((EXTENDS, extends), (PREPEND, prepend), (ENDS, ends), (SPACE, space), (LETTER, letter)):
        for cp in cps:
            masks[cp] |= bit
    starts, values = [0], [masks[0]]
    for cp in range(1, 0x110000):
        if masks[cp] != values[-1]:
            starts.append(cp)
            values.append(masks[cp])

    sums = []
    for name in FILES:
        with open(os.path.join(ucd, name), "rb") as f:
            sums.append("#   %s  %s" % (hashlib.sha256(f.read()).hexdigest(), SERVED[name]))

    def wrapped(items, fmt):
        lines, line = [], "    "
        for item in items:
            text = fmt % item + ", "
            if len(line) + len(text) > 100:
                lines.append(line.rstrip())
                line = "    "
            line += text
        lines.append(line.rstrip())
        return "\n".join(lines)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write('"""The word rule\'s character classes (the spec, §6.3 Words), on Unicode 16.0.0.\n\n'
                "Written by make_wordtables.py; don't edit it by hand. A code point's classes are\n"
                "MASKS[i] for the last STARTS[i] at or below it.\n"
                '"""\n\n'
                "# From these files of https://www.unicode.org/Public/16.0.0/ucd/, by SHA-256:\n"
                + "\n".join(sums) + "\n#\n"
                + "".join(("# " + ln).rstrip() + "\n" for ln in UNICODE_NOTICE.splitlines()) + "\n"
                "EXTENDS, PREPEND, ENDS, SPACE, LETTER = 1, 2, 4, 8, 16\n\n"
                "STARTS = (\n" + wrapped(starts, "0x%X") + "\n)\n\n"
                "MASKS = bytes((\n" + wrapped(values, "%d") + "\n))\n")
    print("Wrote %s: %d ranges." % (os.path.relpath(OUT), len(starts)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
