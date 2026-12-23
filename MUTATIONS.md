# Deliberate mutations

Local proof checks rejected all 14 mutations. Each row records the
first relevant diagnostic in that session. A dash means no separate
reduced-proof control was run.

| ID | Session | Change | First rejection | Control |
|---|---|---|---|---|
| E01 | 1 | Stop quoting question marks | `needs_quote` returns, `glob/src/lib.rt:17` | — |
| E02 | 1 | Stop quoting backslashes | `needs_quote` returns, `glob/src/lib.rt:17` | — |
| E03 | 1 | Duplicate the quoted byte | `escape_byte_into` returns, `glob/src/lib.rt:24` | — |
| G02 | 1 | Remove star from the shared escape classifier | `plain_dispatch`, `glob/lemmas/Escape.antt:56` | Removed escape theorems. Build passed, 4 of 8 tests failed |
| D01 | 2 | Require `*` to consume at least one byte | `next_cell-ensures-as-written`, `glob/proofs/Lib.antt:37` | — |
| D02 | 2 | Let `?` succeed without consuming a byte | `next_cell-ensures-as-written`, `glob/proofs/Lib.antt:37` | — |
| D03 | 2 | Read the normal state after a backslash | `next_cell-ensures-as-written`, `glob/proofs/Lib.antt:37` | — |
| D04 | 2 | Accept empty pattern and text with a pending quote | `make_row` returns, `glob/src/lib.rt:54` | — |
| D05 | 2 | Treat a quoted star as active | `next_cell-ensures-as-written`, `glob/proofs/Lib.antt:37` | — |
| D06 | 2 | Return the forced-literal state | `matches-ensures-as-written`, `glob/proofs/Lib.antt:153` | — |
| G01 | 3 | Disallow `/` for `?` in `one`, `transition` and `next_cell` | `complete` question clause, `glob/lemmas/Equivalence.antt:79` | Removed equivalence proofs. Build passed, 1 of 16 tests failed |
| C01 | 4 | Append the prefix without escaping | `select` returns, `cli/src/main.rt:9` | — |
| C02 | 4 | Exchange exit codes 0 and 1 | `main` returns, `cli/src/main.rt:34` | — |
| C03 | 4 | Drop the exit-status postcondition | `its_claim` path mismatch, `cli/proofs/Guarantee.antt:33` | — |

Each experiment used a disposable copy of a checked tree. Only a
diagnostic identifying an affected proof obligation counts. Syntax,
loading, resource and infrastructure failures are inconclusive.

G02 and G01 changed implementation and specification together. Their
controls rechecked `//glob:glob` with selected proofs removed, then
ran the library tests for that session. The later CLI imports those
proofs. Use the library target for these controls.

The edits below are reproduction instructions. Results and line
numbers refer to the sources at the time of each experiment.

## Session 1 edits

Use `bazel --batch build --config=recheck //glob:glob` for the
proof-rejection experiments, with the pinned box's normal resource
and vendor options.

All four edits below affect exactly one source site in
`glob/src/lib.rt`.

### E01

In `needs_quote`, replace

    b == ESC_STAR || b == ESC_QUESTION || b == ESC_BACKSLASH

with

    b == ESC_STAR || b == ESC_BACKSLASH

Witness byte 63 should expose the missing quote.

### E02

In `needs_quote`, replace

    b == ESC_STAR || b == ESC_QUESTION || b == ESC_BACKSLASH

with

    b == ESC_STAR || b == ESC_QUESTION

Witness byte 92 should expose the missing quote.

### E03

In `escape_byte_into`, replace

    out.extend_from_bytes(&[b'\\', b]);

with

    out.extend_from_bytes(&[b'\\', b, b]);

A quoted byte would now produce three output bytes.

### G02

Replace the declaration

    const ESC_STAR: u8 = b'*';

with

    const ESC_STAR: u8 = b'?';

This changes both runtime classification and the mathematical output
specification through the generated `Rattle.glob.types.ESC_STAR`
constant.

The Boolean matching specification continues to interpret byte 42
as star. The independent grammar also retains its original rules.

The expected first semantic failure is `plain_dispatch` in
`glob/lemmas/Escape.antt`, which must show that every unquoted byte
takes the literal matching branch.

The concrete counterexample is original text `[42]` and candidate
text `[]`. The mutated escaper produces `[42]`, which accepts the
empty candidate despite the two texts being unequal.

The runtime escaper contract and output length bounds should remain
satisfiable under this change.

### G02 control

Use a second disposable copy with G02 applied.

Keep `Escape.antt` registered and retain all declarations through
`escaped_length`. Remove the declarations beginning with
`plain_dispatch` and continuing through `escaped_exact` in that
control copy only.

Rebuild the library with proof checking enabled. The expected
result is a successful build, establishing that the remaining
implementation and size obligations permit the coordinated change.

