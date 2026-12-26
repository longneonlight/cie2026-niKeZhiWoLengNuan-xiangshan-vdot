#!/usr/bin/env bash
# Build all finals_v7 bare-metal verification tests and L1-L3 benchmarks.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
INC="$CODE_DIR/include"
OUT="${1:-/tmp/vdot_bins}"
mkdir -p "$OUT"

CC="${CC:-$(command -v riscv64-unknown-elf-gcc || command -v riscv64-linux-gnu-gcc)}"
OBJCOPY="${OBJCOPY:-$(command -v riscv64-unknown-elf-objcopy || command -v riscv64-linux-gnu-objcopy)}"
CFLAGS="-O2 -march=rv64gcv -mabi=lp64d -mcmodel=medany -nostdlib -nostartfiles -ffreestanding -I$INC -T $INC/link_finals.ld"

for src in \
  "$CODE_DIR/tests/test_vdot_family_diff.c" \
  "$CODE_DIR/tests/test_sew16_diff.c" \
  "$CODE_DIR/tests/test_vdot_traps_clean.c" \
  "$CODE_DIR/bench/bench_l1_peak.c" \
  "$CODE_DIR/bench/bench_l2_strong_rvv.c" \
  "$CODE_DIR/bench/bench_l3_gemv_fair.c" \
  "$CODE_DIR/bench/bench_l3_attn_fair.c" \
  "$CODE_DIR/bench/bench_l3_llm_block.c"; do
  base="$(basename "$src" .c)"
  "$CC" $CFLAGS "$src" -o "$OUT/${base}.elf"
  "$OBJCOPY" -O binary "$OUT/${base}.elf" "$OUT/${base}.bin"
  echo "BUILT: $OUT/${base}.bin"
done
