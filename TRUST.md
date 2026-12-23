# Verification and trust boundary

The central claim is that an escaped byte string matches exactly
itself. The CLI uses the stronger prefix property. With the correct
argument count, exit 0 is equivalent to the name beginning with the
literal prefix and the suffix pattern matching the entire remainder.

## Library contracts

All six functions in [glob/src/lib.rt](glob/src/lib.rt) carry
`#[total]`.

The AnTT model in [glob/specs/Model.antt](glob/specs/Model.antt)
represents byte slices as lists of natural numbers. `accept` runs
`scan` in normal mode. A `cell` also holds the answer with the next
pattern byte forced literal.

| Function | Checked postcondition |
|---|---|
| `needs_quote` | Returns `special b` for the shared escape constants 42, 63 and 92. |
| `escape_byte_into` | Appends exactly `escape_byte b` to the previous output. |
| `escape` | Returns `escaped text`. |
| `make_row` | Returns `initial n`, containing n blank cells and one accepting normal end cell. |
| `next_cell` | Returns `transition` applied to the two bytes and the three neighboring answers. |
| `matches` | Returns `accept pat text` for the entire input. |

[glob/specs/Rows.antt](glob/specs/Rows.antt) defines `initial` and
`transition`.

[glob/proofs/Invariants.antt](glob/proofs/Invariants.antt) gives
the loop invariants for `escape` and `matches`. The escaper invariant
relates the output so far to the remaining input. The matcher
invariants track both row lengths and the suffixes already computed.

[glob/proofs/Lib.antt](glob/proofs/Lib.antt) supplies the default
tactic and the explicit proofs `next_cell-returns`,
`matches-loop-rev_i-init`, `matches-loop-rev_j-init`,
`matches-loop-rev_j-preserved`, `matches-loop-rev_i-preserved`
and `matches-returns`.

## Semantic proofs

[glob/specs/Grammar.antt](glob/specs/Grammar.antt) defines `Matches`
by six rules. It imports no matcher, escaper, DP or classifier
definitions. This separation lets the equivalence proof detect a
change shared by the implementation and its Boolean specification.
Whether the grammar expresses the intended language remains a matter
for human judgment.

### Escaping

[glob/lemmas/Escape.antt](glob/lemmas/Escape.antt) proves four
public properties.

| Theorem | Statement |
|---|---|
| `escaped_self` | The escaped pattern accepts its original text. |
| `escaped_exact` | The escaped pattern accepts a candidate if and only if it equals the original text. |
| `escaped_prefix` | An escaped prefix followed by any pattern accepts exactly the original prefix concatenated with a remainder accepted by that pattern. |
| `escaped_length` | The escaped output length is between the original length and twice that length. |

The supporting proofs are `piece_width`, `plain_dispatch`, `byte_step`
(with local `choose`), `step`, `peel`, `prefix_run`, `only_empty`
and `only_exact`.

The escaper implementation and its output specification share
classification constants. The matching semantics use their own
numeric rules. Mutation G02 exercises this distinction.

### Dynamic programming

[glob/lemmas/Cells.antt](glob/lemmas/Cells.antt) connects row
computations to the structural specification.

- `seed_at` establishes the empty-pattern row.
- `boundary` establishes the empty-text column.
- `interior` establishes the transition at a nonempty text suffix.
- `origin` identifies the final normal answer with `accept`.

The supporting `star_step` lemma establishes the recurrence using
the right neighbor of an active star.

### Agreement with the grammar

[glob/lemmas/Equivalence.antt](glob/lemmas/Equivalence.antt) proves
the connection in both directions.

- `sound` constructs a `Matches` derivation from acceptance.
- `complete` proves acceptance from any `Matches` derivation.
- `matches_iff` transfers both implications to a Boolean result
  satisfying the runtime matcher's postcondition.

The supporting proofs are `ordinary`, `literal_yes`, `suffix_here`,
`or_choice`, `sound_star`, `sound_question`, `sound_literal`,
`normal_step`, `sound_empty` and `both`.

Mutation G01 exercises completeness by restricting the meaning of
question marks in both the implementation and Boolean specification
while retaining the original grammar.

## Linked consumer

[cli/src/main.rt](cli/src/main.rt) contains three total functions.
[cli/specs/Lib.antt](cli/specs/Lib.antt) defines their specifications.

| Function | Checked postcondition |
|---|---|
| `select` | Returns `selected`, which evaluates `accept (escaped prefix ++ suffix) name`. |
| `parse` | Returns `parsed`. Exactly four entries including the program name give `Some` of the match result. Every other argument-list shape gives `None`. |
| `main` | Returns `status this-call.inputs.arguments`. The function `code` maps success to 0, failure to 1 and wrong arity to 2. |

[cli/proofs/Lib.antt](cli/proofs/Lib.antt) proves the argument-read
cases in `parse` and supplies the default tactic for `select` and `main`.

In `cli/specs/Lib.antt`, `zero_iff` connects status 0 to acceptance.
The theorem `literal_prefix` proves that for exactly three user
arguments, status 0 holds if and only if some `rest` satisfies both

