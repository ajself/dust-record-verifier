"""Writes this folder's example files from the corpus, so each can be rebuilt
and compared (tests/test_examples.py does):

    python3 -I examples/build.py

clean.html     an offline share page around one of the corpus's countersigned shares
tampered.html  the same page with one word of the record changed after the fact
keys.json      the corpus's witness key for that share, as a published key file

The key is the corpus's test key, not a published witness key. It signs nothing real.
"""

import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from dustverify import codec, page  # noqa: E402

CASE = "Full: the countersigned notes are exactly the record's, so it reads complete and witnessed in this account"
WAS, NOW = b"Hello world", b"Hello there"


def _case():
    with open(os.path.join(ROOT, "spec", "record.json"), encoding="utf-8") as f:
        return next(c for c in json.load(f)["statements"] if c["name"] == CASE)


def _page(envelope_text, title):
    return ("<!DOCTYPE html>\n<html><head><meta charset=\"utf-8\"><title>%s</title></head><body>\n%s%s</script>\n"
            "</body></html>\n" % (title, page.TAG, base64.b64encode(envelope_text.encode("utf-8")).decode("ascii"))
            ).encode("utf-8")


def _swap(text, was, now):
    """`text` with the one base64 value that decodes to hold `was` holding `now`."""
    for value in text.split('"'):
        try:
            raw = base64.b64decode(value, validate=True)
        except ValueError:
            continue
        if raw.count(was) == 1 and base64.b64encode(raw).decode("ascii") == value:
            return text.replace(value, base64.b64encode(raw.replace(was, now)).decode("ascii"))
    raise ValueError("no value holds %r" % was)


def _tampered(envelope_text):
    """The envelope with one word of its record's first opening changed."""
    carrier = next(json.loads(line)["carrier"] for line in envelope_text.split("\n") if '"type":"record"' in line)
    text = base64.b64decode(carrier).decode("utf-8")
    changed = base64.b64encode(_swap(text, WAS, NOW).encode("utf-8")).decode("ascii")
    return envelope_text.replace(carrier, changed)


def files():
    """{name: bytes} for every file this folder holds besides this one."""
    case = _case()
    keys = [{"backend": "corpus", "keyId": codec.key_id(bytes.fromhex(k)).hex(),
             "publicKey": base64.b64encode(bytes.fromhex(k)).decode("ascii")} for k in case["keys"]]
    return {
        "clean.html": _page(case["text"], "Chapter One"),
        "tampered.html": _page(_tampered(case["text"]), "Chapter One"),
        "keys.json": (json.dumps({"$comment": "The corpus's test key, for the samples beside it. Not a published "
                                              "witness key: it signs nothing real.",
                                  "keys": keys}, indent=2) + "\n").encode("utf-8"),
    }


if __name__ == "__main__":
    for name, data in files().items():
        with open(os.path.join(HERE, name), "wb") as f:
            f.write(data)
