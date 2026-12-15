"""A check's result in plain language: `lines` for the report, `summary` for
its last line. Both read only check.py's result; neither judges it.

The glosses are the spec's own senses of each code (§5.3 Findings and
verdicts, §9.4 Step 7, §9.5 Stamp lines), shortened. A code this file doesn't know is printed as it is.
"""

import datetime

FINDINGS = {
    "altered": "something present doesn't match what it commits to; the record changes from here",
    "incomplete": "a checkpoint, stream, openings row or countersigned note is missing",
    "malformed": "a checkpoint can't be read; the record is damaged from here",
    "unsupportedVersion": "made by a newer version of the format; unverified, never a pass, and not tampering",
    "clockChange": "the device's clock moved backward; not tampering",
    "wordsUnavailable": "words were withheld with no matching redaction in the record",
}
KINDS = {"page": "an offline share page", "envelope": "a share envelope", "record": "a .dustrecord file"}
FORMS = {"full": "the words are included", "shape": "the words are withheld"}
ACCOUNTS = {
    "this": "the witnessed notes are in the sharing account",
    "other": "a witnessed note is in another account",
    "unchecked": "the account wasn't checked",
}
_EPOCH = datetime.datetime(1970, 1, 1)


DAY = "%Y-%m-%d"


def _when(seconds, fmt="%Y-%m-%d %H:%M UTC"):
    """A time as a UTC date, or the number itself past what a date holds."""
    try:
        return (_EPOCH + datetime.timedelta(seconds=seconds)).strftime(fmt)
    except (OverflowError, ValueError):
        return str(seconds)


def _tally(values):
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    return counts


def _counts(values):
    counts = _tally(values)
    return ", ".join("%s %d" % (k, counts[k]) for k in sorted(counts)) or "none"


def _verdicts(values, noun):
    """`3, all witnessed.`, or each verdict's count and what the others are worth."""
    counts = _tally(values)
    if set(counts) == {"witnessed"}:
        return "%d, all witnessed." % counts["witnessed"]
    out = "%s. Only a witnessed %s proves anything about the record." % (
        ", ".join("%d %s" % (counts[k], k) for k in sorted(counts)), noun)
    if "unknownKey" in counts:
        out += "\n  unknownKey: signed under a key this check wasn't given. See --backend and --keys."
    return out


def summary(kind, result):
    v = result["verify"]
    notes = _counts(n["verdict"] for n in v["notes"])
    warned = "; warnings %d" % len(result["warnings"]) if result.get("warnings") else ""
    if kind == "record":
        return "CHECKED: full record %s: %d findings; notes %s%s" % (
            result["record"]["recordId"], len(v["findings"]), notes, warned)
    env = result["envelope"]
    return "CHECKED: %s envelope %s: %d findings; notes %s; stamps %s%s" % (
        env["form"], env["id"], len(v["findings"]), notes, _counts(s["reading"] for s in result["stamps"]), warned)


def lines(kind, result):
    v = result["verify"]
    form = "full" if kind == "record" else result["envelope"]["form"]
    out = []
    if kind == "record":
        rec = result["record"]
        out += ["Read %s (%s)." % (KINDS[kind], FORMS[form]),
                "  record %s, exported %s" % (rec["recordId"], _when(rec["exportedAt"]))]
    else:
        env = result["envelope"]
        # A shape's times are whole UTC days: it gives no time of day (§9.1 The share envelope).
        out += ["Read %s carrying a %s share (%s)." % (KINDS[kind], form, FORMS.get(form, form)),
                "  envelope %s, made %s" % (env["id"], _when(env["madeAt"], *([DAY] if form == "shape" else [])))]
    given = result.get("keys")
    if given:
        out += ["  judged against %d witness key%s: the %s backend's in %s"
                % (given["count"], "" if given["count"] == 1 else "s", given["backend"], given["file"])]
    for w in result.get("warnings") or []:
        out += ["", "Warning: " + w]
    out += [""] + _findings(v["findings"], form, v["statements"])
    out += [""] + _notes(v, form)
    out += [""] + _coverage(v["coverage"])
    if kind == "record":
        out += ["", "Steps 1 to 6 only. A .dustrecord carries no server statements and no stamps, so nothing",
                "here says which notes the record should hold or ties a day to a Bitcoin block."]
    else:
        out += [""] + _statements(v, form)
        out += [""] + _stamps(result["stamps"])
    return out


