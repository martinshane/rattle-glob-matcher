#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Run inside the pinned amd64 project box.
test "$PWD" = /opt/site
test "$(uname -m)" = x86_64
test "$(cat /opt/rattle-revision)" = 3237c1496bb7566637d2bacf51c67d8c984d4e56
test "${RATTLE_HOME:-}" = /opt/rattle/rattle
test -x "$RATTLE_HOME/build/rattle"
test "$(bazel --version)" = "bazel 9.3.1"

echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  $RATTLE_HOME/build/rattle" | sha256sum -c -

flags=(--config=recheck --jobs=4 --remote_download_outputs=all)

if [[ -d /opt/vendor ]]; then
    flags+=(--vendor_dir=/opt/vendor)
fi

check_verdict() {
    local exe="$1"
    test -x "$exe"
    test -s "$exe.verdict"
    cmp "$exe" "$exe.verdict"
    test ! -e "$exe.verdict.axioms"
    test ! -L "$exe.verdict.axioms"
    sha256sum "$exe.verdict"
}

# Independent matching and escaping reference.
python3 -IB tests/oracle.py self-test

# Recheck the library and both linked executables.
bazel --batch build "${flags[@]}" \
    //glob:glob \
    //glob:glob_test_harness \
    //cli:glob_select

# Execute the tests even when their previous results were cached.
bazel --batch test "${flags[@]}" --nocache_test_results \
    //glob:glob_test

# Only inspect artifacts after successful Bazel commands.
check_verdict bazel-bin/glob/glob_test_harness
check_verdict bazel-bin/cli/glob_select
python3 -IB tests/oracle.py differential bazel-bin/cli/glob_select

echo "glob checks passed"
