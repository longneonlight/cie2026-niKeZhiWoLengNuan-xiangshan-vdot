#!/usr/bin/env bash
# Optional Yosys + ABC CEC check on the standalone arithmetic datapath model (prove_vdot_csa.sv).
# NOTE: Primary archived formal proof is Z3 QF_BV (code/formal/prove_vdot_z3.py -> evidence/v8_formal_equiv.log).
# This script writes to evidence/v8_formal_cec.log so it NEVER overwrites the Z3 log.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"
SV="$SCRIPT_DIR/prove_vdot_csa.sv"
OUT="${1:-$REPO/evidence/v8_formal_cec.log}"
WORK="/tmp/vdot_formal_cec"
TIMEOUT_SEC="${CEC_TIMEOUT:-60}"
rm -rf "$WORK" && mkdir -p "$WORK"

{
  echo "=== VDOT Arithmetic Datapath Model Formal Equivalence Check (Yosys + ABC CEC) ==="
  echo "Source: code/formal/prove_vdot_csa.sv (arithmetic datapath model; per-mode timeout=${TIMEOUT_SEC}s)"
  echo ""
} > "$OUT"

PASS=0
TOTAL=7
for mode in 0 1 2 3 4 5 6; do
  case $mode in
    0) NAME="vdot.vv (SEW=8)" ;;
    1) NAME="vdot.acc.vv (SEW=8)" ;;
    2) NAME="vdot2.vv (SEW=8)" ;;
    3) NAME="vdot16.vv (SEW=8)" ;;
    4) NAME="vdot16.acc.vv (SEW=8)" ;;
    5) NAME="vdot16.vv (SEW=16)" ;;
    6) NAME="vdot16.acc.vv (SEW=16)" ;;
  esac
  yosys -q -p "read_verilog -sv $SV; hierarchy -top vdot_miter; chparam -set MODE $mode vdot_miter; proc; opt; flatten; opt; aigmap; write_aiger -symbols $WORK/miter_m${mode}.aig"
  if timeout "$TIMEOUT_SEC" yosys-abc -c "read_aiger $WORK/miter_m${mode}.aig; sat -v" > "$WORK/sat_m${mode}.log" 2>&1; then
    if grep -q "UNSATISFIABLE" "$WORK/sat_m${mode}.log"; then
      echo "  [PROVED] mode=$mode ($NAME): UNSATISFIABLE" | tee -a "$OUT"
      PASS=$((PASS + 1))
    else
      echo "  [FAIL  ] mode=$mode ($NAME): SAT or inconclusive" | tee -a "$OUT"
    fi
  else
    echo "  [TIMEOUT/ERR] mode=$mode ($NAME): exceeded ${TIMEOUT_SEC}s (use code/formal/prove_vdot_z3.py for fast compositional proof)" | tee -a "$OUT"
  fi
done

echo "" | tee -a "$OUT"
echo "SUMMARY: PROVED=${PASS}/${TOTAL}" | tee -a "$OUT"
[ "$PASS" -eq "$TOTAL" ] || exit 1