def _findings(findings, form, statements):
    if not findings:
        checked = ("its chains, openings and lengths check out" if form == "full"
                   else "its chains check out, and with the words withheld nothing else of it can be checked")
        below = "notes" if statements is None else "notes, statements and stamps"
        return ["Findings: none. The record holds together: %s." % checked,
                "  That is the record alone. The %s are read below." % below]
    out = ["Findings: %d. Each names a place in the record and what was found there." % len(findings)]
    for f in findings:
        where = "stream %s" % f["streamId"]
        if f.get("idx") == 0:
            where += ", genesis"
        elif f.get("idx") is not None:
            where += ", checkpoint %d" % f["idx"]
        if f.get("seq") is not None:
            where += ", receipt %d" % f["seq"]
        if f.get("noteId") is not None:
            where += ", note %s" % f["noteId"]
        out.append("  %s at %s" % (f["kind"], where))
    out.append("")
    for kind in sorted({f["kind"] for f in findings}):
        out.append("  %s: %s." % (kind, FINDINGS.get(kind, "a code this checker has no gloss for")))
    if form == "shape" and (statements or {}).get("day") != "valid" \
            and any(f["kind"] == "altered" and f.get("idx") == 0 for f in findings):
        out += ["  A shape share withholds each genesis, and only a valid day summary vouches for one. This",
                "  one's day summary reads %s, so each genesis reads altered whether or not it was changed."
                % (statements or {}).get("day")]
    return out


def _notes(v, form):
    if form == "shape":
        entries = [e["verdict"] for e in (v["statements"] or {}).get("entries", [])]
        if not entries:
            return ["Witness notes: none. A shape share carries no notes, and no day summary's entries stand in."]
        return ["Witness notes: none carried, as in every shape share. The day summary's entries stand in:",
                "  " + _verdicts(entries, "entry")]
    if not v["notes"]:
        return ["Witness notes: none. Nothing here says when any of this existed."]
    return ["Witness notes: " + _verdicts((n["verdict"] for n in v["notes"]), "note"),
            "  A witnessed note is signed by a witness key this check was given and matches a checkpoint",
            "  the chain verified."]


def _coverage(coverage):
    if not coverage:
        return ["Checkpoints: none verified."]
    covered = [e for e in coverage if e["noteId"] is not None]
    out = ["Checkpoints: %d verified, %d of them covered by a witnessed note." % (len(coverage), len(covered))]
    times = sorted(e["serverTime"] for e in covered if e.get("serverTime") is not None)
    days = sorted(e["day"] for e in covered if e.get("serverTime") is None and e.get("day") is not None)
    if times:
        out.append("  The witness signed for them between %s and %s." % (_when(times[0]), _when(times[-1])))
    elif days:
        out.append("  The witness dated them between %s and %s."
                   % (_when(days[0] * 86400, DAY), _when(days[-1] * 86400, DAY)))
    return out


def _statements(v, form):
    st = v["statements"]
    out = ["Server statements:"]
    cs = "  countersignature: %s" % st["countersign"]
    if st["countersign"] == "valid":
        cs += ", signed %s" % _when(st["serverTime"], *([DAY] if form == "shape" else []))
        # The account is compared note by note, so with no witnessed note nothing was compared.
        if any(n["verdict"] == "witnessed" for n in v["notes"]):
            cs += "; %s" % ACCOUNTS.get(st["account"], st["account"])
        if st["extra"]:
            cs += "; %d held that it doesn't name" % len(st["extra"])
    out.append(cs + ".")
    if form == "shape" or st["day"] != "absent":
        out.append("  day summary: %s." % st["day"])
    if st["countersign"] != "valid":
        out.append("  Without a valid countersignature nothing says which notes the record should hold.")
    if "unknownKey" in (st["countersign"], st["day"]):
        out.append("  unknownKey: signed under a key this check wasn't given. See --backend and --keys.")
    return out


def _stamps(stamps):
    if not stamps:
        return ["Stamps: none, and no day is owed one."]
    out = ["Stamps, one line per UTC day:"]
    for s in stamps:
        day = _when(s["day"] * 86400, DAY)
        if s["reading"] == "pending":
            out.append("  %s: pending, no stamp yet." % day)
        elif s["reading"] == "stamped":
            short = sum(1 for n in s["notes"] if n["checkpoint"] != "witnessed")
            # Offline this proves a header with the pinned work, not that the chain holds it.
            line = "  %s: stamped under Bitcoin block header %s (%s), covering %d." % (
                day, s["blockHash"], _when(s["blockTime"]), len(s["notes"]))
            out.append(line + (" %d of them not witnessed, so don't count this day as stamped." % short
                               if short else " All of them witnessed."))
        else:
            out.append("  %s: %s, the stamp doesn't check out." % (day, s["reading"]))
    return out