- `name ≡ prefix ++ rest`
- `Matches suffix rest`

It uses `escaped_prefix`, `sound` and `complete`.

### Whole-program claim

In [cli/proofs/Guarantee.antt](cli/proofs/Guarantee.antt), `its_claim`
checks that the generated `main-guarantee` equals `selects` for every
input.

The expected claim includes all of the following.

| Field | Required value |
|---|---|
| `always` | `NoIo`, an empty modeled program IO trace |
| `ensures` | The returned status equals `status` of the initial arguments |
| `may_panic` | `false` |
| `total` | `some usual_assumptions` |
| `detaches` | `false` |
| `limit` | `none` |

The runtime may still make system calls. The claim imposes no
additional operation limit.

Mutation C03 demonstrates why the explicit claim equality matters.
Removing the functional exit clause weakens the generated guarantee
while leaving the runtime computation unchanged.

## Local verification evidence

Before publication, [scripts/check.sh](scripts/check.sh) passed
locally with proof rechecking enabled.

| Linked target | Verdict SHA-256 prefix |
|---|---|
| `//glob:glob_test_harness` | `a6c3d1e3` |
| `//cli:glob_select` | `967b9201` |

The script requires each executable to match its nonempty verdict
byte for byte. It rejects a `.verdict.axioms` file or symlink.
Neither linked target had an axiom list.

Each verdict applies to its linked program. Other consumers require
their own linked verification.

### Evidence from execution

The 16 Rattle tests in `glob/src/lib.rt` exercise concrete examples,
including embedded NUL, non-UTF-8 bytes, escaping, composition,
malformed patterns and repeated stars.

[tests/oracle.py](tests/oracle.py) implements a forward matcher using
reachable text offsets. Its CLI comparison checks the literal prefix
with Python's `startswith` and matches the suffix against the
remaining bytes.

| Case family | Executions |
|---|---:|
| Fixed argv and boundary cases | 18 |
| Exhaustive cases over bounded input lengths | 2,143 |
| Seeded arbitrary-byte cases | 256 |
| Total | 2,417 |

All cases passed. Each comparison checks the exit status and empty
stdout and stderr.

The Python oracle has no formal proof. These observations depend on
Python, its standard library, subprocess argument handling and the
host environment.

[MUTATIONS.md](MUTATIONS.md) records 14 proof rejections and two
reduced-proof controls. These experiments demonstrate detection of
specific changes. They run separately from `scripts/check.sh`.

Codex self-reviewed the files it authored. Claude applied the
changes, ran the local builds, verification and mutation experiments,
and recorded the results. The
workflow in `.github/workflows` repeats `scripts/check.sh` on GitHub.

## Trusted components and assumptions

The local pin is Rattle
`3237c1496bb7566637d2bacf51c67d8c984d4e56`
with Bazel 9.3.1 on x86-64 Linux.

The check script verifies the compiler SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

The following upstream paths refer to that revision.

### Compiler, logic and build

`rattle/docs/THREAT_MODEL.md` describes the trusted base and known
limitations.

The proofs concern Rattle's intermediate representation (MIR).
We rely on the source and contract lowering, the language semantics
and theorem statements, AnTT's kernel, elaborator and caches, the
compiler executable, bootstrap and driver, and the models of
x86-64-v3 and Linux.

We also rely on the toolchain image, Bazel, the build rules and their
selection of inputs and cached results. Local rechecking can reuse
build outputs.

The absence of listed axioms leaves these dependencies in place.

### Standard library and process arguments

The program uses upstream contracts for vectors, slices, allocation
and argument access.

- `rattle/library/std/src/env.rt`, lines 4–6, 40–47 and 110–138,
  describes the initial read-only arguments, `args` and
  `Args::next_bytes`.
- `rattle/library/std/specs/System/Env.antt`, lines 12–13 and 25–32,
  defines the connection to startup arguments, `bytes_of` and `Takes`.

Linux argv strings cannot contain embedded NUL. The library accepts
arbitrary byte slices, including NUL.

### Termination and resources

`rattle/logic/guarantees/src/Guarantee.antt`, lines 31–49, 59–72,
88–92 and 116–142, defines the claim and its interpretation.

`usual_assumptions` (lines 138–139) sets both `returns` and
`finitely_many` to constant false, so the termination claim assumes
a fair run and nothing more about system calls returning.

The exit-status clause governs normal returns and exits. Resource
exhaustion can abort a total program. Successful completion requires
sufficient heap, stack and table space. The proofs do not guarantee
allocation success.

The README's time and auxiliary-space estimates are analytical.
There is no machine-checked operation count, memory bound or
wall-clock guarantee.

## Scope exclusions

Matching is anchored and byte-oriented.

There is no filesystem traversal, path normalization, special
directory separator, recursive-directory operator, character class,
Unicode decoding, Unicode normalization or case folding.

Slash is ordinary. Consecutive stars retain their individual wildcard
meanings. An active question mark consumes one byte.

The library makes no claim of compatibility with another glob
dialect or of resistance to side-channel observation.
