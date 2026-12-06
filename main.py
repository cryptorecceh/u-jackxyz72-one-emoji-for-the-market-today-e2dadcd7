#!/usr/bin/env python3
"""One emoji for the market today (make.fun program/v1).

Sunday 6 December 2026. Bitcoin just had its worst week in four years:
under $50,000 for the first time since 2024, a record $4 billion of
realized losses in a single day, on a post-quantum cryptography scare —
and still the market will not lie down. Dead, but shambling on. One
glyph says it: the zombie.

This program takes the pick from emoji.txt next to it, proves it is
exactly one emoji, and writes those bytes — and nothing else — to
/output/entry.txt. Standard library only, no network, no clock, no
randomness: the same input always produces the same output bytes.

Run it the way the grader does:
    python3 main.py
Check the pick without writing anything:
    python3 main.py --check
"""

import os
import sys
import unicodedata
from pathlib import Path

# The gate the sealed scorer applies to /output/entry.txt.
CHAR_LIMIT = 280

# Where the pick lives, and where the answer goes.
PICK_FILE = "emoji.txt"
OUTPUT_ENV = "MAKEFUN_OUTPUT_DIR"
OUTPUT_DEFAULT = "/output"
OUTPUT_NAME = "entry.txt"

# Unicode blocks where emoji live (a base glyph also qualifies when
# unicodedata calls it category So, so this list only covers the
# blocks that category alone would miss).
EMOJI_BLOCKS = (
    (0x1F000, 0x1FAFF),  # emoticons, symbols, pictographs, and friends
    (0x2600, 0x27BF),   # miscellaneous symbols and dingbats
    (0x2B00, 0x2BFF),   # miscellaneous symbols and arrows
    (0x2300, 0x23FF),   # miscellaneous technical
)

# Codepoints that never start a glyph of their own: they modify the
# base character in front of them (or join two bases together).
JOINER = "\u200d"
VARIATION_SELECTOR = "\ufe0f"
KEYCAP = "\u20e3"
SKIN_TONE_FIRST = 0x1F3FB
SKIN_TONE_LAST = 0x1F3FF


def pick_path():
    """The emoji.txt sitting beside this file, wherever it is run from."""
    return Path(__file__).resolve().parent / PICK_FILE


def read_pick():
    """Read the raw pick file, or stop with a plain error message."""
    try:
        return pick_path().read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise SystemExit("emoji.txt is not valid UTF-8")
    except OSError as exc:
        raise SystemExit("cannot read emoji.txt: %s" % exc)


def _is_base(ch):
    """True when one character can start an emoji glyph."""
    if unicodedata.category(ch) == "So":
        return True
    code = ord(ch)
    return any(lo <= code <= hi for lo, hi in EMOJI_BLOCKS)


def _is_trailing(ch, cluster_so_far):
    """True when ch extends the glyph being built, not a new one."""
    if ch in (VARIATION_SELECTOR, KEYCAP, JOINER):
        return True
    if SKIN_TONE_FIRST <= ord(ch) <= SKIN_TONE_LAST:
        return True
    # After a joiner, the next base belongs to the same glyph.
    return cluster_so_far.endswith(JOINER)


def split_graphemes(text):
    """Split text into approximate grapheme clusters, stdlib only."""
    clusters = []
    current = ""
    for ch in text:
        if not current:
            current = ch
        elif _is_trailing(ch, current):
            current += ch
        else:
            clusters.append(current)
            current = ch
    if current:
        clusters.append(current)
    return clusters


def clean_framing(raw):
    """Strip file framing (BOM, CRLF, one trailing newline), keep content."""
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    if raw.endswith("\n"):
        raw = raw[:-1]
    return raw


def check_pick(raw):
    """Enforce the competition gate: exactly one emoji, nothing else.

    Returns the single emoji. Exits with a plain message on any
    failure, so a bad pick can never reach the output file.
    """
    if "\x00" in raw:
        raise SystemExit("pick holds a NUL byte")
    text = clean_framing(raw)
    if not text:
        raise SystemExit("pick is empty")
    if len(text) > CHAR_LIMIT:
        raise SystemExit(
            "pick is %d characters, over the %d limit" % (len(text), CHAR_LIMIT)
        )
    if any(ch.isspace() for ch in text):
        raise SystemExit("pick holds whitespace")
    clusters = split_graphemes(text)
    if len(clusters) != 1:
        raise SystemExit(
            "pick must be exactly one emoji, found %d clusters" % len(clusters)
        )
    glyph = clusters[0]
    if not _is_base(glyph[0]):
        raise SystemExit("pick base %r is not an emoji" % glyph[0])
    return glyph


def emit(glyph):
    """Write exactly the emoji to /output/entry.txt, no extra bytes."""
    out_dir = Path(os.environ.get(OUTPUT_ENV, OUTPUT_DEFAULT))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / OUTPUT_NAME
    out_path.write_bytes(glyph.encode("utf-8"))
    # The grader reads /output as another user: 0644, always.
    out_path.chmod(0o644)
    return out_path


def run(argv):
    glyph = check_pick(read_pick())
    if "--check" in argv:
        size = len(glyph.encode("utf-8"))
        print("OK: 1 emoji, %d characters, %d bytes" % (len(glyph), size))
        print(glyph)
        return 0
    out_path = emit(glyph)
    print("wrote %s (1 emoji, %d bytes)" % (out_path, len(glyph.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
