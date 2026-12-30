#!/usr/bin/env bash
# Run all full-core XiangShan emu functional tests (Stage 1 + lock-step DiffTest + clean-RTL traps).
set -euo pipefail
BIN_DIR="${1:-/tmp/vdot_bins}"
EMU="${EMU:-${NOOP_HOME:-$HOME/xs-env/XiangShan}/build/emu}"
NEMU_SO="${NEMU_SO:-${NEMU_HOME:-$HOME/xs-env/NEMU}/build/riscv64-nemu-interpreter-so}"

[ -x "$EMU" ]     || { echo "ERROR: XiangShan emu not found: $EMU" >&2; exit 1; }
[ -f "$NEMU_SO" ] || { echo "ERROR: NEMU diff ref not found: $NEMU_SO" >&2; exit 1; }

run_one() {
  local label="$1"; shift
  echo "=== $label ==="
  "$@" 2>&1 | grep -v '^\[PERF \].*SimTop\.l_soc\.' | grep -v '^\[PERF \].*busPMU'
}

run_one "[1/4] Stage 1: hello xiangshan + vadd.vv + lane isolation (DiffTest)" \
  "$EMU" -i "$BIN_DIR/stage1_vadd_demo.bin" --diff="$NEMU_SO"

run_one "[2/4] Stage 2/3: 5-instruction vdot family 370 checks (DiffTest)" \
  "$EMU" -i "$BIN_DIR/test_vdot_family_diff.bin" --diff="$NEMU_SO"

run_one "[3/4] Stage 2/3: SEW=16 polymorphic 110 checks (DiffTest)" \
  "$EMU" -i "$BIN_DIR/test_sew16_diff.bin" --diff="$NEMU_SO"

run_one "[4/4] Stage 2/3: 16 illegal-config trap checks (clean RTL --no-diff)" \
  "$EMU" -i "$BIN_DIR/test_vdot_traps_clean.bin" --no-diff
