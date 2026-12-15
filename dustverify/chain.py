"""The copy chain, the spec (§5.2 The copy chain).

A record's copy chain starts at its own `recordId`. A genesis that names a
record already reached and has start `copy` with a readable `copyOf` adds the
record its `copyOf` names; this repeats until nothing is added. Each reader
builds the chain from the rows it holds; which geneses may extend it is the
caller's to say (verify admits only one that doesn't stop the walk on its own).
"""

from . import codec
from .codec import FormatError


def genesis_link(g):
    """(recordId, copyOf or None) for a parsed genesis: copyOf only on start
    `copy` with a readable tag 7."""
    copy_of = None
    if g.start == "copy":
        v = codec.ext_value(g.ext, codec.EXT_COPYOF)
        if v is not None:
            try:
                copy_of = codec.dec_copyof(v)
            except FormatError:
                copy_of = None
    return codec.uuid_text(g.recordId), copy_of


def resolves(record, record_id):
    """True when a `from` naming `record_id` resolves within `record`: it names
    this record or one its copy chain reaches. A record without a `chain` (one
    built by hand) reaches itself alone."""
    return record_id in record.get("chain", (record["recordId"],))


def copy_chain(record_id, links):
    """The set of records reached from `record_id` through `links`, each a
    (recordId, copyOf or None) pair."""
    copies = {}
    for rec, copy_of in links:
        if copy_of is not None:
            copies.setdefault(rec, []).append(copy_of)
    reached, todo = {record_id}, [record_id]
    while todo:
        for copy_of in copies.get(todo.pop(), ()):
            if copy_of not in reached:
                reached.add(copy_of)
                todo.append(copy_of)
    return reached