Then execute the existing escaper tests separately. The star-output
fixture should expose the defect at runtime.

The control is valid only if the original G02 rejection is a
semantic proof failure, the reduced control builds, and the
restored complete source passes all checks.

Neither control modifications nor mutated sources belong in the
project's normal build.

## Session 1 results

Pinned box, `bazel --batch build --config=recheck --jobs=4
--remote_download_outputs=all //glob:glob`, each mutation in its own
disposable copy of the checked tree (the checked tree itself was never
edited; its source hashes were compared after the run).

| ID | Exit | First prover diagnostic |
|---|---|---|
| E01 | 1 | ``error: `needs_quote` has goals that its tactic doesn't prove`` --> `glob/src/lib.rt:17:1`; `goal returns, line 20 : ⟦result ≡ specs.special b⟧` |
| E02 | 1 | ``error: `needs_quote` has goals that its tactic doesn't prove`` --> `glob/src/lib.rt:17:1`; `goal returns, line 20` |
| E03 | 1 | ``error: `escape_byte_into` has goals that its tactic doesn't prove`` --> `glob/src/lib.rt:24:1`; `goal returns, line 31 : ⟦out.new ≡ out.old ++ specs.escape_byte b⟧` |
| G02 | 1 | `grind_qf: the goal does not follow` --> `glob/lemmas/Escape.antt:56:53` (`plain_dispatch`); the goal asks the matcher's byte dispatch for an unquoted 42 to be the literal branch |

G02 is a coordinated change: the runtime escaper and its output
specification share the constant, so the escaper's own contract still
holds. Only the semantic escape theorems, which use the matcher's
independent byte rules, reject it.

G02 control: the same edit with `Escape.antt` cut from
`plain_dispatch` to the end builds with proofs (exit 0). The Rattle
tests then fail at runtime (exit 3; `escape_star`,
`escape_consecutive_specials`, `escape_binary`, `escape_regressions`
panicked, 4 passed, 4 failed). The complete pristine tree rechecks and
its tests pass afterwards.

## Session 2 edits

Use the same recheck command as in session 1. Each JSON array gives
the ID, exact old text and replacement for `glob/src/lib.rt`.
Decode the strings before replacing. Require exactly one occurrence
in the pristine source. The table above identifies the failing goals.

    ["D01","below.0 || right","diagonal || right"]
    ["D02","else if b == b'?' {\n        diagonal","else if b == b'?' {\n        below.0"]
    ["D03","below.1","below.0"]
    ["D04","row.push((true, false));","row.push((true, true));"]
    ["D05","(normal, literal)","(normal, if b == b'*' { normal } else { literal })"]
    ["D06","prev[0].0","prev[0].1"]

Witnesses in decimal bytes, given as (pattern, text)

- D01 and D06 reject ([42], []).
- D02 accepts ([63], []).
- D03 and D04 accept ([92], []).
- D05 accepts ([92, 42], [120]).

## Session 2 results

Same pinned box and command as session 1, each mutation in its own
disposable copy (the checked tree's source hashes were identical
before and after the run).

| ID | Exit | First prover diagnostic |
|---|---|---|
| D01 | 1 | `grind`: the goal does not follow --> `glob/proofs/Lib.antt:37:27`; goal `next_cell-ensures-as-written` |
| D02 | 1 | `grind`: the goal does not follow --> `glob/proofs/Lib.antt:37:27`; goal `next_cell-ensures-as-written` |
| D03 | 1 | `grind`: the goal does not follow --> `glob/proofs/Lib.antt:37:27`; goal `next_cell-ensures-as-written` |
| D04 | 1 | ``error: `make_row` has goals that its tactic doesn't prove`` --> `glob/src/lib.rt:54:1`; `goal returns, line 60 : ⟦result ≡ initial n⟧` |
| D05 | 1 | `grind`: the goal does not follow --> `glob/proofs/Lib.antt:37:27`; goal `next_cell-ensures-as-written` |
| D06 | 1 | `grind` found no proof --> `glob/proofs/Lib.antt:153:5`; goal `matches-ensures-as-written` |

D01, D02, D03 and D05 fail in the explicit `next_cell` return proof,
D04 in `make_row`'s generated postcondition and D06 in the explicit
`matches` return proof, as predicted. These are single-site changes to
the implementation only; the coordinated test of the specification
(G01) comes with the independent equivalence proof.

## Session 3 edits

### G01

In a fresh checked copy, apply all three replacements together.
Each JSON array gives the path, exact old text and replacement.
Decode the strings and require one occurrence per file.

    ["glob/specs/Model.antt","one later (_ ∷ xs) = later xs","one later (x ∷ xs) = cond (eqb x 47) false (later xs)"]
    ["glob/specs/Rows.antt","(cond (eqb b 63)\n            diagonal","(cond (eqb b 63)\n            (cond (eqb x 47) false diagonal)"]
    ["glob/src/lib.rt","else if b == b'?' {\n        diagonal","else if b == b'?' {\n        if x == b'/' { false } else { diagonal }"]

