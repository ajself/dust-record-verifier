| # | case | steps | expected | actual | result |
|---|---|---|---|---|---|
| 1 | encoding/varint: varint 0 | 1 | `{"hex": "00", "value": 0}` | (same) | PASS |
| 2 | encoding/varint: varint 1 | 1 | `{"hex": "01", "value": 1}` | (same) | PASS |
| 3 | encoding/varint: varint 127 | 1 | `{"hex": "7f", "value": 127}` | (same) | PASS |
| 4 | encoding/varint: varint 128 | 1 | `{"hex": "8001", "value": 128}` | (same) | PASS |
| 5 | encoding/varint: varint 255 | 1 | `{"hex": "ff01", "value": 255}` | (same) | PASS |
| 6 | encoding/varint: varint 300 | 1 | `{"hex": "ac02", "value": 300}` | (same) | PASS |
| 7 | encoding/varint: varint 16383 | 1 | `{"hex": "ff7f", "value": 16383}` | (same) | PASS |
| 8 | encoding/varint: varint 16384 | 1 | `{"hex": "808001", "value": 16384}` | (same) | PASS |
| 9 | encoding/varint: varint 4294967296 | 1 | `{"hex": "8080808010", "value": 4294967296}` | (same) | PASS |
| 10 | encoding/varint: varint 9007199254740991 | 1 | `{"hex": "ffffffffffffff0f", "value": 9007199254740991}` | (same) | PASS |
| 11 | encoding/varintRejects: a redundant zero group | 1 | `"nonMinimalVarint"` | (same) | PASS |
| 12 | encoding/varintRejects: 127 with a redundant group | 1 | `"nonMinimalVarint"` | (same) | PASS |
| 13 | encoding/varintRejects: a continuation with no end | 1 | `"truncated"` | (same) | PASS |
| 14 | encoding/varintRejects: 2^53, one past the JS-safe range | 1 | `"varintOutOfRange"` | (same) | PASS |
| 15 | encoding/varintRejects: nine groups | 1 | `"varintOutOfRange"` | (same) | PASS |
| 16 | encoding/str: empty | 1 | `"00"` | (same) | PASS |
| 17 | encoding/str: ASCII | 1 | `"0444757374"` | (same) | PASS |
| 18 | encoding/str: a combining mark stays unnormalized | 1 | `"0663616665cc81"` | (same) | PASS |
| 19 | encoding/str: a precomposed character | 1 | `"05636166c3a9"` | (same) | PASS |
| 20 | encoding/str: an emoji ZWJ sequence | 1 | `"0bf09f91a9e2808df09f92bb"` | (same) | PASS |
| 21 | encoding/str: CRLF | 1 | `"04610d0a62"` | (same) | PASS |
| 22 | encoding/str: a lone high surrogate becomes U+FFFD | 1 | `"0561efbfbd62"` | (same) | PASS |
| 23 | encoding/str: a lone low surrogate becomes U+FFFD | 1 | `"03efbfbd"` | (same) | PASS |
| 24 | encoding/str: a reversed pair is two U+FFFD | 1 | `"06efbfbdefbfbd"` | (same) | PASS |
| 25 | encoding/str: a valid pair is one scalar | 1 | `"04f09f9880"` | (same) | PASS |
| 26 | encoding/ext: entries given out of order encode ascending | 1 | `"03010105040200000904034d6163"` | (same) | PASS |
| 27 | encoding/ext: no entries | 1 | `"00"` | (same) | PASS |
| 28 | encoding/extRejects: descending tags | 1 | `"extTagsNotAscending"` | (same) | PASS |
| 29 | encoding/extRejects: a duplicate tag | 1 | `"duplicateExtTag"` | (same) | PASS |
| 30 | encoding/extRejects: a value longer than the bytes | 1 | `"truncated"` | (same) | PASS |
| 31 | encoding/extRoundTrip: unknown tags are skipped by length and preserved | 1 | `{"hex": "030904034d61632a04deadbeefac0200", "tags": [9, 42,…` | (same) | PASS |
| 32 | encoding/v5: RFC 4122 v5 over raw bytes: the DNS namespace and "python.org" | - | - | - | OUT OF SCOPE: recorder: id minting (Appendix A.1); a checker never derives an id |
| 33 | encoding/v5: the record namespace over a sheet id's 16 bytes | - | - | - | OUT OF SCOPE: recorder: id minting (Appendix A.1); a checker never derives an id |
| 34 | encoding/derivedId: recordId | - | - | - | OUT OF SCOPE: recorder: derived row and record ids (Appendix A.1); a checker never derives an id |
| 35 | encoding/derivedId: recorderId | - | - | - | OUT OF SCOPE: recorder: derived row and record ids (Appendix A.1); a checker never derives an id |
| 36 | encoding/derivedId: streamRowId | - | - | - | OUT OF SCOPE: recorder: derived row and record ids (Appendix A.1); a checker never derives an id |
| 37 | encoding/derivedId: checkpointId | - | - | - | OUT OF SCOPE: recorder: derived row and record ids (Appendix A.1); a checker never derives an id |
| 38 | encoding/derivedId: noteRowId | - | - | - | OUT OF SCOPE: recorder: derived row and record ids (Appendix A.1); a checker never derives an id |
| 39 | encoding/derivedId: redactedOpeningsRowId | - | - | - | OUT OF SCOPE: recorder: derived row and record ids (Appendix A.1); a checker never derives an id |
| 40 | encoding/uuid: a UUID is its network-order bytes | 1 | `"1e9d7c5b3a2f4d8eb6c10f9e8d7c6b5a"` | (same) | PASS |
| 41 | encoding/fixed: fixed8 is exactly eight raw bytes, no length | 1 | `8` | (same) | PASS |
| 42 | encoding/fixed: fixed32 is exactly 32 raw bytes, no length | 1 | `32` | (same) | PASS |
| 43 | encoding/attest: tag 8's value: a production App Attest key's App ID and environment | 1 | `{"appId": "ABCDE12345.com.example.app", "environment": "pro…` | (same) | PASS |
| 44 | encoding/attest: tag 8's value: a development App Attest key's App ID and environment | 1 | `{"appId": "ABCDE12345.com.example.app.dev", "environment": …` | (same) | PASS |
| 45 | tokenize/tokenize: empty | 3 | `[]` | (same) | PASS |
| 46 | tokenize/tokenize: spaces between words | 3 | `["746865", "20", "636174", "2020", "736174"]` | (same) | PASS |
| 47 | tokenize/tokenize: tabs, CR and LF are one space run | 3 | `["61", "090d0a20", "62", "0a"]` | (same) | PASS |
| 48 | tokenize/tokenize: punctuation stays inside an ASCII run | 3 | `["646f6e27742c", "20", "73746f702e"]` | (same) | PASS |
| 49 | tokenize/tokenize: an ASCII run of exactly 64 bytes | 3 | `["616161616161616161616161616161616161616161616161616161616…` | (same) | PASS |
| 50 | tokenize/tokenize: an ASCII run of 70 bytes is cut at 64 | 3 | `["626262626262626262626262626262626262626262626262626262626…` | (same) | PASS |
| 51 | tokenize/tokenize: an ASCII run of 129 bytes | 3 | `["636363636363636363636363636363636363636363636363636363636…` | (same) | PASS |
| 52 | tokenize/tokenize: accented Latin is one token per code point | 3 | `["636166", "c3a9", "20", "6372", "c3a8", "6d65"]` | (same) | PASS |
| 53 | tokenize/tokenize: a combining mark is its own token | 3 | `["63616665", "cc81"]` | (same) | PASS |
| 54 | tokenize/tokenize: CJK | 3 | `["e69bb8", "e3818f", "e4baba"]` | (same) | PASS |
| 55 | tokenize/tokenize: emoji and a ZWJ | 3 | `["f09f91a9", "e2808d", "f09f92bb", "21"]` | (same) | PASS |
| 56 | tokenize/tokenize: mixed text | 3 | `["48692c", "20", "e4b896", "e7958c", "21", "20", "6f6b", "0…` | (same) | PASS |
| 57 | tokenize/tokenize: a stray continuation byte stands alone | 3 | `["61", "80", "62"]` | (same) | PASS |
| 58 | tokenize/tokenize: a truncated lead byte takes only what is left | 3 | `["61", "e69b"]` | (same) | PASS |
| 59 | tokenize/tokenize: a lead byte of 0xF8 or above stands alone | 3 | `["f8", "41", "ff"]` | (same) | PASS |
| 60 | seal/emptySeal: the empty seal | 3 | `"bcf804235fe8054dddd6da76fd3cd0cee540dc595890535871c755dc91…` | (same) | PASS |
| 61 | seal/seal: one token | 3 | `{"leaves": ["14fcfefda82bb27c6d992640dd25e67df083f2614a961d…` | (same) | PASS |
| 62 | seal/seal: many tokens | 3 | `{"leaves": ["410ef3002038a3c494e70d3f3420e9a194176e0b7a94cf…` | (same) | PASS |
| 63 | seal/seal: non-ASCII tokens | 3 | `{"leaves": ["14fc661d0c4ec9b2e274a8c7da0664813956707bb491d0…` | (same) | PASS |
| 64 | seal/seal: a sealed label | 3 | `{"leaves": ["b62a2151e09e4886071b7eb4f03186790d7e10391b65bd…` | (same) | PASS |
| 65 | receipt/receipt: typed | 2 | `{"blindLength": 0, "hash": "d46f2d80f82028a3178d705ad45720a…` | (same) | PASS |
| 66 | receipt/receipt: dictated | 2 | `{"blindLength": 0, "hash": "ca9ac08973a6075c3b7fa5776c965fd…` | (same) | PASS |
| 67 | receipt/receipt: text-replacement | 2 | `{"blindLength": 0, "hash": "4900269dd09b49212a024fcea0a3f36…` | (same) | PASS |
| 68 | receipt/receipt: pasted | 2 | `{"blindLength": 0, "hash": "bd22c0827e4af60f7df9269e26ca1e0…` | (same) | PASS |
| 69 | receipt/receipt: moved, with source and inherit | 2 | `{"blindLength": 0, "hash": "1b1a40b1803b3379dd4fb5a7a4eb7f4…` | (same) | PASS |
| 70 | receipt/receipt: translated, with inherit summing to del | 2 | `{"blindLength": 0, "hash": "f8bc63aa33e2c2d705dd884e509dd4e…` | (same) | PASS |
| 71 | receipt/receipt: moved whose inherit doesn't cover insLen | 2 | `{"blindLength": 0, "hash": "b08f04611a650295d0fb2d60690921f…` | (same) | PASS |
| 72 | receipt/receipt: undo | 2 | `{"blindLength": 16, "hash": "b5eade8711d6d9c2350055e2d74063…` | (same) | PASS |
| 73 | receipt/receipt: redo | 2 | `{"blindLength": 0, "hash": "97b3ca22055f9bbd9dda5fa762fd93c…` | (same) | PASS |
| 74 | receipt/receipt: find-replace | 2 | `{"blindLength": 0, "hash": "ac4ac5652b52d3f8167347c9fc076f0…` | (same) | PASS |
| 75 | receipt/receipt: restored, with version | 2 | `{"blindLength": 0, "hash": "70f7f6c3257a86711489775a542e818…` | (same) | PASS |
| 76 | receipt/receipt: imported | 2 | `{"blindLength": 0, "hash": "3cc4ce4764673c7391cc6b089909a8c…` | (same) | PASS |
| 77 | receipt/receipt: forked, with source and inherit | 2 | `{"blindLength": 0, "hash": "789e665aeac6cb017749aec8ee045c5…` | (same) | PASS |
| 78 | receipt/receipt: arrived, embedded, with from | 2 | `{"blindLength": 0, "hash": "ea8008e0327437811d2e29aac760dce…` | (same) | PASS |
| 79 | receipt/receipt: arrived by reference: emptySeal, blinded | 2 | `{"blindLength": 16, "hash": "ac65b16cb12a58c76f917a4427d205…` | (same) | PASS |
| 80 | receipt/receipt: changed-outside | 2 | `{"blindLength": 0, "hash": "3198f3500b45ccd8c31a95739fb1ade…` | (same) | PASS |
| 81 | receipt/receipt: baseline | 2 | `{"blindLength": 0, "hash": "7da9874b57bf16735cf856a3ceea22b…` | (same) | PASS |
| 82 | receipt/receipt: seeded | 2 | `{"blindLength": 0, "hash": "1f47f884e0fb8099dc833b580b66c70…` | (same) | PASS |
| 83 | receipt/receipt: unrecorded, carrying a trimmed diff | 2 | `{"blindLength": 0, "hash": "3c327fd0558f18ac1fa8a3e78188f57…` | (same) | PASS |
| 84 | receipt/receipt: redact: wordless, blinded, with targets | 2 | `{"blindLength": 16, "hash": "da0c29eca20f07dd30e479a156108a…` | (same) | PASS |
| 85 | receipt/receipt: label: seals its words, insLen 0 | 2 | `{"blindLength": 0, "hash": "96eca873d7e8802eaae96fbaff49d31…` | (same) | PASS |
| 86 | receipt/receipt: a pure delete is wordless and blinded | 2 | `{"blindLength": 16, "hash": "08b53773de4a1bf0802a0ac51c4e57…` | (same) | PASS |
| 87 | receipt/receipt: insLen counts UTF-16 units across surrogate pairs | 2 | `{"blindLength": 0, "hash": "069c090577c5826dec87541b81b6b94…` | (same) | PASS |
| 88 | receipt/receipt: an unknown kind still encodes | 2 | `{"blindLength": 0, "hash": "9548d52366d15446091cf84a4733e8f…` | (same) | PASS |
| 89 | receipt/receipt: an unknown ext tag is carried | 2 | `{"blindLength": 0, "hash": "788ddb0d0dba0d9d3dad87d5bb2306f…` | (same) | PASS |
| 90 | receipt/receipt: large varints | 2 | `{"blindLength": 0, "hash": "9a20c35373ff3be132568ba996e5b7c…` | (same) | PASS |
| 91 | coalesce/coalesce: typing at 30 wpm across second boundaries | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 92 | coalesce/coalesce: typing at 90 wpm across second boundaries | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 93 | coalesce/coalesce: backspace inside the window | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 94 | coalesce/coalesce: backspace past the window, then past the op's start | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 95 | coalesce/coalesce: forward-delete | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 96 | coalesce/coalesce: select-and-retype | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 97 | coalesce/coalesce: IME composition over 3 s is one receipt | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 98 | coalesce/coalesce: a save during composition closes the op with the uncommitted input in it | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 99 | coalesce/coalesce: autocorrect inside the window | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 100 | coalesce/coalesce: a kind change mid-window | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 101 | coalesce/coalesce: non-contiguous edits in one second | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 102 | coalesce/coalesce: a slice through a surrogate pair | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 103 | coalesce/coalesce: a delete ending inside a pair starts its own op | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 104 | coalesce/coalesce: an insertion between the halves of a pair starts its own op | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 105 | coalesce/coalesce: replacing only the low half with a matching one stays exact | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 106 | coalesce/coalesce: replacing only the high half with a matching one stays exact | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 107 | coalesce/coalesce: a delete that joins two pairs' outer halves stays exact | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 108 | coalesce/coalesce: a delete joining a pair across the op's end starts its own op | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 109 | coalesce/coalesce: an edit after a split pair stays in step | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 110 | coalesce/coalesce: a two-unit insertion between a pair's halves that completes both stays exact | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 111 | coalesce/coalesce: a two-unit insertion between a pair's halves that completes neither starts its own op | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 112 | coalesce/coalesce: a CM6 multi-change transaction, positions from fromB | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 113 | coalesce/coalesce: paste then undo | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 114 | coalesce/coalesce: a flush mid-window | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 115 | coalesce/coalesce: seqs are assigned at the cut | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 116 | coalesce/coalesce: a typo fixed inside one second leaves no trace | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 117 | coalesce/coalesce: an empty edit is ignored | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 118 | coalesce/coalesce: an edit with ext never merges, nor does one into an op that has one | - | - | - | OUT OF SCOPE: recorder: coalescing edits into receipts (Appendix A.2) |
| 119 | checkpoint/cut: minute rollover | - | - | - | OUT OF SCOPE: recorder: the cut rule (Appendix A.3) |
| 120 | checkpoint/cut: a clock stepping back closes on the different minute, unclamped | - | - | - | OUT OF SCOPE: recorder: the cut rule (Appendix A.3) |
| 121 | checkpoint/cut: the minute-end timer closes 5 s after the minute ends | - | - | - | OUT OF SCOPE: recorder: the cut rule (Appendix A.3) |
| 122 | checkpoint/cut: a leave mid-minute, then a return inside the same minute | - | - | - | OUT OF SCOPE: recorder: the cut rule (Appendix A.3) |
| 123 | checkpoint/cut: lenAfter follows del and insLen | - | - | - | OUT OF SCOPE: recorder: the cut rule (Appendix A.3) |
| 124 | checkpoint/minuteCommit: a minute commitment | 2 | `"d16515d74276f83778824b05a322fb71f5b80bac96bfcdf0d4e8cbf5bf…` | (same) | PASS |
| 125 | checkpoint/minuteCommit: minute zero | 2 | `"db3f3ebf733fa93737615bc9eee707405e627b3a07a44b655e6f7cf9d2…` | (same) | PASS |
| 126 | checkpoint/checkpoint: one checkpoint's hash input and hash | 2 | `{"hash": "62ed24b9327449a7fc9fec3e1cf5e0470aadbfd3a41e8814e…` | (same) | PASS |
| 127 | checkpoint/chain: a genesis and three checkpoints chained by hash | 2 | `{"checkpoints": [{"firstSeq": 1, "hash": "62ed24b9327449a7f…` | (same) | PASS |
| 128 | checkpoint/verify: shape-only verification: no minutes, no bodies, no openings | 1-6 | `{"coverage": [{"idx": 1, "minute": null, "noteId": "0d0e0f1…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 129 | checkpoint/verify: shape-only verification catches an altered receipt hash | 1-6 | `{"coverage": [{"idx": 1, "minute": null, "noteId": null, "s…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 130 | openings/opening: no words | 3 | `{"hex": "00", "seal": "bcf804235fe8054dddd6da76fd3cd0cee540…` | (same) | PASS |
| 131 | openings/opening: full | 3 | `{"hex": "01532e1eae7df047dbd01181a2462e0f1c1374686520717569…` | (same) | PASS |
| 132 | openings/opening: full, with one word changed | 3 | `{"hex": "01532e1eae7df047dbd01181a2462e0f1c1374686520717569…` | (same) | PASS |
| 133 | openings/opening: partial: the first run | 3 | `{"hex": "0207000103483eeb5a2b8640732946c98317c649483d427f84…` | (same) | PASS |
| 134 | openings/opening: partial: a middle run | 3 | `{"hex": "020501029fa1bdc134ddcf46e6cd6216a2c1f221727fc39536…` | (same) | PASS |
| 135 | openings/opening: partial: the last run | 3 | `{"hex": "020701029fa1bdc134ddcf46e6cd6216a2c1f221727fc39536…` | (same) | PASS |
| 136 | openings/opening: partial: two runs | 3 | `{"hex": "0204000204483eeb5a2b8640732946c98317c649483d427f84…` | (same) | PASS |
| 137 | openings/opening: full redaction: the seal stands alone | 3 | `{"hex": "03", "seal": null, "sealMatches": null}` | (same) | PASS |
| 138 | openings/opening: partial over non-ASCII keeps one run length in UTF-16 units | 3 | `{"hex": "0203016e86118dff7ce4b1c90c240f42dfc9a66af1314be0f9…` | (same) | PASS |
| 139 | openings/merge: two partial forms, redacted wins per token | 3 | `{"hex": "0205000309483eeb5a2b8640732946c98317c649483d427f84…` | (same) | PASS |
| 140 | openings/merge: overlapping runs across kept text | 3 | `{"hex": "020300040a483eeb5a2b8640732946c98317c649483d427f84…` | (same) | PASS |
| 141 | openings/merge: a full form and a partial form | 3 | `{"hex": "020601029fa1bdc134ddcf46e6cd6216a2c1f221727fc39536…` | (same) | PASS |
| 142 | openings/merge: any full redaction wins | 3 | `{"hex": "03", "seal": null}` | (same) | PASS |
| 143 | openings/merge: forms that keep a token with different text are refused | 3 | `{"refused": true}` | (same) | PASS |
| 144 | openings/merge: forms that keep tokens under another salt are refused | 3 | `{"refused": true}` | (same) | PASS |
| 145 | openings/merge: forms with different token counts are refused | 3 | `{"refused": true}` | (same) | PASS |
| 146 | openings/merge: forms whose merged run lengths disagree are refused | 3 | `{"refused": true}` | (same) | PASS |
| 147 | openings/merge: the same disagreeing forms in the other order are refused | 3 | `{"refused": true}` | (same) | PASS |
| 148 | openings/merge: a forged run inside a longer merged run is refused | 3 | `{"refused": true}` | (same) | PASS |
| 149 | openings/opening: a U+FEFF token is one UTF-16 unit in a redacted run | 3 | `{"hex": "0204016981d4e50196ef50f3c9a710451fc37d42ad47538aa3…` | (same) | PASS |
| 150 | notes/keyId: the test key's keyId | 4 | `"0745bc0c3ce54358"` | (same) | PASS |
| 151 | notes/keyId: the other key's keyId | 4 | `"2776deebabae84a8"` | (same) | PASS |
| 152 | notes/accountTag: acctTag | 4 | `"53614ac784d5dbfecafc07b56df491896a53c2a6f44fc87e8097d12a7f…` | (same) | PASS |
| 153 | notes/accountTag: the same account, another record | 4 | `"8b9a47cb4818955373952298b7667132a9c081ce560f779ab81ff30009…` | (same) | PASS |
| 154 | notes/note: a note's bytes | 4 | `{"hex": "0f647573742e7769746e6573732e76300745bc0c3ce543580d…` | (same) | PASS |
| 155 | notes/note: a note with the reserved attest ext | 4 | `{"hex": "0f647573742e7769746e6573732e76309195217d54c839700d…` | (same) | PASS |
| 156 | notes/signature: a good note verifies | 4 | `true` | (same) | PASS |
| 157 | notes/signature: a note with ext verifies | 4 | `true` | (same) | PASS |
| 158 | notes/signature: a tampered byte fails | 4 | `false` | (same) | PASS |
| 159 | notes/signature: a tampered signature fails | 4 | `false` | (same) | PASS |
| 160 | notes/signature: another key's signature fails under the test key | 4 | `false` | (same) | PASS |
| 161 | notes/signature: a 31-byte public key is refused | 4 | `false` | (same) | PASS |
| 162 | notes/signature: a 63-byte signature is refused | 4 | `false` | (same) | PASS |
| 163 | notes/signature: a signature whose S is at least L is refused | 4 | `false` | (same) | PASS |
| 164 | notes/signature: a public key at the identity is refused | 4 | `false` | (same) | PASS |
| 165 | notes/signature: a public key at the order-2 point is refused | 4 | `false` | (same) | PASS |
| 166 | notes/signature: a public key at an order-4 point is refused | 4 | `false` | (same) | PASS |
| 167 | notes/signature: a public key at the other order-4 point is refused | 4 | `false` | (same) | PASS |
| 168 | notes/signature: a public key at an order-8 point is refused | 4 | `false` | (same) | PASS |
| 169 | notes/signature: a public key at a second order-8 point is refused | 4 | `false` | (same) | PASS |
| 170 | notes/signature: a public key at a third order-8 point is refused | 4 | `false` | (same) | PASS |
| 171 | notes/signature: a public key at a fourth order-8 point is refused | 4 | `false` | (same) | PASS |
| 172 | notes/signature: an R at the identity is refused | 4 | `false` | (same) | PASS |
| 173 | notes/signature: an R at the order-2 point is refused | 4 | `false` | (same) | PASS |
| 174 | notes/signature: an R at an order-4 point is refused | 4 | `false` | (same) | PASS |
| 175 | notes/signature: an R at the other order-4 point is refused | 4 | `false` | (same) | PASS |
| 176 | notes/signature: an R at an order-8 point is refused | 4 | `false` | (same) | PASS |
| 177 | notes/signature: an R at a second order-8 point is refused | 4 | `false` | (same) | PASS |
| 178 | notes/signature: an R at a third order-8 point is refused | 4 | `false` | (same) | PASS |
| 179 | notes/signature: an R at a fourth order-8 point is refused | 4 | `false` | (same) | PASS |
| 180 | notes/signature: a public key encoded with y = p is refused | 4 | `false` | (same) | PASS |
| 181 | notes/signature: a public key encoded with y = p with the sign bit is refused | 4 | `false` | (same) | PASS |
| 182 | notes/signature: a public key encoded with y = p + 1 is refused | 4 | `false` | (same) | PASS |
| 183 | notes/signature: a public key encoded with x = 0 with the sign bit, y = 1 is refused | 4 | `false` | (same) | PASS |
| 184 | notes/signature: a public key encoded with x = 0 with the sign bit, y = p - 1 is refused | 4 | `false` | (same) | PASS |
| 185 | notes/signature: an R encoded with y = p is refused | 4 | `false` | (same) | PASS |
| 186 | notes/signature: an R encoded with y = p with the sign bit is refused | 4 | `false` | (same) | PASS |
| 187 | notes/signature: an R encoded with y = p + 1 is refused | 4 | `false` | (same) | PASS |
| 188 | notes/signature: an R encoded with x = 0 with the sign bit, y = 1 is refused | 4 | `false` | (same) | PASS |
| 189 | notes/signature: an R encoded with x = 0 with the sign bit, y = p - 1 is refused | 4 | `false` | (same) | PASS |
| 190 | notes/signature: an R with a small-order component fails the cofactorless equation | 4 | `false` | (same) | PASS |
| 191 | notes/signature: a public key with a small-order component fails the cofactorless equation | 4 | `false` | (same) | PASS |
| 192 | notes/signature: a public key whose y is off the curve is refused | 4 | `false` | (same) | PASS |
| 193 | notes/signature: an R whose y is off the curve is refused | 4 | `false` | (same) | PASS |
| 194 | notes/requestHash: the assertion hash over a request with one item | - | - | - | SKIPPED: requires assert |
| 195 | notes/requestHash: the assertion hash over two items, the second's idx a two-byte varint | - | - | - | SKIPPED: requires assert |
| 196 | notes/requestHash: the assertion hash takes items in the order sent: the same two reversed hash differently | - | - | - | SKIPPED: requires assert |
| 197 | verify/verify: a clean record, witnessed in this account | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 198 | verify/verify: a clean record viewed from another account | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 199 | verify/verify: a tampered receipt fails at the first failing checkpoint | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 200 | verify/verify: a same-stream fork: a note for idx 2 under another hash | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 201 | verify/verify: a backward clock is a clock change, not tampering | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356676, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 202 | verify/verify: a missing checkpoint is incomplete, never tampering | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 203 | verify/verify: a missing openings row is incomplete | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 204 | verify/verify: an opening whose words don't reproduce the seal is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 205 | verify/verify: notes: a wrong keyId, a tampered byte, a missing stream, beyond the record, another record | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 206 | verify/verify: redactions with a matching redact receipt verify | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 207 | verify/verify: a redaction with no redact receipt reads as words unavailable | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 208 | verify/verify: a stream joined from a stream the bundle lacks is incomplete | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356672, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 209 | verify/verify: an altered genesis breaks idx 1's prev | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 210 | verify/verify: a genesis tagged dust.stream.v1 is an unsupported version | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 211 | verify/verify: a note tagged dust.witness.v1 is an unsupported version | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 212 | verify/verify: a retired dust.witness-link.v0 blob among the notes is malformed | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 213 | verify/verify: a 31-byte minuteCommit in a shape-only bundle is malformed | 1-6 | `{"coverage": [{"idx": 1, "minute": null, "noteId": "0d0e0f1…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 214 | verify/verify: a negative lenAfter is malformed | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 215 | verify/verify: a negative minute with its blind is malformed | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 216 | verify/verify: wrong-length fields and an idx of 0 are malformed | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 217 | verify/verify: a minute without its blind is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 218 | verify/verify: a minute blind without its minute is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 219 | verify/verify: a minuteCommit that doesn't match the minute and blind is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 220 | verify/verify: a receipt outside its checkpoint's minute is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 221 | verify/verify: without a minute, receipts spanning two minutes are altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 222 | verify/verify: a sealed receipt with a 16-byte blind is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 223 | verify/verify: a wordless receipt without its blind is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 224 | verify/verify: a seq gap between checkpoints is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 225 | verify/verify: a full opening whose length isn't insLen is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 226 | verify/verify: a leading U+FEFF counts toward a full opening's length | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 227 | verify/verify: a no-words opening stands only for a by-reference arrived or an empty insert | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 228 | verify/verify: a genesis without its device tag is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 229 | verify/verify: a partial opening of no segments is refused at decode | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 230 | verify/verify: a redacted run of no leaves is refused at decode | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 231 | verify/verify: a conflicting duplicate idx still walks the checkpoints below it | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 3, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 3, "ki…` | PASS |
| 232 | verify/verify: a note on a malformed checkpoint is unverified | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 233 | verify/verify: a note matches any readable copy of its checkpoint, whatever the row order | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 234 | verify/verify: a note matches any readable copy of its checkpoint, the malformed copy last | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 235 | verify/verify: a note on the checkpoint where the walk stopped is unverified | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 236 | verify/verify: identical copies of a checkpoint count as one at every step | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 237 | verify/verify: a conflicting duplicate at idx 1 stops the walk there | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 238 | verify/verify: a conflicting duplicate above a missing checkpoint | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 239 | verify/verify: conflicts at two idxs are each altered and the walk stops at the lower | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 240 | verify/verify: identical stream rows count as one | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 241 | verify/verify: stream rows that differ are altered where they differ, the clean row first | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 242 | verify/verify: stream rows that differ are altered where they differ, the tampered row first | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 243 | verify/verify: stream rows whose genesis differs are altered at the genesis | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 244 | verify/verify: a partial whose kept tokens hold an emoji, a BOM and multi-byte text is insLen long | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 245 | verify/verify: a partial opening whose length isn't insLen is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 246 | verify/verify: two rows of one stream holding different checkpoint sets pool into one stream | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 247 | verify/verify: two rows of one stream with overlapping checkpoint sets pool into one stream | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 248 | verify/verify: findings run by stream in first-appearance order: a fork note on the first stream before a malformed checkpoint on the second | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 249 | verify/verify: two rows of one stream, one genesis tagged v1: altered at the genesis, never unsupported | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 250 | verify/verify: a Full copy and a shape-only copy of one idx differ: altered at that idx | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 251 | verify/verify: a fork note on a stream joined from a stream the bundle lacks: the fork first, the missing stream last | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 252 | verify/verify: a copy's genesis from names its original's stream, which the record misses | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 253 | verify/verify: a note with a bad signature or an unknown key names no missing stream | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 254 | verify/verify: missing streams: genesis refs in stream order, then notes in note order, each once | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 255 | verify/verify: a by-reference arrived naming a stream the bundle lacks names no missing stream | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 256 | verify/verify: two fork notes at one idx report one altered finding | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 257 | verify/verify: a fork note at an idx the walk already reads as altered adds no finding | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 258 | verify/verify: a fork note at an idx whose openings blob is already altered adds no finding | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 259 | verify/verify: a note at an idx whose only copy has no readable hash is unmatched, not a fork | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 260 | verify/verify: conflicting copies are listed in the order each idx's second copy appears | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 261 | verify/verify: two different malformed copies of one idx are two findings | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 262 | verify/verify: a malformed copy and a conflicting pair at one idx are both reported | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 263 | verify/verify: when the genesis stops the walk, a malformed copy is reported and a conflict is not | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 3, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 3, "ki…` | PASS |
| 264 | verify/verify: a stream's malformed checkpoints are listed before its genesis finding | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 2, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 2, "ki…` | PASS |
| 265 | verify/verify: a genesis cut short is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 266 | verify/verify: a genesis with trailing bytes is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 267 | verify/verify: a genesis tagged dust.checkpoint.v0 is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 268 | verify/verify: a genesis tagged dust.stream.v00 is altered, never another version | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 269 | verify/verify: a note tagged dust.witness.v01 is malformed, never another version | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 270 | verify/verify: a genesis naming another streamId than its row is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 271 | verify/verify: a genesis's platform and start are not checked, but one naming a record the copyOf chain doesn't reach is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 272 | verify/verify: a device label whose bytes aren't UTF-8 is still readable | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 273 | verify/verify: a lastSeq below firstSeq is altered, not malformed | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 274 | verify/verify: a firstSeq of 0 is altered, not malformed | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 275 | verify/verify: a receipt-hash count short of the seqs is altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 276 | verify/verify: a minute and blind without receipts are still checked against minuteCommit | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 277 | verify/verify: a minute and blind without receipts verify clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 278 | verify/verify: an openings blob without receipts is ignored | 1-6 | `{"coverage": [{"idx": 1, "minute": null, "noteId": null, "s…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 279 | verify/verify: a receipt body that matches its hash but won't parse is altered at its checkpoint | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 280 | verify/verify: a moved receipt whose inherit doesn't sum to insLen verifies clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 281 | verify/verify: a label's pos, del and insLen are not checked | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 282 | verify/verify: a source on a typed receipt verifies clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 283 | verify/verify: a redact receipt with words and a full opening verifies clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 284 | verify/verify: an arrived carrying from opens as 00 whatever its pos, del and insLen | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 285 | verify/verify: an arrived whose from doesn't decode is held to the empty-seal rule | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 286 | verify/verify: a kind outside the kebab-case set verifies clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 287 | verify/verify: a clock change compares with the previous checkpoint, not the latest minute so far | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356677, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 288 | verify/verify: a checkpoint without a minute is skipped by the clock comparison, whatever its bodies say | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356677, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 289 | verify/verify: an openings blob with one opening too many is altered, with no seq | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 290 | verify/verify: a label opened with 00 is held to its seal | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 291 | verify/verify: a partial opening with a wrong leaf and no redact target is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 292 | verify/verify: a partial opening of the wrong length with no redact target is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 293 | verify/verify: a redacted run is covered by targets that split it | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 294 | verify/verify: a full redaction needs only some target on its receipt | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 295 | verify/verify: a redact target held in another stream covers the opening | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 296 | verify/verify: a redact receipt past where its stream's walk stopped covers nothing | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 297 | verify/verify: a redact receipt's totals are not checked | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 298 | verify/verify: ill-formed UTF-8 counts one UTF-16 unit per maximal ill-formed subpart | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 299 | verify/verify: coverage: a note covers its own checkpoint and every checkpoint before it on its stream | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 300 | verify/verify: coverage: a checkpoint past every witnessed note on its stream is uncovered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 301 | verify/verify: coverage: a note past where the walk stopped covers nothing, however early its server time | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 302 | verify/verify: coverage: a stream is covered only by notes on that stream, in the bundle's stream order | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356667, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 303 | verify/verify: coverage: the earliest server time covers, not the nearest idx | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 304 | verify/verify: coverage: equal server times go to the lower idx, then the lower noteId | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 305 | verify/verify: coverage: a note witnessed in another account still covers | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 306 | verify/verify: a malformed copy whose idx is below 1 or at 2^53 or above is reported and stops nothing | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 307 | verify/verify: a checkpoint whose lenAfter its receipts don't replay to is altered at that idx, and its note still witnessed it | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 308 | verify/verify: a receipt outside the replayed state reads no finding, as a heal's closed stream does | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 309 | verify/verify: a running length that reaches 2^53 is altered at its checkpoint, though later receipts bring it back to lenAfter | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 310 | verify/verify: a lenAfter mismatch where the openings already read altered adds no second finding | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 311 | verify/verify: an honest copy's ancestor stream names the original record, which copyOf reaches: no finding, and the original's notes are witnessed in this account | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 312 | verify/verify: a copy's original notes match through copyOf, and another viewer reads them under the original record's tag as another account | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 313 | verify/verify: a stream lifted from another record, with no copyOf reaching it, is altered at its genesis | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 314 | verify/verify: copyOf on a genesis that isn't a copy doesn't extend the chain, so the stream it would reach is still altered | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 315 | verify/verify: a copy genesis in rows whose genesis bytes differ extends no chain, so the original's stream is altered too | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 316 | verify/verify: a copy genesis with no device extends no chain | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 317 | verify/verify: a copy genesis naming another stream than its row's extends no chain | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 318 | verify/verify: a copy genesis whose copyOf won't read verifies itself but extends no chain | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 319 | verify/verify: a genesis from naming a record outside the copy chain names no missing stream | 1-6 | `{"coverage": [], "dropped": [], "findings": [], "notes": []}` | `{"coverage": [], "dropped": [], "findings": [], "notes": []…` | PASS |
| 320 | verify/verify: a note naming the record a copy's copyOf reaches, on a stream the bundle lacks, names a missing stream | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": null, …` | `{"coverage": [], "dropped": [], "findings": [{"idx": null, …` | PASS |
| 321 | verify/verify: a dropped stretch: a confirmed ledger note in this account past the record's last checkpoint reads as a rewind | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 322 | verify/verify: a dropped stretch on a restored copy's original stream, its note under the original record, reads as the original continuing | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 323 | verify/verify: a dropped stretch on a stream the record holds no checkpoint of names idx 0 and no minute | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 324 | verify/verify: an unconfirmed ledger note past the record never reads as a rewind | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 325 | verify/verify: a bundle note past the record is unmatched and never a dropped stretch: only the ledger carries confirmation | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 326 | verify/verify: a confirmed ledger note at or below the record's last checkpoint is no dropped stretch, and a ledger note forks nothing and covers nothing | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 327 | verify/verify: a confirmed ledger note past a stream whose walk stopped is no dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 328 | verify/verify: a confirmed ledger note in another account is no dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 329 | verify/verify: with no viewer, no ledger note is a dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 330 | verify/verify: a ledger note whose signature doesn't verify, or whose key isn't pinned, is no dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 331 | verify/verify: of the confirmed ledger notes past the record, the one with the earliest server time names the stretch, ties to the lower idx | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 332 | verify/verify: a confirmed ledger note naming a record the copy chain doesn't reach is no dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 333 | verify/verify: dropped stretches on two streams run in the order the record lists its streams, whatever the ledger's order | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 334 | verify/verify: of two ledger notes past the record at one server time and idx, the lower noteId names the stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 335 | verify/verify: a ledger note whose bytes don't parse is no dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 336 | verify/verify: a confirmed ledger note on a stream the record doesn't hold is no dropped stretch and names no missing stream | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 337 | verify/verify: a confirmed ledger note matching a held checkpoint, earlier than every bundle note, covers nothing and is no dropped stretch | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 338 | verify/verify: a production App Attest tag on an ipados stream attests every checkpoint its note covers | 1-6 | `{"coverage": [{"attest": true, "idx": 1, "minute": 29356666…` | `{"coverage": [{"attest": true, "day": null, "idx": 1, "live…` | PASS |
| 339 | verify/verify: a production App Attest tag on an ios stream attests | 1-6 | `{"coverage": [{"attest": true, "idx": 1, "minute": 29356666…` | `{"coverage": [{"attest": true, "day": null, "idx": 1, "live…` | PASS |
| 340 | verify/verify: a production App Attest tag on a macos stream doesn't attest | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 341 | verify/verify: a production App Attest tag on a web stream doesn't attest | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 342 | verify/verify: a genesis platform matches exactly: iPadOS doesn't attest | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 343 | verify/verify: a development App Attest tag doesn't attest | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 344 | verify/verify: an App Attest environment matches exactly: Production doesn't attest | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 345 | verify/verify: an unreadable App Attest tag doesn't attest, and its note is still witnessed and covers | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 346 | verify/verify: an App Attest tag with a byte after its two strings is unreadable: no attestation, still witnessed | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 347 | verify/verify: a checker doesn't read the App Attest tag's appId: an empty one in production attests | 1-6 | `{"coverage": [{"attest": true, "idx": 1, "minute": 29356666…` | `{"coverage": [{"attest": true, "day": null, "idx": 1, "live…` | PASS |
| 348 | verify/verify: an App Attest tag's bytes aren't checked as UTF-8: an appId of 0xff in production attests | 1-6 | `{"coverage": [{"attest": true, "idx": 1, "minute": 29356666…` | `{"coverage": [{"attest": true, "day": null, "idx": 1, "live…` | PASS |
| 349 | verify/verify: each coverage entry reads App Attest from its own covering note | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 350 | verify/verify: a later note's production App Attest tag attests nothing the earlier untagged note covers | 1-6 | `{"coverage": [{"attest": false, "idx": 1, "minute": 2935666…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 351 | verify/verify: App Attest reads each stream's own genesis: the ipados stream attests and the macos stream doesn't | 1-6 | `{"coverage": [{"attest": true, "idx": 1, "minute": 29356666…` | `{"coverage": [{"attest": true, "day": null, "idx": 1, "live…` | PASS |
| 352 | verify/verify: a production App Attest tag on a note from another account attests what it covers | 1-6 | `{"coverage": [{"attest": true, "idx": 1, "minute": 29356666…` | `{"coverage": [{"attest": true, "day": null, "idx": 1, "live…` | PASS |
| 353 | verify/verify: a withheld genesis starts its chain from its hash | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 354 | verify/verify: two rows that withhold one genesis alike read as one | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 355 | verify/verify: a row that carries a genesis and one that withholds it are altered at idx 0 | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 356 | verify/verify: two rows that withhold one stream's genesis under different hashes are altered at idx 0 | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 357 | verify/verify: a withheld genesisHash that isn't 32 bytes is altered at idx 0 | 1-6 | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 358 | streams/genesis: new | 1-2 | `{"hash": "4d7635a598dfe9c1690ee82dcbca920a2df10100c3b512408…` | (same) | PASS |
| 359 | streams/genesis: join by a durable mark | 1-2 | `{"hash": "9c7f61357fe9af9bb6a1cdc6416344ee9f84831423888fb7b…` | (same) | PASS |
| 360 | streams/genesis: join with no from | 1-2 | `{"hash": "6d73f5e287b39bd18f0c35377c7a3bd58feb3de6cf2c4b60f…` | (same) | PASS |
| 361 | streams/genesis: baseline | 1-2 | `{"hash": "2734c240c4fef114071f58a1b6d7c26ec3e1ed3c545b98036…` | (same) | PASS |
| 362 | streams/genesis: import | 1-2 | `{"hash": "bdc3b68dd283bf6ce810a852bcd5fc890b07c9ffab6aa6b57…` | (same) | PASS |
| 363 | streams/genesis: fork | 1-2 | `{"hash": "b5a03c6ff6aa2ad0d15230ff5f3b66a30f7c4e34582902731…` | (same) | PASS |
| 364 | streams/genesis: template | 1-2 | `{"hash": "12203b14ef88e1e2d3ad4277fb195feef715cc15f9b2559f4…` | (same) | PASS |
| 365 | streams/genesis: seeded | 1-2 | `{"hash": "46f04c0030c35055ce6e9f1b4e8b29c857bfaaf965f1069d4…` | (same) | PASS |
| 366 | streams/genesis: revived | 1-2 | `{"hash": "096110600d612145aadcbeef2e3ab44553ffe146d82ddd604…` | (same) | PASS |
| 367 | streams/genesis: recovered | 1-2 | `{"hash": "e052c2b87fc8b53e53f63fe6c6139ad3b0d0cd0703d033b00…` | (same) | PASS |
| 368 | streams/genesis: copy | 1-2 | `{"hash": "ad6a7b3150ea36963b0356e7e82b642c99c5e13950b09f51c…` | (same) | PASS |
| 369 | streams/genesis: reattach | 1-2 | `{"hash": "f11f84414752988c148a6979b7b0f76bbf122f7e9fa712d5f…` | (same) | PASS |
| 370 | streams/durable: a gap-free prefix covering the seq | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 371 | streams/durable: the seq inside the first checkpoint | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 372 | streams/durable: past the last closed checkpoint | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 373 | streams/durable: a later checkpoint present, an earlier one missing | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 374 | streams/durable: a gap only after the covering checkpoint | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 375 | streams/durable: missing openings in the prefix | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 376 | streams/durable: no stream row | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 377 | streams/durable: seq 0 needs only the stream row | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 378 | streams/durable: transitive: the joined-from stream is durable too | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 379 | streams/durable: transitive: the joined-from stream has a gap | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 380 | streams/durable: transitive: the joined-from stream is missing | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 381 | streams/durable: transitive across two hops | - | - | - | OUT OF SCOPE: recorder: durability of a referenced state (Appendix A.5) |
| 382 | streams/trimmedDiff: a changed middle word | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 383 | streams/trimmedDiff: an insertion into repeated text | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 384 | streams/trimmedDiff: a deletion from repeated text | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 385 | streams/trimmedDiff: a whole replacement | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 386 | streams/trimmedDiff: from empty | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 387 | streams/trimmedDiff: to empty | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 388 | streams/trimmedDiff: identical | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 389 | streams/trimmedDiff: an emoji changed inside a pair | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 390 | streams/trimmedDiff: an emoji changed in its low half at the end | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 391 | streams/trimmedDiff: an emoji changed in its high half keeps the low half out of the suffix | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 392 | streams/trimmedDiff: an emoji added before the same emoji trims the prefix before the suffix | - | - | - | OUT OF SCOPE: recorder: the trimmed diff after a heal (Appendix A.6) |
| 393 | streams/mark: a mark | - | - | - | OUT OF SCOPE: recorder: a mark's encoding (Appendix A.4); marks never enter a bundle |
| 394 | streams/mark: an empty text's mark | - | - | - | OUT OF SCOPE: recorder: a mark's encoding (Appendix A.4); marks never enter a bundle |
| 395 | streams/markTrust: a matching mark is trusted | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 396 | streams/markTrust: no mark | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 397 | streams/markTrust: a mark naming another record | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 398 | streams/markTrust: a length mismatch | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 399 | streams/markTrust: a same-length edit fails on the digest | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 400 | streams/markTrust: an uppercase UUID is malformed | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 401 | streams/markTrust: a short digest is malformed | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 402 | streams/markTrust: a leading-zero seq is malformed | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 403 | streams/markTrust: an extra field is malformed | - | - | - | OUT OF SCOPE: recorder: whether a mark is trustworthy (Appendix A.4) |
| 404 | body/body: a body round-trips: version, prev, minute, blind, lenAfter, then blinds and receipts | 1 | `{"hex": "00000000000000000000000000000000000000000000000000…` | (same) | PASS |
| 405 | body/body: a body of no receipts round-trips | 1 | `{"hex": "00000000000000000000000000000000000000000000000000…` | (same) | PASS |
| 406 | body/bodyRejects: a truncated body | 1 | `"truncated"` | (same) | PASS |
| 407 | body/bodyRejects: trailing bytes after the receipts | 1 | `"trailingBytes"` | (same) | PASS |
| 408 | body/bodyRejects: an unknown layout version is unsupportedVersion | 1 | `"unsupportedVersion"` | (same) | PASS |
| 409 | body/bodyRejects: a non-minimal layout version varint | 1 | `"nonMinimalVarint"` | (same) | PASS |
| 410 | body/bodyRejects: a minute past the integer range | 1 | `"varintOutOfRange"` | (same) | PASS |
| 411 | body/bodyRejects: a lenAfter past the integer range | 1 | `"varintOutOfRange"` | (same) | PASS |
| 412 | body/bodyRejects: an element whose length runs past the end | 1 | `"truncated"` | (same) | PASS |
| 413 | body/pendingRejects: trailing bytes after a pending receipt | - | - | - | OUT OF SCOPE: recorder: pending receipts (§3.9); they never enter a bundle |
| 414 | body/pendingRejects: a pending opening of an unknown form | - | - | - | OUT OF SCOPE: recorder: pending receipts (§3.9); they never enter a bundle |
| 415 | body/pendingRejects: trailing bytes after a pending opening | - | - | - | OUT OF SCOPE: recorder: pending receipts (§3.9); they never enter a bundle |
| 416 | body/pending: a sealed receipt's pending columns: bytes(blind) ‖ bytes(receipt), and one opening | - | - | - | OUT OF SCOPE: recorder: pending receipts (§3.9); they never enter a bundle |
| 417 | body/pending: a wordless receipt's pending columns carry its 16-byte blind and opening 00 | - | - | - | OUT OF SCOPE: recorder: pending receipts (§3.9); they never enter a bundle |
| 418 | body/assemble: a Full bundle from rows verifies clean | 1-4 (verify half) | `[]` | (same) | PASS |
| 419 | body/assemble: a shape-only bundle from the same rows verifies clean | 1-4 (verify half) | `[]` | (same) | PASS |
| 420 | body/assemble: a truncated body is malformed at its idx, and the walk stops there | 1-4 (verify half) | `[{"idx": 1, "kind": "malformed", "streamId": "11111111-1111…` | `[{"idx": 1, "kind": "malformed", "noteId": null, "streamId"…` | PASS |
| 421 | body/assemble: trailing bytes in a body are malformed at its idx | 1-4 (verify half) | `[{"idx": 2, "kind": "malformed", "streamId": "11111111-1111…` | `[{"idx": 2, "kind": "malformed", "noteId": null, "streamId"…` | PASS |
| 422 | body/assemble: an unknown body layout is unsupportedVersion at its idx, never damage | 1-4 (verify half) | `[{"idx": 2, "kind": "unsupportedVersion", "streamId": "1111…` | `[{"idx": 2, "kind": "unsupportedVersion", "noteId": null, "…` | PASS |
| 423 | body/assemble: a receipt count that disagrees with the seq columns passes through and reads as altered | 1-4 (verify half) | `[{"idx": 1, "kind": "altered", "streamId": "11111111-1111-4…` | `[{"idx": 1, "kind": "altered", "noteId": null, "streamId": …` | PASS |
| 424 | body/assemble: an unknown body layout stops the walk: a damaged checkpoint past it is never reached | 1-4 (verify half) | `[{"idx": 2, "kind": "unsupportedVersion", "streamId": "1111…` | `[{"idx": 2, "kind": "unsupportedVersion", "noteId": null, "…` | PASS |
| 425 | replay/apply: an insert inside the state | replay | `"Hello, world"` | (same) | PASS |
| 426 | replay/apply: a replace in the middle | replay | `"Hello there"` | (same) | PASS |
| 427 | replay/apply: a position past the end fails | replay | `null` | (same) | PASS |
| 428 | replay/apply: a delete past the end fails | replay | `null` | (same) | PASS |
| 429 | replay/apply: an insert of a surrogate pair counts two units | replay | `"a\ud83d\ude00b"` | (same) | PASS |
| 430 | replay/replay: a stream's state at a seq inside its checkpoints | replay (verify half) | `"Hello world"` | (same) | PASS |
| 431 | replay/replay: a seq past the last checkpoint can't be replayed | replay (verify half) | `null` | (same) | PASS |
| 432 | replay/replay: a by-reference arrived resolves its from state within the record | replay (verify half) | `"Hello world!"` | (same) | PASS |
| 433 | replay/replay: a join genesis starts from its from state, transitively | replay (verify half) | `"Hello world!?"` | (same) | PASS |
| 434 | replay/replay: a genesis whose from is present but unreadable fails, never replays from empty | replay (verify half) | `null` | (same) | PASS |
| 435 | replay/runs: a stream's state as runs is its words when every opening is held | replay (verify half) | `[{"text": "Hello world!"}]` | (same) | PASS |
| 436 | replay/runs: a redacted opening replays as a redacted bar between the words around it | replay (verify half) | `[{"text": "Hello"}, {"bar": 6, "redacted": true}, {"text": …` | (same) | PASS |
| 437 | replay/runs: a checkpoint whose openings are missing replays its receipts as bars that aren't redacted | replay (verify half) | `[{"bar": 11, "redacted": false}, {"text": "!"}]` | (same) | PASS |
| 438 | replay/runs: a partial opening whose runs pass insLen fails as soon as they do | replay (verify half) | `null` | (same) | PASS |
| 439 | replay/runs: a replayed length that reaches 2^53 fails | replay (verify half) | `null` | (same) | PASS |
| 440 | arrivals/replay: typed then deleted | arrivals | `{"removals": [{"pos": 3, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 441 | arrivals/replay: a paste beside typed text | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 442 | arrivals/replay: a move takes its inherited arrivals | arrivals | `{"removals": [], "runs": [{"day": 20000, "kind": "typed", "…` | (same) | PASS |
| 443 | arrivals/replay: a move without inherit is moved | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "moved", "…` | (same) | PASS |
| 444 | arrivals/replay: a move whose inherit doesn't cover insLen is moved | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "moved", "…` | (same) | PASS |
| 445 | arrivals/replay: an inherited kind outside v0 reads other | arrivals | `{"removals": [], "runs": [{"day": 20000, "kind": "other", "…` | (same) | PASS |
| 446 | arrivals/replay: a receipt kind outside v0 reads other | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "other", "…` | (same) | PASS |
| 447 | arrivals/replay: a fork keeps its inherited arrivals | arrivals | `{"removals": [], "runs": [{"day": 19999, "kind": "dictated"…` | (same) | PASS |
| 448 | arrivals/replay: translating pasted text keeps pasted, on the translation's day | arrivals | `{"removals": [{"pos": 0, "runs": [{"day": 20386, "kind": "p…` | (same) | PASS |
| 449 | arrivals/replay: translating typed text is translated | arrivals | `{"removals": [{"pos": 0, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 450 | arrivals/replay: an undo takes the arrivals of the text it puts back | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "pasted", …` | (same) | PASS |
| 451 | arrivals/replay: an undo with no matching removal is undo | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 452 | arrivals/replay: an interleaved undo matches an older removal, shifted by later edits | arrivals | `{"removals": [{"pos": 1, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 453 | arrivals/replay: a Backspace run split across receipts and checkpoints is one span to undo | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 454 | arrivals/replay: a forward-delete run is one span to undo | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 455 | arrivals/replay: a delete after an insert starts its own removal | arrivals | `{"removals": [{"pos": 3, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 456 | arrivals/replay: a replace undo matches before it logs its own removal | arrivals | `{"removals": [{"pos": 0, "runs": [{"day": 20386, "kind": "p…` | (same) | PASS |
| 457 | arrivals/replay: the removal log keeps the newest 64 | arrivals | `{"removals": [{"pos": 0, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 458 | arrivals/replay: a by-reference arrived takes the named state's arrivals | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 459 | arrivals/replay: a by-reference arrived whose from has another length fails | arrivals | `null` | (same) | PASS |
| 460 | arrivals/replay: an embedded arrived reads arrived | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "arrived",…` | (same) | PASS |
| 461 | arrivals/replay: a join genesis starts from its from state's arrivals, with an empty removal log | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 462 | arrivals/replay: a heal's unrecorded is its own arrival | arrivals | `{"removals": [{"pos": 2, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 463 | arrivals/replay: a genesis from another record fails | arrivals | `null` | (same) | PASS |
| 464 | arrivals/replay: arrivals split at UTC midnight by receipt day | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 465 | arrivals/replay: a replay through a seq stops there | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 466 | arrivals/replay: a seq past the last receipt can't be replayed | arrivals | `null` | (same) | PASS |
| 467 | arrivals/replay: a checkpoint whose lenAfter doesn't match fails | arrivals | `null` | (same) | PASS |
| 468 | arrivals/replay: a position outside the state fails | arrivals | `null` | (same) | PASS |
| 469 | arrivals/replay: a gap in seqs fails | arrivals | `null` | (same) | PASS |
| 470 | arrivals/replay: a stream with only its genesis has no arrivals | arrivals | `{"removals": [], "runs": [], "seq": 0}` | (same) | PASS |
| 471 | arrivals/inherit: a span inside one run | arrivals | `[{"day": 20386, "kind": "typed", "len": 3}]` | (same) | PASS |
| 472 | arrivals/inherit: a span across runs | arrivals | `[{"day": 20386, "kind": "typed", "len": 1}, {"day": 20387, …` | (same) | PASS |
| 473 | arrivals/inherit: an empty span | arrivals | `[]` | (same) | PASS |
| 474 | arrivals/inherit: a span past the end | arrivals | `null` | (same) | PASS |
| 475 | arrivals/replay: two streams adopting each other's text by reference, replayed from the first | arrivals | `{"removals": [{"pos": 8, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 476 | arrivals/replay: two streams adopting each other's text by reference, replayed from the second | arrivals | `{"removals": [{"pos": 0, "runs": [{"day": 20386, "kind": "t…` | (same) | PASS |
| 477 | arrivals/replay: a copy's genesis starts from its original's arrivals, which its copyOf reaches | arrivals | `{"removals": [], "runs": [{"day": 20386, "kind": "typed", "…` | (same) | PASS |
| 478 | arrivals/replay: a by-reference arrived whose from's state is its len but not its insLen fails | arrivals | `null` | (same) | PASS |
| 479 | arrivals/replay: translating text whose inherit shares a kind outside v0 reads other, on the translation's day | arrivals | `{"removals": [{"pos": 0, "runs": [{"day": 20386, "kind": "p…` | (same) | PASS |
| 480 | tally/tally: a typed word deleted still counts as typed | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "one…` | (same) | PASS |
| 481 | tally/tally: a cut and paste within the sheet counts once | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "bet…` | (same) | PASS |
| 482 | tally/tally: a copy pasted within the sheet counts again | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "alp…` | (same) | PASS |
| 483 | tally/tally: one cut pasted twice counts the second paste | counts | `{"byArrival": [{"kind": "typed", "words": 4}], "head": "bet…` | (same) | PASS |
| 484 | tally/tally: a paste from another sheet never takes a cut's origins | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "bet…` | (same) | PASS |
| 485 | tally/tally: a paste from another sheet counts under its inherited arrival | counts | `{"byArrival": [{"kind": "dictated", "words": 1}, {"kind": "…` | (same) | PASS |
| 486 | tally/tally: a paste from another sheet without inherit is moved | counts | `{"byArrival": [{"kind": "moved", "words": 2}, {"kind": "typ…` | (same) | PASS |
| 487 | tally/tally: a take's text counts under its inherited arrival | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "dra…` | (same) | PASS |
| 488 | tally/tally: a take without inherit is forked | counts | `{"byArrival": [{"kind": "forked", "words": 2}, {"kind": "ty…` | (same) | PASS |
| 489 | tally/tally: a matched undo is not counted again | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "kee…` | (same) | PASS |
| 490 | tally/tally: a redo puts back what an undo removed | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "kee…` | (same) | PASS |
| 491 | tally/tally: an undo of a Backspace run is not counted again | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "a w…` | (same) | PASS |
| 492 | tally/tally: a by-reference adoption across two devices counts once | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "hel…` | (same) | PASS |
| 493 | tally/tally: a joined stream carries its origins | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "one…` | (same) | PASS |
| 494 | tally/tally: a space typed into adopted text | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "a b…` | (same) | PASS |
| 495 | tally/tally: an embedded arrived shows the device of the stream it came from | counts | `{"byArrival": [{"device": "Mac", "kind": "arrived", "words"…` | (same) | PASS |
| 496 | tally/tally: an embedded arrived from a stream outside the record shows no device | counts | `{"byArrival": [{"kind": "arrived", "words": 2}, {"kind": "t…` | (same) | PASS |
| 497 | tally/tally: seeded and unrecorded words are their own rows | counts | `{"byArrival": [{"kind": "seeded", "words": 2}, {"kind": "ty…` | (same) | PASS |
| 498 | tally/tally: a gap of exactly thirty minutes stays one sitting | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "one…` | (same) | PASS |
| 499 | tally/tally: a gap over thirty minutes starts a sitting | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "one…` | (same) | PASS |
| 500 | tally/tally: an adoption starts no sitting | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "hel…` | (same) | PASS |
| 501 | tally/tally: a surrogate pair split across receipts | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "headUtf16":…` | (same) | PASS |
| 502 | tally/tally: pending receipts count | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "fir…` | (same) | PASS |
| 503 | tally/tally: an empty record | counts | `{"byArrival": [], "head": "", "kept": 0, "redacted": {"pass…` | (same) | PASS |
| 504 | tally/tally: redaction totals sum tag 5 per redact receipt | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "sec…` | (same) | PASS |
| 505 | tally/tally: the head counts the editors' words | counts | `{"byArrival": [{"kind": "pasted", "words": 5}, {"kind": "ty…` | (same) | PASS |
| 506 | tally/tally: a paste and an undo competing for one removal resolve it once | counts | `{"byArrival": [{"kind": "typed", "words": 4}], "head": "abc…` | (same) | PASS |
| 507 | tally/tally: a deletion across a line feed judges the words that start in it | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "one…` | (same) | PASS |
| 508 | tally/tally: arrival rows order by kind, then device by code unit | counts | `{"byArrival": [{"kind": "arrived", "words": 1}, {"device": …` | (same) | PASS |
| 509 | tally/tally: a paste of a cut an adoption already brought back keeps more than was typed | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "abc…` | (same) | PASS |
| 510 | tally/tally: a gap in seqs is unreplayable | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 511 | tally/tally: a lenAfter that isn't the state's length is unreplayable | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 512 | tally/tally: a head stream outside the record is unreplayable | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 513 | tally/tally: an adoption naming another record is unreplayable | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 514 | tally/tally: a failure in any stream leaves the record unavailable | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 515 | tally/tally: a receipt outside the state is unreplayable | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 516 | tally/tally: an insertion with no opening is missing words | counts | `{"unavailable": "wordsMissing"}` | (same) | PASS |
| 517 | tally/tally: an insertion opened as none is missing words | counts | `{"unavailable": "wordsMissing"}` | (same) | PASS |
| 518 | tally/tally: a partial opening is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 519 | tally/tally: a redacted opening is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 520 | tally/tally: words of another length are a length mismatch | counts | `{"unavailable": "lengthMismatch"}` | (same) | PASS |
| 521 | tally/tally: a receipt's words are checked before its range | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 522 | tally/tally: a failure found through a from is the tally's reason | counts | `{"unavailable": "wordsMissing"}` | (same) | PASS |
| 523 | tally/tally: a seq gap is checked before the receipt's words | counts | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 524 | tally/tally: an ordinary single-device record's sittings are the timeline's sittings | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "One…` | (same) | PASS |
| 525 | tally/tally: a copy's stream counts through its genesis from into the original record, which its copyOf reaches | counts | `{"byArrival": [{"kind": "typed", "words": 3}], "head": "one…` | (same) | PASS |
| 526 | tally/tally: a partial and a full redaction are counted, words typed adding each redact receipt's sealed words | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": " wo…` | (same) | PASS |
| 527 | tally/tally: a word split at a redacted run's edge counts its kept part as a word of its own | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "Hel…` | (same) | PASS |
| 528 | tally/tally: a redacted opening whose redact receipts name another seq is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 529 | tally/tally: a partial opening whose redacted token lies outside its targets is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 530 | tally/tally: a redacted run that reaches the head is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 531 | tally/tally: a redact receipt in another stream covers the opening it names | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "kep…` | (same) | PASS |
| 532 | tally/tally: a partial opening's kept tokens beside its redacted run count as words | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "the…` | (same) | PASS |
| 533 | tally/tally: targets cover a run together that neither covers alone | counts | `{"byArrival": [], "head": "", "kept": 0, "redacted": {"pass…` | (same) | PASS |
| 534 | tally/tally: a partial opening whose runs don't come to insLen is a length mismatch before redacted words | counts | `{"unavailable": "lengthMismatch"}` | (same) | PASS |
| 535 | tally/tally: a paste of a cut holding a withheld unit enters anew, its kept words counting again | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "ab …` | (same) | PASS |
| 536 | tally/tally: a head holding a surrogate pair whose low half is U+DFFF beside a covered redaction is counted | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "hi\…` | (same) | PASS |
| 537 | tally/tally: a head holding an ideograph whose low surrogate is U+DFFF beside a covered redaction is counted | counts | `{"byArrival": [{"kind": "typed", "words": 2}], "head": "a \…` | (same) | PASS |
| 538 | tally/tally: a withheld run reads as space, so a word typed against it starts a word of its own | counts | `{"byArrival": [], "head": "", "kept": 0, "redacted": {"pass…` | (same) | PASS |
| 539 | tally/tally: a paste of real spaces doesn't take a cut withheld run of the same length | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "x  …` | (same) | PASS |
| 540 | tally/tally: an undo whose own words are withheld puts back the units it removed, words and all | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "Hel…` | (same) | PASS |
| 541 | tally/tally: a withheld paste doesn't take a cut of real spaces, so the head holding it is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 542 | tally/tally: a redacted run of no units withholds nothing, so a head holding its neighbors is counted | counts | `{"byArrival": [{"kind": "typed", "words": 1}], "head": "abc…` | (same) | PASS |
| 543 | tally/tally: a redacted run of no units still needs a target, so an uncovered one is redacted words | counts | `{"unavailable": "wordsRedacted"}` | (same) | PASS |
| 544 | timeline/timeline: typed receipts play one frame each, in one sitting | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 545 | timeline/timeline: a gap over 1800 s starts a sitting, and a gap of exactly 1800 s doesn't | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "a"}]…` | (same) | PASS |
| 546 | timeline/timeline: a by-reference arrived plays the other device's words, then marks the adoption with that device | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 547 | timeline/timeline: an adoption beside the adopting device's own words keeps them around the adopted state | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 548 | timeline/timeline: a heal's unrecorded receipt restarts on a new stream of the same recorder | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 549 | timeline/timeline: a join from another recorder's stream starts no entry | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 550 | timeline/timeline: an embedded arrived replaces in place and names the device its from points at | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hi"}…` | (same) | PASS |
| 551 | timeline/timeline: a redacted opening plays as a redacted bar | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 552 | timeline/timeline: a partly redacted opening plays its redacted run as a bar | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 553 | timeline/timeline: a missing opening plays as a bar that isn't redacted | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 554 | timeline/timeline: a label plays no frame, since it inserts nothing | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 555 | timeline/timeline: an adoption's time neither starts nor extends a sitting | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 556 | timeline/timeline: a stream off the main line that can't replay doesn't block the timeline | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 557 | timeline/timeline: a heal with no from begins the main line at its unrecorded full text, as a restart | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 558 | timeline/timeline: an adoption of the same recorder's state carries no replaced entry | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 559 | timeline/timeline: an embedded arrived whose from names a stream the record lacks is replaced with no device | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hi"}…` | (same) | PASS |
| 560 | timeline/timeline: an ordinary single-device record's sittings are the counts' sittings | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "One"…` | (same) | PASS |
| 561 | timeline/timeline: pending receipts play after the head stream's checkpoints | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 562 | timeline/timeline: an adoption beside words it deletes keeps what survives around the adopted state | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 563 | timeline/timeline: a seq gap on the main line leaves the timeline unavailable | timeline | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 564 | timeline/timeline: a genesis from naming another record leaves the timeline unavailable | timeline | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 565 | timeline/timeline: a head stream the record lacks leaves the timeline unavailable | timeline | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 566 | timeline/timeline: a wordless arrived with no from is an ordinary receipt, and its 0x00 opening a length mismatch | timeline | `{"unavailable": "lengthMismatch"}` | (same) | PASS |
| 567 | timeline/timeline: a length that reaches 2^53 leaves the timeline unavailable | timeline | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 568 | timeline/timeline: a lenAfter the main line doesn't reach leaves the timeline unavailable | timeline | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 569 | timeline/timeline: words that aren't insLen long leave it unavailable as a length mismatch | timeline | `{"unavailable": "lengthMismatch"}` | (same) | PASS |
| 570 | timeline/timeline: an adoption whose from names a stream the record lacks is unavailable | timeline | `{"unavailable": "unreplayable"}` | (same) | PASS |
| 571 | timeline/timeline: a copy's main line passes through its genesis from into the original record, which its copyOf reaches | timeline | `{"frames": [{"edits": [{"del": 0, "insert": [{"text": "Hell…` | (same) | PASS |
| 572 | carrier/carrier: a witnessed record round-trips, and its bundle verifies with both notes witnessed | carrier (+1-6 on its bundle) | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | PASS |
| 573 | carrier/carrier: a checkpoint line without openings carries none into the bundle | carrier | `{"bundle": {"notes": [], "recordId": "87bc2471-edc1-5681-81…` | (same) | PASS |
| 574 | carrier/carrier: a header alone is an empty record | carrier | `{"bundle": {"notes": [], "recordId": "87bc2471-edc1-5681-81…` | (same) | PASS |
| 575 | carrier/carrier: unknown lines are kept byte for byte at their place, and a checkpoint after one still belongs to the stream above | carrier | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | (same) | PASS |
| 576 | carrier/carrier: a note of another kind keeps its id, stream and idx unchecked against its bytes, and stays out of the bundle | carrier | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | (same) | PASS |
| 577 | carrier/carrier: bodies the checker can't read become unreadable checkpoints: a newer layout and a truncated one | carrier | `{"bundle": {"notes": [], "recordId": "87bc2471-edc1-5681-81…` | (same) | PASS |
| 578 | carrier/carrier: two stream lines of one streamId stay two streams, each with its own checkpoints | carrier | `{"bundle": {"notes": [], "recordId": "87bc2471-edc1-5681-81…` | (same) | PASS |
| 579 | carrier/carrier: strings escape only quote, backslash and control characters; everything else is raw UTF-8 | carrier | `{"bundle": {"notes": [], "recordId": "87bc2471-edc1-5681-81…` | (same) | PASS |
| 580 | carrier/carrier: integers at 2^53 − 1 round-trip, and empty bytes are an empty string | carrier | `{"bundle": {"notes": [{"hex": "", "signature": ""}], "recor…` | (same) | PASS |
| 581 | carrier/carrier: a note line needs no stream line above it, nor its stream anywhere in the file, and a head may name another record | carrier | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | (same) | PASS |
| 582 | carrier/carrier: a reader keeps lines where it finds them: notes before their stream, and a checkpoint after them | carrier | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | (same) | PASS |
| 583 | carrier/carrier: a note whose bytes aren't a v0 witness note, another version or an idx of 2^53, keeps its line's stream and idx | carrier | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | (same) | PASS |
| 584 | carrier/carrier: a witness note's idx reaches 2^53 − 1, and its line agrees | carrier | `{"bundle": {"notes": [{"hex": "0f647573742e7769746e6573732e…` | (same) | PASS |
| 585 | carrier/carrierRejects: empty input is truncated | carrier | `"truncated"` | (same) | PASS |
| 586 | carrier/carrierRejects: a carrier whose last line has no newline is truncated | carrier | `"truncated"` | (same) | PASS |
| 587 | carrier/carrierRejects: version 1 is unsupportedVersion | carrier | `"unsupportedVersion"` | (same) | PASS |
| 588 | carrier/carrierRejects: a version is refused before the rest of the header is read | carrier | `"unsupportedVersion"` | (same) | PASS |
| 589 | carrier/carrierRejects: a form other than full is unsupportedForm | carrier | `"unsupportedForm"` | (same) | PASS |
| 590 | carrier/carrierRejects: a carrier of another form is unsupportedForm whatever follows | carrier | `"unsupportedForm"` | (same) | PASS |
| 591 | carrier/carrierRejects: a carrier header whose form isn't a string names line 1 | carrier | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 592 | carrier/carrierRejects: a first line that isn't a header | carrier | `"malformedLine"` | (same) | PASS |
| 593 | carrier/carrierRejects: a version that isn't a number | carrier | `"malformedLine"` | (same) | PASS |
| 594 | carrier/carrierRejects: header keys out of order | carrier | `"malformedLine"` | (same) | PASS |
| 595 | carrier/carrierRejects: a space between keys | carrier | `"malformedLine"` | (same) | PASS |
| 596 | carrier/carrierRejects: an unknown header key | carrier | `"malformedLine"` | (same) | PASS |
| 597 | carrier/carrierRejects: a null head instead of none | carrier | `"malformedLine"` | (same) | PASS |
| 598 | carrier/carrierRejects: a head that carries the mark's digest | carrier | `"malformedLine"` | (same) | PASS |
| 599 | carrier/carrierRejects: an uppercase recordId | carrier | `"malformedLine"` | (same) | PASS |
| 600 | carrier/carrierRejects: exportedAt with a leading zero | carrier | `"malformedLine"` | (same) | PASS |
| 601 | carrier/carrierRejects: exportedAt of 2^53 | carrier | `"malformedLine"` | (same) | PASS |
| 602 | carrier/carrierRejects: idx of 2^53 | carrier | `"malformedLine"` | (same) | PASS |
| 603 | carrier/carrierRejects: idx written with an exponent | carrier | `"malformedLine"` | (same) | PASS |
| 604 | carrier/carrierRejects: idx written with a fraction | carrier | `"malformedLine"` | (same) | PASS |
| 605 | carrier/carrierRejects: a negative idx | carrier | `"malformedLine"` | (same) | PASS |
| 606 | carrier/carrierRejects: idx as a string | carrier | `"malformedLine"` | (same) | PASS |
| 607 | carrier/carrierRejects: a checkpoint before any stream line | carrier | `"malformedLine"` | (same) | PASS |
| 608 | carrier/carrierRejects: a blank line | carrier | `"malformedLine"` | (same) | PASS |
| 609 | carrier/carrierRejects: a CRLF line ending | carrier | `"malformedLine"` | (same) | PASS |
| 610 | carrier/carrierRejects: a byte-order mark before the header | carrier | `"malformedLine"` | (same) | PASS |
| 611 | carrier/carrierRejects: a duplicate key | carrier | `"malformedLine"` | (same) | PASS |
| 612 | carrier/carrierRejects: an unknown key in a known line | carrier | `"malformedLine"` | (same) | PASS |
| 613 | carrier/carrierRejects: a known line type with its fields missing | carrier | `"malformedLine"` | (same) | PASS |
| 614 | carrier/carrierRejects: a line type with an uppercase name | carrier | `"malformedLine"` | (same) | PASS |
| 615 | carrier/carrierRejects: a line that names no type | carrier | `"malformedLine"` | (same) | PASS |
| 616 | carrier/carrierRejects: an unknown line holding a control character | carrier | `"malformedLine"` | (same) | PASS |
| 617 | carrier/carrierRejects: an unknown line that isn't closed | carrier | `"malformedLine"` | (same) | PASS |
| 618 | carrier/carrierRejects: base64 whose unused bits aren't zero | carrier | `"malformedLine"` | (same) | PASS |
| 619 | carrier/carrierRejects: base64 without its padding | carrier | `"malformedLine"` | (same) | PASS |
| 620 | carrier/carrierRejects: URL-safe base64 | carrier | `"malformedLine"` | (same) | PASS |
| 621 | carrier/carrierRejects: a newline escaped as \n rather than \u000a | carrier | `"malformedLine"` | (same) | PASS |
| 622 | carrier/carrierRejects: an escape in uppercase hex | carrier | `"malformedLine"` | (same) | PASS |
| 623 | carrier/carrierRejects: an escaped character that needs no escape | carrier | `"malformedLine"` | (same) | PASS |
| 624 | carrier/carrierRejects: an escaped solidus | carrier | `"malformedLine"` | (same) | PASS |
| 625 | carrier/carrierRejects: a raw tab inside a string | carrier | `"malformedLine"` | (same) | PASS |
| 626 | carrier/carrierRejects: bytes that aren't UTF-8 inside a string | carrier | `"malformedLine"` | (same) | PASS |
| 627 | carrier/carrierRejects: a lone newline | carrier | `"malformedLine"` | (same) | PASS |
| 628 | carrier/carrierRejects: a version with a leading zero is another version | carrier | `"unsupportedVersion"` | (same) | PASS |
| 629 | carrier/carrierRejects: a head seq of 2^53 | carrier | `"malformedLine"` | (same) | PASS |
| 630 | carrier/carrierRejects: a head seq with a leading zero | carrier | `"malformedLine"` | (same) | PASS |
| 631 | carrier/carrierRejects: an overlong UTF-8 sequence inside a string | carrier | `"malformedLine"` | (same) | PASS |
| 632 | carrier/carrierRejects: a surrogate encoded as UTF-8 inside a string | carrier | `"malformedLine"` | (same) | PASS |
| 633 | carrier/carrierRejects: an unknown line that isn't UTF-8 | carrier | `"malformedLine"` | (same) | PASS |
| 634 | carrier/carrierRejects: a head with an uppercase recordId | carrier | `"malformedLine"` | (same) | PASS |
| 635 | carrier/carrierRejects: a head of three fields | carrier | `"malformedLine"` | (same) | PASS |
| 636 | carrier/carrierRejects: a head with an uppercase streamId | carrier | `"malformedLine"` | (same) | PASS |
| 637 | carrier/carrierRejects: a head len of 2^53 | carrier | `"malformedLine"` | (same) | PASS |
| 638 | carrier/carrierRejects: a head len with a leading zero | carrier | `"malformedLine"` | (same) | PASS |
| 639 | carrier/carrierRejects: a head whose streamId isn't a UUID | carrier | `"malformedLine"` | (same) | PASS |
| 640 | carrier/carrierRejects: a note line without its id | carrier | `"malformedLine"` | (same) | PASS |
| 641 | carrier/carrierRejects: a note line without its streamId | carrier | `"malformedLine"` | (same) | PASS |
| 642 | carrier/carrierRejects: a note line without its idx | carrier | `"malformedLine"` | (same) | PASS |
| 643 | carrier/carrierRejects: a note line with its id after its streamId | carrier | `"malformedLine"` | (same) | PASS |
| 644 | carrier/carrierRejects: a note line with its idx before its streamId | carrier | `"malformedLine"` | (same) | PASS |
| 645 | carrier/carrierRejects: a note line with its idx after its kind | carrier | `"malformedLine"` | (same) | PASS |
| 646 | carrier/carrierRejects: a note idx of 2^53, on a kind whose bytes aren't checked | carrier | `"malformedLine"` | (same) | PASS |
| 647 | carrier/carrierRejects: a witness note line naming another stream than its bytes | carrier | `"malformedLine"` | (same) | PASS |
| 648 | carrier/carrierRejects: a witness note line naming another idx than its bytes | carrier | `"malformedLine"` | (same) | PASS |
| 649 | carrier/carrierRejects: a witness note line not its bytes' names itself before a later line that isn't its form | carrier | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 650 | carrier/restore: restore: with no live sheet holding its record id, a backup reattaches under it; the head is the text, so the stream starts at the head with no receipt, and the record verifies witnessed in this account | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 651 | carrier/restore: restore: a backup from another account reattaches the same way, and its notes read another account | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 652 | carrier/restore: restore: when a live sheet holds its record id, a backup is a copy: the sheet's own record id, copyOf naming the original, the imported streams as ancestors; every stream verifies, and the original's notes are witnessed through copyOf | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 653 | carrier/restore: restore: a text that differs from the head starts changed-outside, the trimmed diff from the first difference | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 654 | carrier/restore: restore: a copy whose text differs from the head starts changed-outside too | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 655 | carrier/restore: restore: a file that lost its last lines is truncated: its head names a seq past the file, so the stream heals from the last state the file holds, unrecorded | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 656 | carrier/restore: restore: a head that leads the file's checkpoints (pending receipts a crash left) reads as truncated, and heals the same way | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 657 | carrier/restore: restore: with no head, the stream starts empty and its seq 1 is the whole text, unrecorded | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 658 | carrier/restore: restore: a head whose stream the file lacks is truncated, and the stream starts empty | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 659 | carrier/restore: restore: a head naming another record isn't truncated, and the stream starts empty | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 660 | carrier/restore: restore: an empty record and an empty text write the genesis alone | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 661 | carrier/restore: restore: a second stream line for one stream isn't filed, nor are its checkpoints | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 662 | carrier/restore: restore: unknown lines aren't filed, and a checkpoint after one still belongs to the stream above | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 663 | carrier/restore: restore: a note of another kind is filed under its line's id and stream | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 664 | carrier/restore: restore: a copy of a restored copy reaches back two records through copyOf, and every stream verifies | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 665 | carrier/restore: restore: a head the file reaches that won't replay (a checkpoint without its openings) starts empty and isn't truncated | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 666 | carrier/restore: restore: a truncated head whose last held state won't replay starts empty, truncated | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 667 | carrier/restore: restore: a second checkpoint for one idx and a second note for one row id aren't filed | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 668 | carrier/restore: restore: a stream line whose genesis won't decode is filed under the header's record id and a zero recorder | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 669 | carrier/restore: restore: a head whose len the replay doesn't reach is no base, and isn't truncated | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 670 | carrier/restore: restore: a changed-outside diff between two emoji that share a high surrogate replaces the whole character | - | - | - | OUT OF SCOPE: recorder: restoring a backup (Appendix A.10) |
| 671 | carrier/carrierRejects: a first line that isn't a header names line 1 | carrier | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 672 | carrier/carrierRejects: a checkpoint before any stream line names its own line | carrier | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 673 | carrier/carrierRejects: an idx of 2^53 names its checkpoint's line | carrier | `{"error": "malformedLine", "line": 3}` | (same) | PASS |
| 674 | carrier/carrierRejects: bytes that aren't UTF-8 inside a string name their line | carrier | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 675 | redact/assemble: concurrent redactions from two devices merge, redacted winning per token, and the merge verifies clean | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 676 | redact/assemble: the original openings still live beside a redacted form read as the redaction, never the words | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 677 | redact/assemble: overlapping redactions from two devices merge into one run | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 678 | redact/assemble: a label's run merged from two devices' redactions is bounded by both redact receipts together | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 679 | redact/assemble: a full redaction from one device wins over another's partial form | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 680 | redact/assemble: forms whose run lengths disagree don't merge: the checkpoint reads as two copies, altered, and counts as missing words | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 681 | redact/assemble: forms whose token counts disagree don't merge | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 682 | redact/assemble: a form that won't decode doesn't merge with a good one | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 683 | redact/assemble: forms holding different opening counts don't merge | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 684 | redact/assemble: forms whose merged run would reach 2^53 don't merge | assemble + 1-6 (verify half) | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | `{"bundle": {"notes": [], "recordId": "6a0f3c9e-2b1d-4e8a-9c…` | PASS |
| 685 | redact/verify: a label's redacted runs inside its redact receipt's length verify clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 686 | redact/verify: a label's redacted run longer than its redact receipts' length is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 687 | redact/verify: a label's redacted runs each inside the bound but together past it are altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 688 | redact/verify: a label's redacted run shorter than one unit per token is altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 689 | redact/verify: a label's runs at exactly the bound verify clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 690 | redact/verify: a label no redact receipt names has no upper bound: its words are unavailable, not altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 691 | redact/verify: a label no redact receipt names still holds each run to one unit per token | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 692 | redact/verify: a label's runs totaling one past the bound held at 2^53 are altered | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 693 | redact/verify: a label's runs totaling exactly the bound held at 2^53 verify clean | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 694 | redact/verify: a redact receipt where its stream's walk stopped doesn't count toward a label's bound | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 695 | redact/verify: duplicate copies of one redact receipt count once toward a label's bound | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 696 | redact/verify: a label's runs at the bound two redact receipts give together verify clean beside a duplicate copy | 1-6 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": null…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 697 | redact/plan: a partial redaction: a word inside one receipt withholds its token and keeps the rest, and verifies as redacted | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 698 | redact/plan: a full redaction: a receipt whose every token is withheld becomes 0x03, and verifies as redacted | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 699 | redact/plan: a word typed across two receipts is targeted in both and counted once | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 700 | redact/plan: a second redaction over a redacted checkpoint withholds only its own tokens, merged over the first | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 701 | redact/plan: a passage reaches a take, a template and a restored copy of its sheet | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 702 | redact/plan: both ways: a redaction in a restored copy reaches the original it was copied from, though neither names the other | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 703 | redact/plan: both ways: a redaction in a take reaches the source sheet it was taken from | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 704 | redact/plan: a take of a take and a paste into another sheet, followed hop by hop | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 705 | redact/plan: a copy taken before the passage was typed, and one pasted with no source, keep their words | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 706 | redact/plan: targets run by stream in the order the record lists them, a joining stream listed before the one it joins | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 707 | redact/plan: an undo that puts the passage back holds a copy of its units | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 708 | redact/plan: an embedded arrived copies the state its from names, and one naming a seq no record holds leaves its record unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 709 | redact/plan: a record whose replay stops after the passage keeps what it reached, unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 710 | redact/plan: a take whose source failed before the state it copied can't tell what it holds, so it's unplannable too | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 711 | redact/plan: a by-reference arrived with no readable from stops the replay, as the tally stops | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 712 | redact/plan: a held opening whose words don't come to insLen is withheld whole, as 0x03 | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 713 | redact/plan: a receipt holding the passage whose opening isn't held here takes a whole-receipt target and no row | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 714 | redact/plan: a pending receipt holding the passage asks for its stream's pending rows to close first | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 715 | redact/plan: a linked record whose rows won't read is unplannable, never guessed past | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 716 | redact/plan: a link naming a seq no record holds leaves the record holding it unplannable, not planned against an older state | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 717 | redact/plan: an undo whose opening isn't held puts back the words it removed, so the passage's words count in full | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 718 | redact/plan: a record a failed one blocked can't vouch for what it copied on, so every hop after a failure is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 719 | redact/plan: checkpoints whose stream row is missing make their record unreadable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 720 | redact/plan: a passage on a stream its record doesn't hold can't be placed, so its record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 721 | redact/plan: a sound record answering a link keeps the record it copies into plannable, though another holder of the span failed | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 722 | redact/plan: pending rows whose stream row is missing make their record unreadable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 723 | redact/plan: a link into a stream of a held record this device doesn't hold can't be answered, so the record it copies into is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 724 | redact/plan: an embedded arrived whose from names a stream the record doesn't hold makes its record unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 725 | redact/plan: a passage at a seq its stream doesn't hold can't be placed, so its record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 726 | redact/plan: a pending copy in a record that is unplannable anyway reports the failure, not pendingTarget | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 727 | redact/plan: a copy's words count against the whole passage: one starting on a spacing mark doesn't count the mark as a word | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 728 | redact/plan: a copy's words count against the whole passage: a gap of two after a prepended mark keeps the words on either side apart | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 729 | redact/plan: a link to a seq the original holds is answered there, not from a restored copy's older state, so a take of other text isn't redacted | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 730 | redact/plan: with no record at a link's seq, neither the original's older state nor a restored copy's answers it, so the take is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 731 | redact/plan: a holder whose replay stops before a link's seq leaves the link unanswered, so another holder's older state doesn't answer it | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 732 | redact/plan: a restored copy's embedded arrived naming its original is answered at its from's seq by the original, not from the copy's older state | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 733 | redact/plan: a take of a seq this device hasn't received, whose missing receipt put text ahead of the passage, is unplannable, not planned against the older state | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 734 | redact/plan: a source span that runs past the state at its seq can't say what it copied, so the record holding it is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 735 | redact/plan: an embedded arrived whose from runs past the state at its seq can't say what it copied, so its record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 736 | redact/plan: an embedded arrived whose from names less than the whole state at its seq can't say what it copied, so its record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 737 | redact/plan: a passage that runs past the state it names can't be placed, so its record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 738 | redact/plan: a passage of negative length can't be placed, so its record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 739 | redact/plan: a passage cutting a word whose rest the head keeps withholds a unit the head holds | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 740 | redact/plan: a passage whose tokens left the head whole withholds nothing the head holds | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 741 | redact/plan: each record's plan reads its own head: a copy's record keeps a withheld word's rest while the passage's doesn't | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 742 | redact/plan: a word's rest an undo put back is read from the undo's own opening, so withholding the word leaves the head readable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 743 | redact/plan: a whole-receipt target withholds every unit its receipt entered, the head's included | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 744 | redact/plan: a head the record doesn't hold can't vouch for the page, so the record is unplannable | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 745 | redact/plan: a paste within the sheet holding the passage has its word withheld whole, so the head keeping the word's rest is flagged | - | - | - | OUT OF SCOPE: recorder: planning a redaction (Appendix A.9) |
| 746 | digest/leaf: a note signed an hour into its digest's day | digest | `{"leaf": "aba4106c2038b5e93ccb2f8541161628fa61349e02792ff6f…` | (same) | PASS |
| 747 | digest/leaf: a note signed midday on its digest's day | digest | `{"leaf": "fd39609ea9ab64fa3490a30db21f44b488e5cbd293c9561fe…` | (same) | PASS |
| 748 | digest/leaf: a note signed the last second of its digest's day | digest | `{"leaf": "2d3d80bd32b0ee7a7ba7a2d66d2a501e80c2d7d0fb4f52b4b…` | (same) | PASS |
| 749 | digest/leaf: a note signed at its day's first second | digest | `{"leaf": "dc5be856644337f6c0ce4840e3274b06287c4c0d0f77bbfa0…` | (same) | PASS |
| 750 | digest/leaf: a note signed one second before its digest's day is off the day | digest | `{"refusal": "offDay"}` | (same) | PASS |
| 751 | digest/leaf: a note signed one second after its digest's day is off the day | digest | `{"refusal": "offDay"}` | (same) | PASS |
| 752 | digest/leaf: a note of another version doesn't parse as a digest's note | digest | `{"refusal": "noteMalformed"}` | (same) | PASS |
| 753 | digest/leaf: a note cut short doesn't parse | digest | `{"refusal": "noteMalformed"}` | (same) | PASS |
| 754 | digest/leaf: a note with trailing bytes doesn't parse | digest | `{"refusal": "noteMalformed"}` | (same) | PASS |
| 755 | digest/leaf: a signature that isn't 64 bytes | digest | `{"refusal": "noteMalformed"}` | (same) | PASS |
| 756 | digest/leaf: a note off its day with a short signature is malformed first | digest | `{"refusal": "noteMalformed"}` | (same) | PASS |
| 757 | digest/node: a node over two children, left first | digest | `"463da8eb8cd37a939f6f9380f6fd0f6751ac23d3f8409f69ff89933860…` | (same) | PASS |
| 758 | digest/node: swapping the children changes the node | digest | `"6d61a5612b7574a1bf02f551141f3355f4f9cd84fe9563fdff44c5af8b…` | (same) | PASS |
| 759 | digest/root: a root over one leaf | digest | `"f820f870686955dbb395467ca034f379ff06a0369b57d191a60474f8f4…` | (same) | PASS |
| 760 | digest/root: a root commits to its day | digest | `"c6cf461654584e752fd9f70b950b4e590eb246b43407962a1270b3c6b7…` | (same) | PASS |
| 761 | digest/root: a root commits to its leaf count | digest | `"e259e97d9010fb7d309bee2711c7f1a6931d78264420b3d23ff3e36511…` | (same) | PASS |
| 762 | digest/root: day 0 at the epoch | digest | `"777c1c2224a666a491681942b455c09c9978baa95e8919605670bdec01…` | (same) | PASS |
| 763 | digest/tree: one leaf is its own top | digest | `{"paths": ["00"], "root": "f820f870686955dbb395467ca034f379…` | (same) | PASS |
| 764 | digest/tree: two leaves pair | digest | `{"paths": ["0101fd39609ea9ab64fa3490a30db21f44b488e5cbd293c…` | (same) | PASS |
| 765 | digest/tree: three leaves promote the third | digest | `{"paths": ["0201aba4106c2038b5e93ccb2f8541161628fa61349e027…` | (same) | PASS |
| 766 | digest/tree: five leaves promote the fifth twice | digest | `{"paths": ["0301a2a79224cda1f18c8cae1cdf20f920c13aadc99638e…` | (same) | PASS |
| 767 | digest/tree: leaves are sorted bytewise and counted once | digest | `{"paths": ["0201aba4106c2038b5e93ccb2f8541161628fa61349e027…` | (same) | PASS |
| 768 | digest/path: leaf 0 of three | digest | `{"index": 0, "root": "522104bdb67fb612d8e832c3345d1606d0ea9…` | (same) | PASS |
| 769 | digest/path: leaf 1 of three | digest | `{"index": 1, "root": "522104bdb67fb612d8e832c3345d1606d0ea9…` | (same) | PASS |
| 770 | digest/path: leaf 2 of three | digest | `{"index": 2, "root": "522104bdb67fb612d8e832c3345d1606d0ea9…` | (same) | PASS |
| 771 | digest/path: leaf 0 of five | digest | `{"index": 0, "root": "7ec4e61222ecad2a3bc6747697622ed17fc6c…` | (same) | PASS |
| 772 | digest/path: leaf 3 of five | digest | `{"index": 3, "root": "7ec4e61222ecad2a3bc6747697622ed17fc6c…` | (same) | PASS |
| 773 | digest/path: leaf 4 of five | digest | `{"index": 4, "root": "7ec4e61222ecad2a3bc6747697622ed17fc6c…` | (same) | PASS |
| 774 | digest/path: a lone leaf has no steps | digest | `{"index": 0, "root": "f820f870686955dbb395467ca034f379ff06a…` | (same) | PASS |
| 775 | digest/path: a step past the top | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 776 | digest/path: a missing step | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 777 | digest/path: a step where the node is promoted | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 778 | digest/path: a side byte other than 0 or 1 | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 779 | digest/path: trailing bytes after the steps | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 780 | digest/path: a path cut short | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 781 | digest/path: a step for a lone leaf | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 782 | digest/path: no leaves | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 783 | digest/path: a non-minimal step count | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 784 | digest/path: a leaf that isn't 32 bytes | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 785 | digest/path: a negative day | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 786 | digest/path: a day of 2^53 | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 787 | digest/path: a leaf count of 2^53, with a path that fits its shape | digest | `{"refusal": "pathMalformed"}` | (same) | PASS |
| 788 | digest/stamp: a header whose work meets its own easy target but not the pinned minimum | digest | `{"refusal": "headerBelowMinimum"}` | (same) | PASS |
| 789 | digest/stamp: Bitcoin's genesis block header carries real work, under the pinned minimum | digest | `{"refusal": "headerBelowMinimum"}` | (same) | PASS |
| 790 | digest/stamp: an easy header whose hash misses its own target fails work before the pin | digest | `{"refusal": "headerWork"}` | (same) | PASS |
| 791 | digest/stamp: a header at the pinned target whose hash misses it | digest | `{"refusal": "headerWork"}` | (same) | PASS |
| 792 | digest/stamp: a header whose target is negative | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 793 | digest/stamp: a header whose target is zero | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 794 | digest/stamp: a header whose target overflows 256 bits by its top mantissa byte | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 795 | digest/stamp: a header whose target overflows 256 bits by its middle mantissa byte | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 796 | digest/stamp: a header whose target overflows 256 bits whole | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 797 | digest/stamp: a header whose target rounds to zero | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 798 | digest/stamp: a header one byte short | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 799 | digest/stamp: a header one byte long | digest | `{"refusal": "headerMalformed"}` | (same) | PASS |
| 800 | digest/stamp: a SHA-1 op is outside the subset | digest | `{"refusal": "proofUnsupported"}` | (same) | PASS |
| 801 | digest/stamp: a fork is outside the subset | digest | `{"refusal": "proofUnsupported"}` | (same) | PASS |
| 802 | digest/stamp: a pending attestation is outside the subset | digest | `{"refusal": "proofUnsupported"}` | (same) | PASS |
| 803 | digest/stamp: an unknown op byte | digest | `{"refusal": "proofUnsupported"}` | (same) | PASS |
| 804 | digest/stamp: a proof with no attestation | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 805 | digest/stamp: an empty proof | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 806 | digest/stamp: a proof cut inside an append | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 807 | digest/stamp: bytes after the attestation | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 808 | digest/stamp: an attestation whose height has a trailing byte | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 809 | digest/stamp: an attestation whose height is cut short | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 810 | digest/stamp: a non-minimal append length | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 811 | digest/stamp: an append of 4,097 bytes | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 812 | digest/stamp: a message grown past 4,096 bytes | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 813 | digest/stamp: 1,025 ops | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 814 | digest/stamp: an unknown op byte as the 1,025th op is over the op bound first | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 815 | digest/stamp: a pending attestation whose payload is cut short is malformed first | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 816 | digest/stamp: an empty append | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 817 | digest/stamp: an empty prepend | digest | `{"refusal": "proofMalformed"}` | (same) | PASS |
| 818 | digest/stamp: a message of exactly 4,096 bytes and 1,024 ops reads | digest | `{"refusal": "headerBelowMinimum"}` | (same) | PASS |
| 819 | digest/stamp: the proof is read before the header | digest | `{"refusal": "proofUnsupported"}` | (same) | PASS |
| 820 | digest/stamp: the real proof of this corpus's three-leaf day, posted to https://alice.btc.calendar.opentimestamps.org/digest at 2026-11-18T20:45:48Z, upgraded from its /timestamp at 2026-11-19T00:50:00Z, header from https://blockstream.info/api/block/00000000000000000000fcb736af098ea1de62831d701543377400272d5cb2d0/header | digest | `{"blockHash": "00000000000000000000fcb736af098ea1de62831d70…` | (same) | PASS |
| 821 | digest/stamp: the real proof from another root misses the Merkle root of the real proof's Bitcoin block 976483 | digest | `{"refusal": "proofMismatch"}` | (same) | PASS |
| 822 | digest/stamp: the header of the real proof's Bitcoin block 976483 with one nonce bit flipped misses its own target | digest | `{"refusal": "headerWork"}` | (same) | PASS |
| 823 | share/roundTrip: a full envelope round-trips, keeping an unknown line and a second record line byte for byte where they stand | envelope | `{"envelope": {"form": "full", "id": "0f1e2d3c-4b5a-4968-877…` | (same) | PASS |
| 824 | share/roundTrip: a shape envelope round-trips with its claims, an unknown line in its carrier and one after its claims | envelope | `{"envelope": {"form": "shape", "id": "a1b2c3d4-e5f6-4a7b-8c…` | (same) | PASS |
| 825 | share/roundTrip: an unknown line before the first record is kept where it stands | envelope | `{"envelope": {"form": "full", "id": "5d4c3b2a-1908-4f7e-a6d…` | (same) | PASS |
| 826 | share/roundTrip: a second record between the title and the view is kept where it stands | envelope | `{"envelope": {"form": "full", "id": "5d4c3b2a-1908-4f7e-a6d…` | (same) | PASS |
| 827 | share/write: one Full envelope is written from a two-stream record's rows, its record the backup's carrier | - | - | - | OUT OF SCOPE: recorder: writing a share from its own state (Appendix A.11) |
| 828 | share/write: one shape envelope is written: the day it was made, no minute, and each sitting on the writer's own calendar, here the evening before the UTC day | - | - | - | OUT OF SCOPE: recorder: writing a share from its own state (Appendix A.11) |
| 829 | share/twin: a clean two-stream record: its shape verifies as its Full twin, every coverage minute null | shape (+1-6 on both bundles) | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | PASS |
| 830 | share/twin: a checkpoint whose stored hash isn't its own reads altered in both forms, and the walk stops there in both | shape (+1-6 on both bundles) | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | PASS |
| 831 | share/twin: a body that won't read is written as an unreadable line, and both forms report it at step 1 | shape (+1-6 on both bundles) | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | PASS |
| 832 | share/twin: a genesis without a device is altered in Full; the shape, which withholds it, walks its checkpoints | shape (+1-6 on both bundles) | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | `{"shape": "{\"version\":0,\"form\":\"shape\",\"recordId\":\…` | PASS |
| 833 | share/rejects: empty input is truncated | envelope | `"truncated"` | (same) | PASS |
| 834 | share/rejects: an envelope whose last line has no newline is truncated | envelope | `"truncated"` | (same) | PASS |
| 835 | share/rejects: envelope 1 is unsupportedVersion | envelope | `"unsupportedVersion"` | (same) | PASS |
| 836 | share/rejects: a form other than full or shape is unsupportedForm | envelope | `"unsupportedForm"` | (same) | PASS |
| 837 | share/rejects: a shape envelope's madeAt off its UTC day is malformedLine | envelope | `"malformedLine"` | (same) | PASS |
| 838 | share/rejects: an unknown header key | envelope | `"malformedLine"` | (same) | PASS |
| 839 | share/rejects: no record line | envelope | `"malformedLine"` | (same) | PASS |
| 840 | share/rejects: a title before the record | envelope | `"malformedLine"` | (same) | PASS |
| 841 | share/rejects: no view line | envelope | `"malformedLine"` | (same) | PASS |
| 842 | share/rejects: two title lines | envelope | `"malformedLine"` | (same) | PASS |
| 843 | share/rejects: a view that isn't true or false | envelope | `"malformedLine"` | (same) | PASS |
| 844 | share/rejects: a claims line in a full envelope | envelope | `"malformedLine"` | (same) | PASS |
| 845 | share/rejects: a shape envelope without counts | envelope | `"malformedLine"` | (same) | PASS |
| 846 | share/rejects: a shape envelope without its redacted line | envelope | `"malformedLine"` | (same) | PASS |
| 847 | share/rejects: claims out of order: an arrival before counts | envelope | `"malformedLine"` | (same) | PASS |
| 848 | share/rejects: claims out of order: a sitting before an arrival | envelope | `"malformedLine"` | (same) | PASS |
| 849 | share/rejects: a sitting whose day isn't YYYY-MM-DD | envelope | `"malformedLine"` | (same) | PASS |
| 850 | share/rejects: an arrival with a null device instead of none | envelope | `"malformedLine"` | (same) | PASS |
| 851 | share/rejects: a full envelope whose record is a shape carrier | envelope | `"malformedLine"` | (same) | PASS |
| 852 | share/rejects: a shape envelope whose record is a Full carrier | envelope | `"malformedLine"` | (same) | PASS |
| 853 | share/rejects: a record whose carrier doesn't read | envelope | `"malformedLine"` | (same) | PASS |
| 854 | share/rejects: a version 7 envelope id is malformedLine | envelope | `"malformedLine"` | (same) | PASS |
| 855 | share/rejects: a version 4 envelope id of another variant is malformedLine | envelope | `"malformedLine"` | (same) | PASS |
| 856 | share/rejects: a shape envelope with a version 1 id is malformedLine | envelope | `"malformedLine"` | (same) | PASS |
| 857 | share/rejects: a shape envelope whose view shows times of day | envelope | `"malformedLine"` | (same) | PASS |
| 858 | share/rejects: a view before the title | envelope | `"malformedLine"` | (same) | PASS |
| 859 | share/rejects: two view lines | envelope | `"malformedLine"` | (same) | PASS |
| 860 | share/rejects: a shape envelope with two counts lines | envelope | `"malformedLine"` | (same) | PASS |
| 861 | share/rejects: a shape envelope with two redacted lines | envelope | `"malformedLine"` | (same) | PASS |
| 862 | share/rejects: a header whose envelope version has no digits | envelope | `"malformedLine"` | (same) | PASS |
| 863 | share/rejects: a record carrier in base64 that isn't canonical | envelope | `"malformedLine"` | (same) | PASS |
| 864 | share/shapeRejects: version 1 is unsupportedVersion | shape | `"unsupportedVersion"` | (same) | PASS |
| 865 | share/shapeRejects: a Full carrier is unsupportedForm to the shape reader | shape | `"unsupportedForm"` | (same) | PASS |
| 866 | share/shapeRejects: an exportedAt in a shape header | shape | `"malformedLine"` | (same) | PASS |
| 867 | share/shapeRejects: a stream line carrying its role | shape | `"malformedLine"` | (same) | PASS |
| 868 | share/shapeRejects: a stream line carrying its genesis | shape | `"malformedLine"` | (same) | PASS |
| 869 | share/shapeRejects: a genesisHash that isn't 32 bytes | shape | `"malformedLine"` | (same) | PASS |
| 870 | share/shapeRejects: a note line | shape | `"malformedLine"` | (same) | PASS |
| 871 | share/shapeRejects: a checkpoint before any stream line | shape | `"malformedLine"` | (same) | PASS |
| 872 | share/shapeRejects: receiptHashes whose length isn't a multiple of 32 | shape | `"malformedLine"` | (same) | PASS |
| 873 | share/shapeRejects: a prev that isn't 32 bytes | shape | `"malformedLine"` | (same) | PASS |
| 874 | share/shapeRejects: a checkpoint line carrying its body | shape | `"malformedLine"` | (same) | PASS |
| 875 | share/shapeRejects: an unreadable line carrying a header field | shape | `"malformedLine"` | (same) | PASS |
| 876 | share/shapeRejects: an unreadable reason other than malformed or unsupportedVersion | shape | `"malformedLine"` | (same) | PASS |
| 877 | share/shapeRejects: a minuteCommit that isn't 32 bytes | shape | `"malformedLine"` | (same) | PASS |
| 878 | share/shapeRejects: a checkpoint line with a minute | shape | `"malformedLine"` | (same) | PASS |
| 879 | share/stampLine: the writer keeps only the paths of notes the envelope holds, sorted | stamps | `{"line": {"day": 20775, "header": "00a00920183555e8ed7f43ca…` | (same) | PASS |
| 880 | share/stampLine: the writer keeps every path of a complete envelope, sorted | stamps | `{"line": {"day": 20775, "header": "00a00920183555e8ed7f43ca…` | (same) | PASS |
| 881 | share/stampLine: the writer drops the path of a countersigned note the record dropped | stamps | `{"line": {"day": 20776, "header": "00a00920183555e8ed7f43ca…` | (same) | PASS |
| 882 | share/roundTrip: a full envelope round-trips with two stamp lines after its other lines, a malformed one's bytes kept as they stand | envelope | `{"envelope": {"form": "full", "id": "0f1e2d3c-4b5a-4968-877…` | (same) | PASS |
| 883 | share/roundTrip: a shape envelope round-trips with a stamp line | envelope | `{"envelope": {"form": "shape", "id": "a1b2c3d4-e5f6-4a7b-8c…` | (same) | PASS |
| 884 | share/rejects: a stamp line whose paths aren't ascending by leaf | envelope | `"malformedLine"` | (same) | PASS |
| 885 | share/rejects: a stamp line with no path | envelope | `"malformedLine"` | (same) | PASS |
| 886 | share/rejects: two stamp lines for one day | envelope | `"malformedLine"` | (same) | PASS |
| 887 | share/rejects: a stamp line with its keys out of order | envelope | `"malformedLine"` | (same) | PASS |
| 888 | share/stampLine: the writer writes no line for a day the envelope holds no note on | stamps | `{"line": null}` | (same) | PASS |
| 889 | share/stampLine: the writer keeps the paths of a shape envelope's day-summary entries dated the digest's day, sorted | stamps | `{"line": {"day": 20775, "header": "00a00920183555e8ed7f43ca…` | (same) | PASS |
| 890 | share/stampLine: the writer drops the path of a note whose checkpoint the record doesn't hold | stamps | `{"line": {"day": 20775, "header": "00a00920183555e8ed7f43ca…` | (same) | PASS |
| 891 | share/stampLine: the writer drops the path of a day-summary entry whose checkpoint the shape doesn't hold | stamps | `{"line": {"day": 20775, "header": "00a00920183555e8ed7f43ca…` | (same) | PASS |
| 892 | share/roundTrip: a later record line after a stamp line is kept where it stands | envelope | `{"envelope": {"form": "full", "id": "0f1e2d3c-4b5a-4968-877…` | (same) | PASS |
| 893 | share/rejects: a stamp line naming one leaf twice | envelope | `"malformedLine"` | (same) | PASS |
| 894 | share/rejects: stamp lines whose days descend | envelope | `"malformedLine"` | (same) | PASS |
| 895 | share/rejects: a stamp line before the first record line | envelope | `"malformedLine"` | (same) | PASS |
| 896 | share/rejects: a stamp line with a space inside its paths | envelope | `"malformedLine"` | (same) | PASS |
| 897 | share/roundTrip: an older writer's restate, its countersignature after a stamp line it kept, round-trips | envelope | `{"envelope": {"form": "full", "id": "e7e1a000-1111-4222-833…` | (same) | PASS |
| 898 | share/roundTrip: a shape envelope's day summary after a stamp line round-trips | envelope | `{"envelope": {"form": "shape", "id": "e7e1a000-1111-4222-83…` | (same) | PASS |
| 899 | share/rejects: an uppercase envelope id is malformedLine | envelope | `"malformedLine"` | (same) | PASS |
| 900 | share/rejects: a full envelope whose record is a version 1 carrier names its unsupportedVersion | envelope | `{"error": "malformedLine", "line": 2, "record": "unsupporte…` | (same) | PASS |
| 901 | share/rejects: a shape envelope whose record is a version 1 shape carrier names its unsupportedVersion | envelope | `{"error": "malformedLine", "record": "unsupportedVersion"}` | (same) | PASS |
| 902 | share/rejects: a full envelope whose record is a carrier of a form neither reader reads names its unsupportedForm | envelope | `{"error": "malformedLine", "record": "unsupportedForm"}` | (same) | PASS |
| 903 | share/rejects: a full envelope whose record is a shape carrier names no newer refusal | envelope | `{"error": "malformedLine", "record": null}` | (same) | PASS |
| 904 | share/rejects: a shape envelope whose record is a Full carrier names no newer refusal | envelope | `{"error": "malformedLine", "record": null}` | (same) | PASS |
| 905 | share/rejects: a record whose carrier doesn't read names no newer refusal | envelope | `{"error": "malformedLine", "record": null}` | (same) | PASS |
| 906 | share/shapeRejects: a shape carrier's genesisHash that isn't 32 bytes names its stream's line | shape | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 907 | share/rejects: an envelope header whose version has no digits names line 1 | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 908 | share/rejects: a version 7 envelope id names line 1 | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 909 | share/rejects: an envelope of an unknown form is unsupportedForm, though its id is uppercase | envelope | `"unsupportedForm"` | (same) | PASS |
| 910 | share/rejects: an envelope of an unknown form is unsupportedForm whatever its id string, madeAt and later lines hold | envelope | `"unsupportedForm"` | (same) | PASS |
| 911 | share/rejects: an envelope header whose id isn't a string names line 1, its form unread | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 912 | share/rejects: an uppercase envelope id names line 1 before a later line that isn't its form | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 913 | share/rejects: an envelope header whose id is a JSON string but not an S names line 1, its form unread | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 914 | share/rejects: an envelope header whose form isn't a string names line 1 | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 915 | share/rejects: a stamp line whose day doesn't ascend names itself before a later line out of the writer's order | envelope | `{"error": "malformedLine", "line": 6}` | (same) | PASS |
| 916 | share/rejects: a line out of the writer's order names itself before a later stamp line whose day doesn't ascend | envelope | `{"error": "malformedLine", "line": 5}` | (same) | PASS |
| 917 | share/rejects: a shape envelope's view true names itself before a later second title | envelope | `{"error": "malformedLine", "line": 4}` | (same) | PASS |
| 918 | share/rejects: a shape envelope's madeAt off its UTC day names line 1 | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 919 | share/rejects: a claims line in a full envelope names its own line | envelope | `{"error": "malformedLine", "line": 7}` | (same) | PASS |
| 920 | share/rejects: an envelope with no view line names its last line | envelope | `{"error": "malformedLine", "line": 3}` | (same) | PASS |
| 921 | share/rejects: a shape envelope without counts names its last line | envelope | `{"error": "malformedLine", "line": 10}` | (same) | PASS |
| 922 | share/rejects: a record whose carrier doesn't read names the record's line | envelope | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 923 | share/rejects: two stamp lines for one day name the second | envelope | `{"error": "malformedLine", "line": 6}` | (same) | PASS |
| 924 | share/rejects: a record whose carrier breaks at its own line 3 names the record's line, not the carrier's | envelope | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 925 | share/rejects: a shape envelope whose record is a carrier of a form neither reader reads names its unsupportedForm | envelope | `{"error": "malformedLine", "record": "unsupportedForm"}` | (same) | PASS |
| 926 | share/rejects: no record line names the first known line, not the last | envelope | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 927 | share/rejects: a view that isn't true or false names its own line | envelope | `{"error": "malformedLine", "line": 4}` | (same) | PASS |
| 928 | share/rejects: an arrival with a null device names its own line | envelope | `{"error": "malformedLine", "line": 7}` | (same) | PASS |
| 929 | share/rejects: a line not its form names itself before a known line before any record | envelope | `{"error": "malformedLine", "line": 3}` | (same) | PASS |
| 930 | share/rejects: an unknown line before a record-less title names the title, the first known line | envelope | `{"error": "malformedLine", "line": 3}` | (same) | PASS |
| 931 | share/rejects: a stamp line before the first record line names itself | envelope | `{"error": "malformedLine", "line": 2}` | (same) | PASS |
| 932 | share/rejects: a stamp line with no path names itself before a known line before any record | envelope | `{"error": "malformedLine", "line": 3}` | (same) | PASS |
| 933 | share/rejects: a version 7 envelope id names line 1 before a stamp line whose leaves descend | envelope | `{"error": "malformedLine", "line": 1}` | (same) | PASS |
| 934 | share/rejects: a view that isn't true or false names its own line before a version 7 envelope id | envelope | `{"error": "malformedLine", "line": 4}` | (same) | PASS |
| 935 | statements/countersign: a countersignature over two streams' confirmed notes, with its server and bound times to the second | statements | `{"hex": "13647573742e636f756e7465727369676e2e7630376cda1c55…` | (same) | PASS |
| 936 | statements/countersign: a countersignature carries the requester's tag for each other record the copy chain reaches, in record order | statements | `{"hex": "13647573742e636f756e7465727369676e2e7630376cda1c55…` | (same) | PASS |
| 937 | statements/countersign: a shape share's countersignature carries whole UTC days, and a countersignature may name no stream | statements | `{"hex": "13647573742e636f756e7465727369676e2e7630376cda1c55…` | (same) | PASS |
| 938 | statements/day: a day summary relays each stream's genesis facts and dates each note by UTC day with its live and attested bits | statements | `{"hex": "0b647573742e6461792e7630376cda1c55a37562e7e1a00011…` | (same) | PASS |
| 939 | statements/countersignRejects: a countersignature with streams out of ascending order is refused | statements | `"invalidValue"` | (same) | PASS |
| 940 | statements/countersignRejects: a countersignature with one stream listed twice is refused | statements | `"invalidValue"` | (same) | PASS |
| 941 | statements/countersignRejects: a countersignature with a stream with no notes is refused | statements | `"invalidValue"` | (same) | PASS |
| 942 | statements/countersignRejects: a countersignature with a stream's notes out of ascending order is refused | statements | `"invalidValue"` | (same) | PASS |
| 943 | statements/countersignRejects: a countersignature with a note listed twice is refused | statements | `"invalidValue"` | (same) | PASS |
| 944 | statements/countersignRejects: a countersignature with a bound time after its server time is refused | statements | `"invalidValue"` | (same) | PASS |
| 945 | statements/countersignRejects: a countersignature with a byte past its ext is refused | statements | `"trailingBytes"` | (same) | PASS |
| 946 | statements/countersignRejects: a countersignature with chain tags out of ascending record order is refused | statements | `"invalidValue"` | (same) | PASS |
| 947 | statements/countersignRejects: a countersignature with one chain record tagged twice is refused | statements | `"invalidValue"` | (same) | PASS |
| 948 | statements/countersignRejects: a countersignature with a chain tag for its own record is refused | statements | `"invalidValue"` | (same) | PASS |
| 949 | statements/countersignRejects: a countersignature with cut short inside its notes is refused | statements | `"truncated"` | (same) | PASS |
| 950 | statements/countersignRejects: a countersignature under another version of its tag is refused | statements | `"unsupportedVersion"` | (same) | PASS |
| 951 | statements/countersignRejects: a countersignature under another object's tag is refused | statements | `"invalidValue"` | (same) | PASS |
| 952 | statements/dayRejects: a day summary with streams out of ascending order is refused | statements | `"invalidValue"` | (same) | PASS |
| 953 | statements/dayRejects: a day summary with entries out of ascending noteId order is refused | statements | `"invalidValue"` | (same) | PASS |
| 954 | statements/dayRejects: a day summary with an entry listed twice is refused | statements | `"invalidValue"` | (same) | PASS |
| 955 | statements/dayRejects: a day summary with an entry on a stream it doesn't list is refused | statements | `"invalidValue"` | (same) | PASS |
| 956 | statements/dayRejects: a day summary with an entry at idx 0 is refused | statements | `"invalidValue"` | (same) | PASS |
| 957 | statements/dayRejects: a day summary with a flag bit above live and attested is refused | statements | `"invalidValue"` | (same) | PASS |
| 958 | statements/dayRejects: a day summary with a byte past its ext is refused | statements | `"trailingBytes"` | (same) | PASS |
| 959 | statements/dayRejects: a day summary with cut short inside an entry is refused | statements | `"truncated"` | (same) | PASS |
| 960 | statements/dayRejects: a day summary with another version of its tag is refused | statements | `"unsupportedVersion"` | (same) | PASS |
| 961 | statements/leaf: an entry's leaf from its checkpoint hash and note digest is the leaf of its note: digest.leaf "a note signed an hour into its digest's day" | statements | `{"leaf": "aba4106c2038b5e93ccb2f8541161628fa61349e02792ff6f…` | (same) | PASS |
| 962 | statements/leaf: an entry whose note digest isn't 32 bytes has no leaf | statements | `{"refusal": "noteMalformed"}` | (same) | PASS |
| 963 | statements/envelope: a Full envelope carries the countersignature after its view | statements | `{"envelope": {"form": "full", "id": "e7e1a000-1111-4222-833…` | (same) | PASS |
| 964 | statements/envelope: a shape envelope carries the countersignature, then the day summary, after its claims | statements | `{"envelope": {"form": "shape", "id": "e7e1a000-1111-4222-83…` | (same) | PASS |
| 965 | statements/envelopeRejects: a day summary in a Full envelope is malformedLine | statements | `"malformedLine"` | (same) | PASS |
| 966 | statements/envelopeRejects: a second countersignature is malformedLine | statements | `"malformedLine"` | (same) | PASS |
| 967 | statements/envelopeRejects: a day summary before the countersignature is malformedLine | statements | `"malformedLine"` | (same) | PASS |
| 968 | statements/envelopeRejects: a countersignature before the claims is malformedLine | statements | `"malformedLine"` | (same) | PASS |
| 969 | statements/envelopeRejects: a statement line with a key out of order is malformedLine | statements | `"malformedLine"` | (same) | PASS |
| 970 | statements/verify: Full: the countersigned notes are exactly the record's, so it reads complete and witnessed in this account | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 971 | statements/verify: Full: a newer note the countersignature doesn't name is listed as extra, and the record still reads complete | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 972 | statements/verify: Full: a countersigned note the record dropped reads incomplete on its stream, naming the note | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 973 | statements/verify: Full: a countersigned stream the record lacks reads incomplete once, with no idx and no note | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 974 | statements/verify: Full: a countersignature from another account names none of the record's notes, so it reads witnessed in another account with every note extra | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 975 | statements/verify: Full: a countersignature bound to another envelope id is refused, and the account isn't checked | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 976 | statements/verify: Full: with no countersignature the account isn't checked and completeness isn't read | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 977 | statements/verify: Full: a countersignature whose signature doesn't verify is refused | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 978 | statements/verify: Full: a countersignature under a key no checker pins is refused as unknownKey | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 979 | statements/verify: Full: a countersignature for another record is refused | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 980 | statements/verify: Full: a countersignature under another version of its tag is unsupportedVersion | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 981 | statements/verify: Full: a countersignature's times may fall anywhere in the day | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 982 | statements/verify: shape: the day summary vouches for both geneses and covers every checkpoint by UTC day, live, existed-by and attested on an iPad stream only | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 983 | statements/verify: shape: a checkpoint covered only by a later entry never reads live, though that entry is | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": false, "minu…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 984 | statements/verify: shape: an entry on a later checkpoint dated a day earlier covers the earlier checkpoint, since entries order by day before idx | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": false, "minu…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 985 | statements/verify: shape: a stream the day summary doesn't name reads altered at its genesis and covers nothing | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 986 | statements/verify: shape: a day summary naming a stream under another genesis hash reads it altered at its genesis | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 987 | statements/verify: shape: with no day summary nothing vouches for a withheld genesis, so every stream reads altered at its genesis | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 988 | statements/verify: shape: a countersigned note the day summary lacks reads incomplete, naming the note | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 989 | statements/verify: shape: an entry the countersignature doesn't name is extra | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 990 | statements/verify: shape: an entry naming an idx the chain lacks is unmatched, and entries naming another hash at a held idx are forks, reported once however many there are | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 991 | statements/verify: shape: a day summary bound to another envelope id is refused, so no genesis is vouched for | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 992 | statements/verify: shape: a countersignature whose times aren't whole UTC days is malformed in a shape envelope | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 993 | statements/verify: shape: with no countersignature the entries still cover the record and the account isn't checked | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 994 | statements/verify: Full: a countersigned note the record carries but can't match, its checkpoint cut, isn't held, so it reads incomplete | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 995 | statements/verify: shape: a countersigned entry naming a checkpoint the shape lacks isn't held, so it reads incomplete | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 996 | statements/verify: shape: a countersigned stream the shape lacks reads incomplete once, with no idx and no note | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 997 | statements/verify: shape: a day summary under another version of its tag is unsupportedVersion | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 998 | statements/verify: shape: a day summary whose bytes don't decode is malformed | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 999 | statements/verify: shape: a countersignature whose bound time alone isn't a whole UTC day is malformed in a shape envelope | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 1000 | statements/verify: Full: a countersigned note whose signature doesn't verify isn't held, so it reads incomplete | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1001 | statements/verify: Full: a note carried twice is listed as extra once | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1002 | statements/verify: Full: a stream a note already names missing isn't reported again, and a stream only the countersignature names comes after it | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1003 | statements/verify: shape: a day summary whose signature doesn't verify is refused | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 1004 | statements/verify: shape: a day summary under a key no checker pins is refused as unknownKey | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 1005 | statements/verify: shape: a day summary for another record is refused | 1-7 | `{"coverage": [], "findings": [{"idx": 0, "kind": "altered",…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 0, "ki…` | PASS |
| 1006 | statements/verify: shape: a malformed checkpoint copy at idx 0 doesn't hide that the day summary doesn't vouch for the genesis | 1-7 | `{"coverage": [{"day": 20776, "idx": 1, "live": true, "minut…` | `{"coverage": [{"attest": false, "day": 20776, "idx": 1, "li…` | PASS |
| 1007 | statements/verify: a restored copy's countersignature tags the original record, so the original's notes compare and the account reads this one | 1-7 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1008 | statements/verify: a restored copy's countersignature without a tag for the original can't compare the original's notes, so the account isn't checked | 1-7 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1009 | statements/verify: a restored copy of another account's record: the requester's tag for the original differs from its notes', so they were witnessed in another account | 1-7 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1010 | statements/verify: a restored copy with the writer's own notes beside the original's: the own notes compare, the original's can't untagged, so the account isn't checked | 1-7 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1011 | statements/verify: a mismatched tag reads another account even after untagged notes that alone would leave the account unchecked | 1-7 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1012 | statements/verify: a day summary given with a Full form is malformed: it goes in a shape envelope only | 1-7 | `{"coverage": [{"idx": 1, "minute": 29356666, "noteId": "0d0…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1013 | statements/stamps: Full: the real proof stamps the three notes it covers, each on a checkpoint the walk didn't verify | 1-7, stamps | `{"stamps": [{"blockHash": "00000000000000000000fcb736af098e…` | (same) | PASS |
| 1014 | statements/stamps: shape: a day summary that doesn't verify still ties its entries to the shape's checkpoints, so the real proof stamps them, unverified | 1-7, stamps | `{"stamps": [{"blockHash": "00000000000000000000fcb736af098e…` | (same) | PASS |
| 1015 | statements/stamps: shape: a day summary's entry naming a checkpoint the shape lacks ties to nothing, so its real leaf is unmatched | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1016 | statements/stamps: Full: a note naming a checkpoint the record lacks ties to nothing, so its real leaf is unmatched | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1017 | statements/stamps: Full: the real proof's paths under the next day's number are a stamp for the wrong day | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1018 | statements/stamps: Full: a header under the pinned minimum is refused, beside a record that reads as before | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1019 | statements/stamps: Full: a path whose sibling has one bit flipped reaches another root, which the proof misses | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1020 | statements/stamps: Full: a path for a leaf the share doesn't hold is unmatched | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1021 | statements/stamps: Full: a stamped day missing a path for a note the countersignature lists is uncovered | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1022 | statements/stamps: Full: each day the countersigned notes fall on, with no stamp line, reads pending | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1023 | statements/stamps: shape: each day the day summary dates an entry, with no stamp line, reads pending | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1024 | statements/stamps: Full: an envelope whose writer lacked one of the day's notes reads stamped over the two it holds | 1-7, stamps | `{"stamps": [{"blockHash": "00000000000000000000fcb736af098e…` | (same) | PASS |
| 1025 | statements/stamps: Full: a stamped day its writer pruned of a dropped countersigned note gets past matching and coverage, and this corpus's proof doesn't cover its leaves | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1026 | statements/stamps: Full: the same day written as served, the dropped note's path kept, is unmatched | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1027 | statements/verify: Full: the record the stamp cases share, with no stamp line, reads as it does with one | 1-7 | `{"coverage": [], "findings": [{"idx": 1, "kind": "malformed…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 1028 | statements/verify: Full: a stamp line changes nothing the verify reads | 1-7 | `{"coverage": [], "findings": [{"idx": 1, "kind": "malformed…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 1029 | statements/verify: Full: a refused stamp changes nothing the verify reads | 1-7 | `{"coverage": [], "findings": [{"idx": 1, "kind": "malformed…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 1030 | statements/stamps: Full: a path that doesn't read is pathMalformed | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1031 | statements/stamps: Full: an envelope whose writer lacked one note's checkpoint reads stamped over the two that tie | 1-7, stamps | `{"stamps": [{"blockHash": "00000000000000000000fcb736af098e…` | (same) | PASS |
| 1032 | statements/verify: Full: a note whose checkpoint the record doesn't hold reads unmatched, and the pruned stamp line beside it changes nothing | 1-7 | `{"coverage": [], "findings": [{"idx": 1, "kind": "malformed…` | `{"coverage": [], "dropped": [], "findings": [{"idx": 1, "ki…` | PASS |
| 1033 | statements/stamps: shape: an envelope whose writer lacked one entry's checkpoint reads stamped over the two that tie | 1-7, stamps | `{"stamps": [{"blockHash": "00000000000000000000fcb736af098e…` | (same) | PASS |
| 1034 | statements/stamps: Full: an older writer's restate reads its stamp as the writer's own order would | 1-7, stamps | `{"stamps": [{"blockHash": null, "blockTime": null, "day": 2…` | (same) | PASS |
| 1035 | statements/verify: Full: an older writer's restate verifies as the record does with no stamp line | 1-7 | `{"coverage": [{"idx": 1, "minute": 29917620, "noteId": "111…` | `{"coverage": [{"attest": false, "day": null, "idx": 1, "liv…` | PASS |
| 1036 | link/seal: a full envelope's gzip seals to the nonce, the ciphertext and the tag | link | `"a0a1a2a3a4a5a6a7a8a9aaabf993742d45cb02bf629a3287ca145c9660…` | (same) | PASS |
| 1037 | link/seal: a shape envelope's gzip from a second deflate encoder seals | link | `"a0a1a2a3a4a5a6a7a8a9aaabf993742d45cb02bf629a32854ee963e666…` | (same) | PASS |
| 1038 | link/seal: the same gzip under another share id seals differently, the id being associated data | link | `"a0a1a2a3a4a5a6a7a8a9aaabf993742d45cb02bf629a3287ca145c9660…` | (same) | PASS |
| 1039 | link/open: a full envelope opens from a gzip whose deflate body a different encoder wrote | link | `"{\"envelope\":0,\"id\":\"0f1e2d3c-4b5a-4968-8776-655443322…` | (same) | PASS |
| 1040 | link/open: a shape envelope opens from a gzip with a second encoder's deflate body | link | `"{\"envelope\":0,\"id\":\"a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4…` | (same) | PASS |
| 1041 | link/open: a header's MTIME, XFL and OS are read and ignored | link | `"{\"envelope\":0,\"id\":\"0f1e2d3c-4b5a-4968-8776-655443322…` | (same) | PASS |
| 1042 | link/open: a deflate body of stored blocks opens | link | `"{\"envelope\":0,\"id\":\"0f1e2d3c-4b5a-4968-8776-655443322…` | (same) | PASS |
| 1043 | link/open: an envelope exactly at the bound opens | link | `"{\"envelope\":0,\"id\":\"0f1e2d3c-4b5a-4968-8776-655443322…` | (same) | PASS |
| 1044 | link/open: a wrong key is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1045 | link/open: a wrong share id is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1046 | link/open: a flipped tag bit is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1047 | link/open: a flipped ciphertext bit is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1048 | link/open: a flipped nonce bit is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1049 | link/open: a body cut by one byte is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1050 | link/open: a body shorter than a nonce and a tag is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1051 | link/open: an empty body is unauthentic | link | `"unauthentic"` | (same) | PASS |
| 1052 | link/open: a gzip whose magic is wrong is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1053 | link/open: a gzip whose method isn't deflate is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1054 | link/open: a gzip with any flag set, a file name here, is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1055 | link/open: a gzip with only FTEXT set, a flag with no fields, is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1056 | link/open: a gzip shorter than its header and trailer is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1057 | link/open: a gzip with no deflate stream is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1058 | link/open: a deflate stream that ends early is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1059 | link/open: a deflate stream with no final block is malformedGzip, though its trailer matches | link | `"malformedGzip"` | (same) | PASS |
| 1060 | link/open: a deflate stream that won't read is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1061 | link/open: a CRC32 that doesn't match is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1062 | link/open: an ISIZE that doesn't match is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1063 | link/open: bytes after the member are malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1064 | link/open: a second member is malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1065 | link/open: bytes after the member that repeat its trailer are malformedGzip | link | `"malformedGzip"` | (same) | PASS |
| 1066 | link/open: an envelope past the bound is tooLarge, refused while inflating | link | `"tooLarge"` | (same) | PASS |
| 1067 | link/open: an envelope one byte past the bound is tooLarge | link | `"tooLarge"` | (same) | PASS |
| 1068 | link/open: an envelope with exactly as many lines as the bound allows, one per 128 bytes, opens | link | `"{\"envelope\":0,\"id\":\"0f1e2d3c-4b5a-4968-8776-655443322…` | (same) | PASS |
| 1069 | link/open: an envelope with a line more than the bound allows is tooLarge, though its bytes are under it | link | `"tooLarge"` | (same) | PASS |
| 1070 | link/open: an envelope past the line bound is tooLarge before its version is read | link | `"tooLarge"` | (same) | PASS |
| 1071 | link/open: an envelope past the line bound is tooLarge before truncated, its last line counted without a newline | link | `"tooLarge"` | (same) | PASS |
| 1072 | link/open: an envelope past the bound is tooLarge even with a bad CRC32, the trailer read only after the stream | link | `"tooLarge"` | (same) | PASS |
| 1073 | link/open: an envelope its reader refuses keeps the reader's refusal | link | `"unsupportedVersion"` | (same) | PASS |
| 1074 | link/open: an empty envelope is truncated | link | `"truncated"` | (same) | PASS |
| 1075 | link/open: an envelope whose id isn't the link's is idMismatch, though the seal opens under the link's id | link | `"idMismatch"` | (same) | PASS |
| 1076 | link/write: a link on dust.md is written | link | `"https://dust.md/r/0f1e2d3c-4b5a-4968-8776-655443322110#AAE…` | (same) | PASS |
| 1077 | link/parse: a link on dust.md is read | link | `{"host": "dust.md", "key": "000102030405060708090a0b0c0d0e0…` | (same) | PASS |
| 1078 | link/write: a link on a dotted host, share.example, is written | link | `"https://share.example/r/0f1e2d3c-4b5a-4968-8776-6554433221…` | (same) | PASS |
| 1079 | link/parse: a link on a dotted host, share.example, is read | link | `{"host": "share.example", "key": "000102030405060708090a0b0…` | (same) | PASS |
| 1080 | link/write: a link on a host with a port, localhost:8080, is written | link | `"https://localhost:8080/r/0f1e2d3c-4b5a-4968-8776-655443322…` | (same) | PASS |
| 1081 | link/parse: a link on a host with a port, localhost:8080, is read | link | `{"host": "localhost:8080", "key": "000102030405060708090a0b…` | (same) | PASS |
| 1082 | link/writeRejects: an uppercase host is invalidValue | link | `"invalidValue"` | (same) | PASS |
| 1083 | link/writeRejects: an empty host is invalidValue | link | `"invalidValue"` | (same) | PASS |
| 1084 | link/writeRejects: a host carrying a path is invalidValue | link | `"invalidValue"` | (same) | PASS |
| 1085 | link/writeRejects: a host carrying userinfo is invalidValue | link | `"invalidValue"` | (same) | PASS |
| 1086 | link/writeRejects: a version 1 share id is invalidValue | link | `"invalidValue"` | (same) | PASS |
| 1087 | link/writeRejects: an envelope past the line bound is tooLarge to its writer, though under the bound in bytes and missing its record line | link | `"tooLarge"` | (same) | PASS |
| 1088 | link/parseRejects: an http link is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1089 | link/parseRejects: an uppercase scheme is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1090 | link/parseRejects: userinfo before the host is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1091 | link/parseRejects: an uppercase host is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1092 | link/parseRejects: an empty host is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1093 | link/parseRejects: a port with no digits is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1094 | link/parseRejects: a path other than /r/ is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1095 | link/parseRejects: an extra path segment is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1096 | link/parseRejects: a trailing slash is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1097 | link/parseRejects: a query is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1098 | link/parseRejects: an uppercase share id is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1099 | link/parseRejects: a version 7 share id is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1100 | link/parseRejects: a share id of another variant is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1101 | link/parseRejects: a missing fragment is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1102 | link/parseRejects: an empty fragment is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1103 | link/parseRejects: a padded key is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1104 | link/parseRejects: a key one character short is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1105 | link/parseRejects: a key one character long is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1106 | link/parseRejects: a key holding + is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1107 | link/parseRejects: a key holding / is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1108 | link/parseRejects: a key whose last character isn't canonical is malformedLink | link | `"malformedLink"` | (same) | PASS |
| 1109 | link/parseRejects: a second fragment is malformedLink | link | `"malformedLink"` | (same) | PASS |

TOTAL: 1109 cases: 954 passed, 0 failed, 152 out of scope, 3 skipped
