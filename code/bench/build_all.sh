#!/usr/bin/env bash
# Build all finals_v8 bare-metal verification tests and L1-L3 benchmarks.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
INC="$CODE_DIR/include"
OUT="${1:-/tmp/vdot_bins}"
mkdir -p "$OUT"

CC="${CC:-$(command -v riscv64-unknown-elf-gcc || command -v riscv64-linux-gnu-gcc)}"
OBJCOPY="${OBJCOPY:-$(command -v riscv64-unknown-elf-objcopy || command -v riscv64-linux-gnu-objcopy)}"
NO_VEC_FLAGS="-fno-tree-vectorize"
if "$CC" --version 2>&1 | grep -qi clang; then
  NO_VEC_FLAGS="--target=riscv64-unknown-elf -fno-vectorize -fno-slp-vectorize"
fi
CFLAGS="-O2 -march=rv64gcv $NO_VEC_FLAGS -mabi=lp64d -mcmodel=medany -nostdlib -nostartfiles -ffreestanding -I$INC -T $INC/link_finals.ld"

for src in \
  "$CODE_DIR/tests/test_vdot_family_diff.c" \
  "$CODE_DIR/tests/test_sew16_diff.c" \
  "$CODE_DIR/tests/test_vdot_traps_clean.c" \
  "$CODE_DIR/bench/bench_l1_peak.c" \
  "$CODE_DIR/bench/bench_l2_strong_rvv.c" \
  "$CODE_DIR/bench/bench_l3_gemv_fair.c" \
  "$CODE_DIR/bench/bench_l3_attn_fair.c" \
  "$CODE_DIR/bench/bench_l3_llm_block.c" \
  "$CODE_DIR/bench/bench_gemv_memwall.c" \
  "$CODE_DIR/bench/bench_issue_bw.c"; do
  base="$(basename "$src" .c)"
  "$CC" $CFLAGS "$src" -o "$OUT/${base}.elf"
  "$OBJCOPY" -O binary "$OUT/${base}.elf" "$OUT/${base}.bin"
  echo "BUILT: $OUT/${base}.bin"
done

# Optional: build real 5-layer stories260K benchmark if quantized weight header is present
S260K_H="${STORIES260K_OUT:-/tmp/stories260k_q8.h}"
if [ -f "$S260K_H" ]; then
  "$CC" $CFLAGS -I"$(dirname "$S260K_H")" "$CODE_DIR/bench/bench_stories260k_real.c" -o "$OUT/bench_stories260k_real.elf"
  "$OBJCOPY" -O binary "$OUT/bench_stories260k_real.elf" "$OUT/bench_stories260k_real.bin"
  echo "BUILT: $OUT/bench_stories260k_real.bin"
else
  echo "SKIP: bench_stories260k_real.c (generate $S260K_H first via: python3 code/bench/gen_stories260k_q8.py --bin stories260K.bin --tok tok512.bin --out $S260K_H)"
fi
