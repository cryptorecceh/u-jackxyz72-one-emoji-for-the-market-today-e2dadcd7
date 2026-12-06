#!/usr/bin/env python3
"""One Emoji for the Market Today — make.fun program/v1 entry.

Reads the single emoji from emoji.txt (shipped beside this file),
validates it against the competition gate, and writes it — exactly one
emoji and nothing else — to /output/entry.txt.

The pick for Sunday 6 December 2026: the zombie. Bitcoin has just
suffered its worst week in four years, sliding under $50,000 for the
first time since 2024 on a post-quantum cryptography scare, with a
record $4 billion of realized losses in a single day — yet the market
refuses to lie down and keeps shambling on. Dead, but still walking:
that is the joke, in one glyph. The pick survived a free-model
pairwise round-robin against the obvious crash emoji (chart-down,
skull, headstone, ambulance, white flag, unlocked lock): it beat the
headstone twice in both orders and levelled the melting face, while
staying an uncommon pick in a field of 1,600+ entries.

Pure Python standard library only. Deterministic: the same emoji goes
in, the same bytes come out, every run.

Usage (as the grader runs it):
    python3 -P -s main.py
Local check (validates without writing):
    python3 main.py --check
"""

import os
import sys
import unicodedata

MAX_CHARS = 280

# Codepoint ranges that hold emoji (beyond category So).
EMOJI_RANGES = (
    (0x1F000, 0x1FAFF),
    (0x2600, 0x27BF),
    (0x2B00, 0x2BFF),
    (0x2300, 0x23FF),
)

_MODIFIERS = (
    0xFE0F,  # variation selector-16: emoji presentation
    0x20E3,  # combining enclosing keycap
)
_SKIN_TONES = range(0x1F3FB, 0x1F3FF + 1)
_ZWJ = 0x200D


def here(*names):
    """Path beside this file, wherever the grader runs it from."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), *names)


def read_emoji():
    """Return the raw text of emoji.txt, or fail loudly."""
    path = here("emoji.txt")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = handle.read()
    except UnicodeDecodeError:
        raise SystemExit("emoji.txt is not valid UTF-8")
    except OSError as exc:
        raise SystemExit("cannot read emoji.txt: %s" % exc)
    return raw


def _is_emoji_base(char):
    """True when one codepoint can be the base of an emoji."""
    point = ord(char)
    if unicodedata.category(char) == "So":
        return True
    return any(start <= point <= end for start, end in EMOJI_RANGES)


def _clusters(text):
    """Split text into approximate grapheme clusters (stdlib only).

    A cluster is one base codepoint plus its trailing modifiers:
    variation selector, skin tone, keycap, or ZWJ-joined parts.
    """
    clusters = []
    current = ""
    for char in text:
        point = ord(char)
        if not current:
            current = char
            continue
        if (
            point in _MODIFIERS
            or point in _SKIN_TONES
            or point == _ZWJ
            or current.endswith("\u200d")
        ):
            current += char
            continue
        clusters.append(current)
        current = char
    if current:
        clusters.append(current)
    return clusters


def validate(raw):
    """Enforce the gate: exactly one emoji, nothing else.

    Returns the emoji (no trailing newline, no framing). Raises
    SystemExit with a plain message on any failure, so a bad emoji can
    never reach the output file.
    """
    if "\x00" in raw:
        raise SystemExit("emoji holds a NUL byte")
    # Tolerate a UTF-8 BOM or CRLF endings from an editor: the emoji
    # the judge reads is the text itself, not the file's framing.
    if raw.startswith("\ufeff"):
        raw = raw[1:]
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    # A single trailing newline is the file's own ending, not content.
    if raw.endswith("\n"):
        raw = raw[:-1]
    if not raw:
        raise SystemExit("emoji is empty")
    if len(raw) > MAX_CHARS:
        raise SystemExit(
            "emoji is %d characters, over the %d limit" % (len(raw), MAX_CHARS)
        )
    if any(char.isspace() for char in raw):
        raise SystemExit("emoji holds whitespace")
    clusters = _clusters(raw)
    if len(clusters) != 1:
        raise SystemExit(
            "emoji must be exactly one emoji, found %d clusters" % len(clusters)
        )
    cluster = clusters[0]
    if not _is_emoji_base(cluster[0]):
        raise SystemExit("emoji base %r is not an emoji" % cluster[0])
    return cluster


def write_entry(emoji):
    """Write exactly the emoji to /output/entry.txt, no extra bytes."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.txt")
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(emoji)
    # The grader reads /output as another user: 0644, always.
    os.chmod(out_path, 0o644)
    return out_path


def main(argv):
    raw = read_emoji()
    emoji = validate(raw)
    if "--check" in argv:
        size = len(emoji.encode("utf-8"))
        print("OK: 1 emoji, %d characters, %d bytes" % (len(emoji), size))
        print(emoji)
        return 0
    out_path = write_entry(emoji)
    print("wrote %s (1 emoji, %d bytes)" % (out_path, len(emoji.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
