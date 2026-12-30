#!/usr/bin/env bash
# Build all bare-metal verification tests (Stage 1-3) and L1-L3 benchmarks.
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
  "$CODE_DIR/tests/stage1_vadd_demo.c" \
  "$CODE_DIR/tests/test_vdot_family_diff.c" \
  "$CODE_DIR/tests/test_sew16_diff.c" \
  "$CODE_DIR/tests/test_vdot_traps_clean.c" \
  "$CODE_DIR/bench/bench_l1_peak.c" \
  "$CODE_DIR/bench/bench_l2_long_dot.c" \
  "$CODE_DIR/bench/bench_gemv_memwall.c" \
  "$CODE_DIR/bench/bench_issue_bw.c" \
  "$CODE_DIR/bench/bench_l3_proxy_layer.c"; do
  base="$(basename "$src" .c)"
  "$CC" $CFLAGS "$src" -o "$OUT/${base}.elf"
  "$OBJCOPY" -O binary "$OUT/${base}.elf" "$OUT/${base}.bin"
  echo "BUILT: $OUT/${base}.bin"
done

# Isolated 128KB cold-weight GEMV [PERF] counter ablation (MODE 0=empty, 1=vd4, 2=vd8)
for m in 0 1 2; do
  "$CC" $CFLAGS -DABLATION_MODE="$m" "$CODE_DIR/bench/bench_gemv_perf_ablation.c" -o "$OUT/bench_gemv_perf_ablation_m${m}.elf"
  "$OBJCOPY" -O binary "$OUT/bench_gemv_perf_ablation_m${m}.elf" "$OUT/bench_gemv_perf_ablation_m${m}.bin"
  echo "BUILT: $OUT/bench_gemv_perf_ablation_m${m}.bin"
done

# Optional: build real 5-layer stories260K benchmark if quantized weight header is present
S260K_H="${STORIES260K_OUT:-/tmp/stories260k_q8.h}"
if [ -f "$S260K_H" ]; then
  "$CC" $CFLAGS -I"$(dirname "$S260K_H")" "$CODE_DIR/bench/bench_stories260k_llm.c" -o "$OUT/bench_stories260k_llm.elf"
  "$OBJCOPY" -O binary "$OUT/bench_stories260k_llm.elf" "$OUT/bench_stories260k_llm.bin"
  echo "BUILT: $OUT/bench_stories260k_llm.bin"
else
  echo "SKIP: bench_stories260k_llm.c (generate $S260K_H first via: python3 code/bench/gen_stories260k_q8.py --bin stories260K.bin --tok tok512.bin --out $S260K_H)"
fi
