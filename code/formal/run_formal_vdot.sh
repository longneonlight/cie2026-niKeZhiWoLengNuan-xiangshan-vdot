#!/usr/bin/env bash
# Reproduce VDOT arithmetic datapath formal equivalence verification:
#   1) Yosys elaboration/hierarchy check on standalone model (prove_vdot_csa.sv)
#   2) Z3 QF_BV compositional proof (12/12 UNSAT + 2/2 fault-injection SAT)
# Writes to /tmp/vdot_formal_check.log by default so evidence/formal_z3_equiv.log is never overwritten.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SV="$SCRIPT_DIR/prove_vdot_csa.sv"
OUT="${1:-/tmp/vdot_formal_check.log}"

yosys -q -p "read_verilog -sv $SV; hierarchy -check -top vdot_miter; proc; opt"
python3 "$SCRIPT_DIR/prove_vdot_z3.py" | tee "$OUT"
