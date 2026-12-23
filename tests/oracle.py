#!/usr/bin/env python3
"""Forward byte-glob oracle and black-box CLI checks."""

from itertools import chain, product
import os
import random
import subprocess
import sys


STAR, QUESTION, QUOTE = b"*?\\"


def escape(text: bytes) -> bytes:
    out = bytearray()
    for b in text:
        if b in (STAR, QUESTION, QUOTE):
            out.append(QUOTE)
        out.append(b)
    return bytes(out)


def matches(pat: bytes, text: bytes) -> bool:
    # Each offset is a possible end of the pattern prefix just consumed.
    offsets = {0}
    n = len(text)
    i = 0
    while i < len(pat) and offsets:
        b = pat[i]
        i += 1
        if b == QUOTE:
            if i == len(pat):
                return False
            b = pat[i]
            i += 1
            # Fall through to literal comparison, even for '*' and '?'.
        elif b == STAR:
            # The earliest reachable offset subsumes every later one.
            offsets = set(range(min(offsets), n + 1))
            continue
        elif b == QUESTION:
            offsets = {j + 1 for j in offsets if j < n}
            continue
        offsets = {j + 1 for j in offsets if j < n and text[j] == b}
    return n in offsets


def check(actual, expected, case):
    if actual != expected:
        raise AssertionError(f"{case!r} gave {actual!r}, expected {expected!r}")


def self_test():
    for text, expected in (
        (b"a*", b"a\\*"),
        (b"a*b?", b"a\\*b\\?"),
        (b"x\\y", b"x\\\\y"),
    ):
        check(escape(text), expected, text)
        check(matches(expected, text), True, (expected, text))

    q = bytes([92])
    for pat in (q, q * 3, b"*" + q, b"a" + q):
        for text in (b"", q, q * 2, q * 3, b"a", b"a" + q, b"xyz"):
            check(matches(pat, text), False, (pat, text))

    for pat, text, expected in (
        (b"", b"", True),
        (b"", b"x", False),
        (q * 2, q, True),
        (q * 2, b"", False),
        (q + b"*", b"*", True),
        (q + b"*", b"xyz", False),
        (q + b"a", b"a", True),
        (q * 2 + b"*", q, True),
        (q * 2 + b"*", q + b"tail", True),
        (q * 2 + b"*", b"tail", False),
        (b"a\\*", b"a\\xyz", False),
        (b"*", b"", True),
        (b"**", b"a/b", True),
        (b"?", b"/", True),
        (b"?", b"", False),
        (b"?", b"\xc3\xa9", False),
        (b"??", b"\xc3\xa9", True),
        (b"*a*b", b"aaaxb", True),
        (b"*a*b", b"aaabx", False),
        (b"[ab]", b"a", False),
        (b"[ab]", b"[ab]", True),
        (b"*a" * 8 + b"b", b"a" * 100, False),
    ):
        check(matches(pat, text), expected, (pat, text))

    for i in range(256):
        t = bytes([i])
        check(matches(q + t, t), True, (q + t, t))
        check(matches(escape(t), t), True, t)
        check(matches(escape(t), b""), False, t)

    rng = random.Random(0x474C4F42)
    alphabet = b"ab*?\\/\x00\xff"

    def sample():
        return bytes(rng.choice(alphabet) for _ in range(rng.randrange(10)))

    for _ in range(512):
        t, pat, rest = sample(), sample(), sample()
        check(matches(escape(t), rest), rest == t, (t, rest))
        check(matches(escape(t) + pat, t + rest), matches(pat, rest),
              (t, pat, rest))
    print("glob oracle self-test passed")


def fixtures():
    q = bytes([QUOTE])
    raw = bytes(range(1, 256))
    return [
        ((), 2),
        ((b"x",), 2),
        ((b"x", b"*"), 2),
        ((b"", b"", b"", b""), 2),
        ((b"", b"", b""), 0),
        ((b"", b"", b"x"), 1),
        ((b"*", b"", b"*"), 0),
        ((b"*", b"", b"x"), 1),
        ((b"a*?", b"*z", b"a*?xyz"), 0),
        ((b"a*?", b"*z", b"axyz"), 1),
        ((b"", b"?", b"/"), 0),
        ((b"", b"*" + q, b"tail"), 1),
        ((q, q, q + q), 1),
        ((q, q * 2, q + q), 0),
        ((b"\xff", b"\x80?", b"\xff\x80\xfe"), 0),
        ((b"", b"?", b"\xff"), 0),
        ((raw, b"", raw), 0),
        ((b"", b"*a" * 8 + b"b", b"a" * 64), 1),
    ]


def exhaustive():
    singles = [bytes([c]) for c in b"ab*?\\/"]
    short = [b""] + singles
    words = short + [a + b for a in singles for b in singles]
    for suffix, name in product(words, repeat=2):
        yield b"", suffix, name
    yield from product(singles, short, short)


def seeded():
    rng = random.Random(0x474C4F42)

    def blob():
        return bytes(rng.randrange(1, 256) for _ in range(rng.randrange(17)))

    for _ in range(64):
        prefix, suffix, tail = blob(), blob(), blob()
        last = rng.randrange(1, 256)
        yield b"", suffix, tail
        yield prefix, suffix, tail
        yield prefix, b"?" * len(tail), prefix + tail
        yield prefix, bytes([STAR, QUOTE, last]), prefix + tail + bytes([last])


def differential(path):
    exe = os.fsencode(path)
    count = 0

    def run(args, expected):
        nonlocal count
        proc = subprocess.run([exe, *args], shell=False, timeout=10,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE)
        check((proc.returncode, proc.stdout, proc.stderr), (expected, b"", b""), args)
        count += 1

    for args, expected in fixtures():
        run(args, expected)
    for prefix, suffix, name in chain(exhaustive(), seeded()):
        # Test the literal prefix directly, without calling escape.
        ok = name.startswith(prefix) and matches(suffix, name[len(prefix):])
        run((prefix, suffix, name), 0 if ok else 1)
    print(f"glob_select passed {count} argv cases")


if __name__ == "__main__":
    if sys.argv[1:] in ([], ["self-test"]):
        self_test()
    elif len(sys.argv) == 3 and sys.argv[1] == "differential":
        differential(sys.argv[2])
    else:
        raise SystemExit("usage: oracle.py [self-test | differential BINARY]")
