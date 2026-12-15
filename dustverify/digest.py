"""The daily digest (the spec, §8 The daily digest): a note's
leaf, the tree over a day's leaves, a leaf's path to the root, and the root's
OpenTimestamps proof against a Bitcoin header.

Every refusal raises DigestRefusal with the name the spec gives it. A codec
FormatError never leaves this module: each reader maps it to its own refusal.
"""

from . import codec
from .codec import FormatError, H, MAX_INT, Reader

DAY = 86400


class DigestRefusal(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _int(n):
    return isinstance(n, int) and not isinstance(n, bool) and 0 <= n < MAX_INT


# --- leaf, node, root ---------------------------------------------------------

def leaf_hash(checkpoint_hash, note_digest):
    """The digest leaf of a checkpoint hash and a note digest, H(note ‖ signature)."""
    return H(codec.str_("dust.digest-leaf.v0") + checkpoint_hash + note_digest)


def leaf(note, signature, day):
    """A note's leaf in `day`'s digest. The signature is hashed, never verified
    (§5.4.4 Step 4 does that)."""
    try:
        parsed = codec.parse_note(note)
    except FormatError:  # another version's tag included
        raise DigestRefusal("noteMalformed")
    if len(signature) != 64:
        raise DigestRefusal("noteMalformed")
    if parsed["serverTime"] // DAY != day:
        raise DigestRefusal("offDay")
    return leaf_hash(parsed["checkpointHash"], H(note + signature))


def node(left, right):
    return H(codec.str_("dust.digest-node.v0") + left + right)


def root(day, leaf_count, top):
    return H(codec.str_("dust.digest-root.v0") + codec.varint(day) + codec.varint(leaf_count) + top)


# --- the tree -----------------------------------------------------------------

def _levels(leaves):
    """Every level from the leaves up: each pairs left to right, an odd last
    node promoted unchanged, until one node is left."""
    levels = [list(leaves)]
    while len(levels[-1]) > 1:
        below = levels[-1]
        levels.append([node(below[i], below[i + 1]) if i + 1 < len(below) else below[i]
                       for i in range(0, len(below), 2)])
    return levels


def _encode_path(steps):
    return codec.varint(len(steps)) + b"".join(bytes([side]) + sibling for side, sibling in steps)


def tree(day, leaves):
    """The day's distinct leaves sorted bytewise: each leaf's path, in that
    order, and the root over `day`, the leaf count and `top`."""
    ordered = sorted(set(leaves))
    levels = _levels(ordered)
    paths = []
    for index in range(len(ordered)):
        steps, i = [], index
        for level in levels[:-1]:
            sibling = i ^ 1
            if sibling < len(level):  # none where the node is promoted
                steps.append((0x00 if sibling < i else 0x01, level[sibling]))
            i //= 2
        paths.append(_encode_path(steps))
    return paths, root(day, len(ordered), levels[-1][0])


# --- paths --------------------------------------------------------------------

def _read_steps(data):
    r = Reader(data)
    steps = []
    for _ in range(r.varint()):
        side = r.byte()
        if side not in (0x00, 0x01):
            raise DigestRefusal("pathMalformed")
        steps.append((side, r.fixed(32)))
    r.end()
    return steps


def path(day, leaf_count, leaf_value, data):
    """A leaf's path checked against `leafCount`'s shape: (index, root)."""
    if not (_int(day) and _int(leaf_count)) or leaf_count < 1 or len(leaf_value) != 32:
        raise DigestRefusal("pathMalformed")
    try:
        steps = _read_steps(data)
    except FormatError:
        raise DigestRefusal("pathMalformed")
    sizes = [leaf_count]
    while sizes[-1] > 1:
        sizes.append((sizes[-1] + 1) // 2)
    # Read from the top down: a node with two children takes the last unread
    # step, whose side says which child the path goes into; a promoted node
    # takes none. A step missing, or one left over at the leaf, doesn't fit.
    index, unread = 0, len(steps)
    for below in reversed(sizes[:-1]):
        left = 2 * index
        if left + 1 < below:
            if unread == 0:
                raise DigestRefusal("pathMalformed")
            unread -= 1
            index = left + 1 if steps[unread][0] == 0x00 else left
        else:
            index = left
    if unread:
        raise DigestRefusal("pathMalformed")
    h = leaf_value
    for side, sibling in steps:
        h = node(sibling, h) if side == 0x00 else node(h, sibling)
    return index, root(day, leaf_count, h)


# --- the proof ----------------------------------------------------------------

BITCOIN = bytes.fromhex("0588960d73d71901")
MAX_OPS = 1024
MAX_MESSAGE = 4096


def _read_proof(r, message):
    ops = 0
    while True:
        if r.at_end():
            raise DigestRefusal("proofMalformed")  # no attestation, an empty proof included
        # The op count is checked before the op's byte is judged: past the
        # bound only an attestation may stand.
        if ops == MAX_OPS and r.data[r.pos] != 0x00:
            raise DigestRefusal("proofMalformed")
        op = r.byte()
        if op == 0x08:
            message = H(message)
        elif op in (0xF0, 0xF1):
            x = r.bytes_()
            if not x:
                raise DigestRefusal("proofMalformed")
            message = message + x if op == 0xF0 else x + message
            if len(message) > MAX_MESSAGE:
                raise DigestRefusal("proofMalformed")
        elif op == 0x00:
            # Tag and payload are both read before the tag is judged.
            tag, payload = r.fixed(8), r.bytes_()
            if tag != BITCOIN:
                raise DigestRefusal("proofUnsupported")
            height = Reader(payload)
            height.varint()  # read and dropped: a header can't prove its height
            height.end()
            r.end()
            return message
        else:
            raise DigestRefusal("proofUnsupported")
        ops += 1


def read_proof(root_value, proof):
    """The message the proof's ops make of `root`, ending in one Bitcoin
    attestation (the subset §8.3 The proof reads)."""
    try:
        return _read_proof(Reader(proof), root_value)
    except FormatError:
        raise DigestRefusal("proofMalformed")


# --- the header and the stamp -------------------------------------------------

# The pinned maximum target (compact 0x17080000): a header whose own target is
# easier than this is `headerBelowMinimum`.
MAX_TARGET = 2**179


def compact_target(bits):
    """Bitcoin's compact target, or `headerMalformed`: a sign bit set, a
    nonzero mantissa byte landing at bit 256 or above, or a target of 0."""
    exponent, mantissa = bits >> 24, bits & 0x7FFFFF
    if bits & 0x00800000:
        raise DigestRefusal("headerMalformed")
    if exponent >= 3:
        target = mantissa * 256 ** (exponent - 3)
    else:
        target = mantissa >> (8 * (3 - exponent))
    # Each mantissa byte lands on a byte boundary, so one at bit 256 or above
    # is exactly a target of 2^256 or more.
    if target == 0 or target >= 2**256:
        raise DigestRefusal("headerMalformed")
    return target


def below_minimum(target):
    return target > MAX_TARGET


def stamp(root_value, proof, header):
    """The checks in order (the proof, the header's bytes, its work, the pinned
    target, the result), the first failure deciding: {blockTime, blockHash}."""
    result = read_proof(root_value, proof)
    if len(header) != 80:
        raise DigestRefusal("headerMalformed")
    target = compact_target(int.from_bytes(header[72:76], "little"))
    block_hash = H(H(header))
    if int.from_bytes(block_hash, "little") > target:
        raise DigestRefusal("headerWork")
    if below_minimum(target):
        raise DigestRefusal("headerBelowMinimum")
    if result != header[36:68]:
        raise DigestRefusal("proofMismatch")
    return {"blockTime": int.from_bytes(header[68:72], "little"), "blockHash": block_hash[::-1].hex()}
