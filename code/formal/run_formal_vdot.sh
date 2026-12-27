#!/usr/bin/env bash
set -euo pipefail
REPO="${1:-$HOME/cie2026-vdot-repo}"
SV="$REPO/code/formal/prove_vdot_csa.sv"
OUT_LOG="$REPO/evidence/v8_formal_equiv.log"
WORK="/tmp/vdot_formal"
rm -rf "$WORK" && mkdir -p "$WORK"

MODES=(
  "0:vdot.vv(e8)"
  "1:vdot.acc(e8)"
  "2:vdot2.vv(e8)"
  "3:vdot16.vv(e8)"
  "4:vdot16.acc(e8)"
  "5:vdot16.vv(e16)"
  "6:vdot16.acc(e16)"
)

{
  echo "=== VDOT CSA & Offset-Binary Formal Equivalence Proof (Yosys + ABC CEC) ==="
  echo "Yosys: $(yosys -V)"
  echo "Source: code/formal/prove_vdot_csa.sv (unconstrained 544-bit product+oldVd space)"
  echo ""
  ALL_OK=1
  for entry in "${MODES[@]}"; do
    m="${entry%%:*}"
    name="${entry#*:}"
    t0=$(date +%s%3N)
    yosys -q -p "read_verilog -sv $SV; chparam -set M $m vdot_rtl_m; prep -top vdot_rtl_m; flatten; opt; aigmap; write_aiger -ascii $WORK/rtl_m${m}.aag"
    yosys -q -p "read_verilog -sv $SV; chparam -set M $m vdot_spec_m; prep -top vdot_spec_m; flatten; opt; aigmap; write_aiger -ascii $WORK/spec_m${m}.aag"
    yosys -q -p "read_verilog -sv $SV; chparam -set M $m vdot_rtl_m; prep -top vdot_rtl_m; flatten; opt; aigmap; write_aiger $WORK/rtl_m${m}.aig"
    yosys -q -p "read_verilog -sv $SV; chparam -set M $m vdot_spec_m; prep -top vdot_spec_m; flatten; opt; aigmap; write_aiger $WORK/spec_m${m}.aig"
    out=$(yosys-abc -c "cec $WORK/rtl_m${m}.aig $WORK/spec_m${m}.aig" 2>&1)
    t1=$(date +%s%3N)
    dt=$((t1 - t0))
    if echo "$out" | grep -q "Networks are equivalent"; then
      printf "  [PROVED] mode=%s %-16s ABC_CEC=EQUIVALENT (%d ms) -- 0 counterexamples across arithmetic datapath model (unconstrained 544-bit product inputs)\n" "$m" "$name" "$dt"
    else
      printf "  [FAILED] mode=%s %-16s (%d ms)\n%s\n" "$m" "$name" "$dt" "$out"
      ALL_OK=0
    fi
  done

  # Negative fault-injection sanity check: corrupt -2^18 bias -> ABC CEC MUST report NOT EQUIVALENT
  sed 's/accRaw32\[31:18\] - 14'\''d1/accRaw32[31:18] - 14'\''d2/' "$SV" > "$WORK/prove_buggy.sv"
  t0=$(date +%s%3N)
  yosys -q -p "read_verilog -sv $WORK/prove_buggy.sv; chparam -set M 4 vdot_rtl_m; prep -top vdot_rtl_m; flatten; opt; aigmap; write_aiger $WORK/rtl_bug.aig"
  bug_out=$(yosys-abc -c "cec $WORK/rtl_bug.aig $WORK/spec_m4.aig" 2>&1)
  t1=$(date +%s%3N)
  echo ""
  if echo "$bug_out" | grep -q "Networks are NOT EQUIVALENT"; then
    printf "  [SANITY_OK] fault_injection(corrupt accHiDec -2^18 bias) ABC_CEC=NOT_EQUIVALENT (%d ms) -- miter catches bugs\n" "$((t1 - t0))"
  else
    printf "  [SANITY_FAIL] fault_injection:\n%s\n" "$bug_out"
    ALL_OK=0
  fi

  echo ""
  if [ "$ALL_OK" -eq 1 ]; then
    echo "OVERALL: ALL_7_MODES_FORMALLY_PROVED_BIT_EXACT (EQUIVALENT=7/7, FAULT_INJECTION=NOT_EQUIVALENT)"
  else
    echo "OVERALL: FAILED"
    exit 1
  fi
} | tee "$OUT_LOG"
