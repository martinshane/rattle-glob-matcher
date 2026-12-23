# Rattle glob matcher with exact escaping

A byte-oriented glob library for
[Anthropic's Rattle language](https://github.com/anthropics/rattle). For any two byte strings,
`matches(escape(t).as_slice(), u)` succeeds exactly when `u` equals `t`.

## Status

Usable as a library and as a command-line tool. It is unaudited.

- Before publication, `bash scripts/check.sh` passed on the author's
  machine: 16 Rattle tests and 2,417 CLI cases. Both executables matched
  their verdicts byte for byte, with no `.verdict.axioms` files.
- Separate experiments rejected all 14 deliberate mutations. Both
  reduced-proof controls built and then failed tests.
- The [workflow](.github/workflows/check.yml) runs `scripts/check.sh` on
  GitHub for each push to `main` and each pull request:
  [results](https://github.com/martinshane/rattle-glob-matcher/actions/workflows/check.yml).

See [TRUST.md](TRUST.md) for the claims and assumptions and
[MUTATIONS.md](MUTATIONS.md) for the experiments.

## Command-line tool

`glob_select LITERAL_PREFIX PATTERN_SUFFIX NAME` matches the prefix
literally and applies the pattern to the entire remaining name.
Quote the arguments so the shell passes wildcard bytes unchanged.

    bazel-bin/cli/glob_select 'src/*/' '*.rt' 'src/*/lib.rt'

This exits 0. Changing the name to `src/util/lib.rt` gives 1 because
the first star is part of the literal prefix.

| Exit | Meaning |
|---|---|
| 0 | Match |
| 1 | Mismatch or malformed suffix pattern |
| 2 | Wrong number of arguments |

The tool prints nothing. Arguments may contain non-UTF-8 bytes.
Linux argv excludes embedded NUL. The library accepts NUL.

## Matcher

`matches(pat: &[u8], text: &[u8]) -> bool` returns false for both
malformed patterns and ordinary mismatches. Each row holds a normal
and a forced-literal answer for every text suffix. The matcher
fills a row right to left before swapping the two buffers.

For P pattern bytes and T text bytes, initialization costs O(T + 1)
and the loops compute P(T + 1) cells. Time is O((P + 1)(T + 1))
and auxiliary space is O(T + 1). These are analytical bounds.
The contract does not prove a cost bound or allocation success.

## Pattern language

Matching covers the entire input and compares bytes exactly.

| Pattern | Meaning |
|---|---|
| `*` | Any sequence of bytes, including the empty sequence |
| `?` | Exactly one byte |
| `\c` | The literal byte `c`, for any byte `c` |
| Other bytes | The corresponding literal bytes |

An unpaired final backslash makes the pattern match nothing.
Two consecutive backslashes represent one literal backslash.

A slash is ordinary. Consecutive stars have their individual
wildcard meanings. There are no character classes, Unicode rules
or filesystem-specific matching rules.

## Escaping

`escape(text: &[u8]) -> Vec<u8>` prefixes every star, question mark
and backslash with a backslash. All other bytes are preserved.

The AnTT specification calls this transformation `escaped` and
calls the Boolean matching function `accept`.

The checked escape properties cover both individual patterns and
composition with an active suffix.

- `escaped_self` proves the escaped pattern accepts the original input.
- `escaped_exact` proves it rejects every other input.
- `escaped_prefix` proves a literal prefix leaves exactly the
  remaining text for the suffix pattern.
- `escaped_length` bounds the output length between the input length
  and twice that length.

The `sound` and `complete` theorems relate `accept` in both directions
to the six-rule `Matches` grammar.

## Checking

The development pin is Rattle
`3237c1496bb7566637d2bacf51c67d8c984d4e56`
with Bazel 9.3.1 on x86-64 Linux.

You need Docker, about 16 GB of memory, and the network for Bazel's
modules. From a clone of this repository:

```bash
image=ghcr.io/martinshane/rattle-toolchain@sha256:31c9d8ccd5b2340cdeeaab08a767a8aa426a063632bd0c123c2c7d358234e137
docker pull --platform linux/amd64 "$image"
git archive HEAD | docker run --rm --init -i --platform linux/amd64 \
  --workdir /opt/site "$image" bash -euc '
    tar -xf -
    bash scripts/check.sh
  '
```

The script checks the toolchain, runs the Python oracle self-test,
rechecks the library, test harness and CLI, runs the Rattle tests,
compares both executables with their verdicts, rejects axiom lists,
and runs 2,417 black-box CLI cases.

An initial Bazel build may need network access to fetch dependencies.
A vendor directory at `/opt/vendor` is used when present.

Run the oracle self-test on its own or repeat the differential
checks against the linked CLI after a successful build.

    python3 -IB tests/oracle.py self-test
    python3 -IB tests/oracle.py differential bazel-bin/cli/glob_select

## Prior art

The Apache-2.0 `glob_match` crate in
[apenugon/rattle-seeds](https://github.com/apenugon/rattle-seeds/tree/a5f7f4c/glob_match)
at revision `a5f7f4c` provides a verified wildcard matcher and a
separate escaper.

Its package metadata advertises escape support. Its matching
specification treats backslash as an ordinary byte, consistent with
the observed implementation behavior. Consequently its escaped
patterns do not generally match their original text.

This project uses a fresh implementation and makes the composition
of escaping and matching an explicit proof obligation.

For paths, look at
[globset-rattle](https://github.com/jiayaoqijia/globset-rattle)
(GPL-3.0) first. It has `**`, classes, alternatives and sets of globs,
with its own proofs of matching. We found no function there that
escapes a text, which is what this library is about.

## How this was made

Shane Martin chose the project and the rule that nothing unusable is
published. Codex designed and wrote most of the program and proofs.
Claude applied them and ran the builds and experiments. Nobody
independent has audited this.

Licensed under [0BSD](LICENSE). The project is independent of Anthropic.