The change restricts an active question mark to non-slash bytes.
`Model.one` changes the Boolean language, `Rows.transition` changes
the DP contract, and `next_cell` implements it. Keep the grammar,
cell proofs, escape proofs and tests unchanged.

Recheck `//glob:glob` with the session 1 build command. Expect the
first proof rejection in `glob/lemmas/Equivalence.antt` at `complete`,
in the `question` clause. The witness is pattern `[63]` and text
`[47]`. The derivation `question 47 [] [] empty` still exists, but
the changed `accept` returns false. Soundness alone permits this
restriction.

### G01 control

Start a second copy with all three G01 edits. Move
`glob/lemmas/Equivalence.antt` outside the source tree and remove
exactly the line `pub mod Equivalence` from `glob/specs/Lemmas.antt`.
Both steps are necessary. An unregistered file or a missing module
makes the experiment inconclusive.

Recheck the same library target. Expect success with the grammar,
escape theorems, cell equations and matcher contract still present.
Then run `bazel --batch test --config=recheck --nocache_test_results //glob:glob_test`
with the usual box options. Expect `match_slashes_and_stars` to fail
at `assert!(matches(b"?", b"/"));`. Record the proof and runtime
results separately and recheck the pristine tree.

## Session 3 results

Same pinned box and command, disposable copies, checked tree's source
hashes identical before and after.

| ID | Exit | First prover diagnostic |
|---|---|---|
| G01 | 1 | `grind_qf` finds no proof from the facts alone --> `glob/lemmas/Equivalence.antt:79:5` (`complete`, `question` clause); the goal asks for `accept (63 ∷ p) (x ∷ t) ≡ true` with `x` = `47`, `accept p t` = `true` and `accept (63 ∷ p) (x ∷ t)` = `false` |

G01 changes the runtime matcher, the DP transition contract and the
Boolean specification together, so the matcher's own contract, the cell
lemmas and the escape theorems still hold. Only completeness against the
independent grammar, which still admits `question 47 [] [] empty`,
rejects it.

G01 control: the same three edits with `glob/lemmas/Equivalence.antt`
moved out of the tree and its `pub mod Equivalence` line removed builds
with proofs (exit 0). The Rattle tests then fail at runtime (exit 3;
`match_slashes_and_stars` panicked, 15 passed, 1 failed). The complete
pristine tree rechecks and its tests pass afterwards.

## Session 4 edits

Apply each JSON replacement separately to a fresh checked copy of
`cli/src/main.rt`. Each array is [ID, old, new]. Decode the strings
and require exactly one occurrence. Use the same box options as
before with `bazel --batch build --config=recheck //cli:glob_select`.
The examples below omit argv[0].

    ["C01","let mut pattern = glob::escape(prefix);","let mut pattern: Vec<u8> = Vec::new();\n    pattern.extend_from_bytes(prefix);"]
    ["C02","if ok { 0 } else { 1 }","if ok { 1 } else { 0 }"]
    ["C03","    ensures { result ≡ specs.status this-call.inputs.arguments }\n",""]

- C01 failed the `select` return proof. With `["*", "", "x"]`, a raw
  star would accept x and give 0 instead of 1.
- C02 failed the `main` return proof. With `["a", "?", "ab"]`, a match
  would give 1 instead of 0.
- C03 failed `its_claim`. With `["a", "?", "ab"]`, the required status
  is 0. The weakened claim also permits 1. Removing the clause leaves
  the runtime logic unchanged.

Keep the claim check registered for every experiment. Record the
first relevant diagnostic and recheck the pristine tree.

## Session 4 results

Same pinned box, `bazel --batch build --config=recheck --jobs=4
//cli:glob_select` in disposable copies; the checked tree's source
hashes were identical before and after, and it rechecked (exit 0,
verdict `967b9201…`) afterwards.

| ID | Exit | First prover diagnostic |
|---|---|---|
| C01 | 1 | `` `select` has goals that its tactic doesn't prove `` --> `cli/src/main.rt:9:1`, goal `returns`, line 15: `result ≡ specs.selected prefix.now suffix.now name.now` |
| C02 | 1 | `` `main` has goals that its tactic doesn't prove `` --> `cli/src/main.rt:34:1`, goal `returns`, line 41: `result ≡ specs.status this-call.inputs.arguments` |
| C03 | 1 | `on the face i = 0 this λ's body is selects (...), but the extension (path) type requires main-guarantee {𝓁} inputs there` --> `cli/proofs/Guarantee.antt:33:10` (`its_claim`) |

The runtime examples above were run against the pristine linked
binary only: `glob_select '*' '' x` exits 1, `glob_select a '?' ab`
exits 0, and a two-argument call exits 2. The mutants were rejected
before linking, so their wrong exit codes are predicted, not executed.
