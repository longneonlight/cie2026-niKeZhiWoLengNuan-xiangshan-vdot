#!/usr/bin/env bash
# Reproduce both Verilator RTL unit tests:
#   1) 1,050,000-vector randomized equivalence test (sim_1m_random_vimacu.cpp)
#   2) Bit-exact operand-isolation internal toggle-rate test (sim_toggle_vimacu.cpp)
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
RTL="${1:-${NOOP_HOME:-$HOME/xs-env/XiangShan}/build/rtl}"
TOP_SV="$CODE_DIR/synth/rtl_tops/VIMacU-finals-v8.sv"
WORK="/tmp/vdot_verilator_unit"
rm -rf "$WORK" && mkdir -p "$WORK"
cd "$WORK"

[ -f "$TOP_SV" ] || { echo "ERROR: missing $TOP_SV"; exit 1; }
cp "$TOP_SV" ./VIMacU_iso.sv

python3 - <<'PY'
import re
with open("VIMacU_iso.sv") as f: src = f.read()
m_start = src.index("  wire         outIsVdotAcc")
m_end   = src.index("  always @(posedge clock")
vdot_block = src[m_start:m_end]
wire_decls = re.findall(r'wire\s+(?:\[(\d+):0\]\s+)?([A-Za-z0-9_]+)\s*=', vdot_block)
ctrl_wires = {'outIsVdotAcc','outIsVdot16','outIsVdot16Acc','outIsVdot2','outIsVdot','use16','is16E16','highNeedE8','enE8','enHi16','useAcc'}
mon_wires = []
def annotate(text):
    out = []
    for line in text.splitlines(True):
        m = re.match(r'^(\s*wire\s+(?:\[(\d+):0\]\s+)?)([A-Za-z0-9_]+)(\s*=.*)$', line)
        if m and m.group(3) not in ctrl_wires and m.group(3) in [w[1] for w in wire_decls]:
            w = int(m.group(2)) + 1 if m.group(2) else 1
            if (m.group(3), w) not in mon_wires: mon_wires.append((m.group(3), w))
            out.append(f"{m.group(1)}{m.group(3)} /* verilator public */{m.group(4)}\n")
        else:
            out.append(line)
    return "".join(out)
with open("VIMacU_iso.sv", "w") as f: f.write(src[:m_start] + annotate(vdot_block) + src[m_end:])
noiso = re.sub(r"enE8 & _vimacs_", "1'h1 & _vimacs_", vdot_block)
noiso = re.sub(r"enE8 \? _vimacs_", "1'h1 ? _vimacs_", noiso)
noiso = re.sub(r"highNeedE8\s*\?", "1'h1 ?", noiso)
with open("VIMacU_noiso.sv", "w") as f:
    f.write((src[:m_start] + annotate(noiso) + src[m_end:]).replace("module VIMacU(", "module VIMacU_noiso(", 1))
hi_wires = [(n, w) for n, w in mon_wires if any(k in n for k in ['highTermsU','next_0_3','next_2_2','next_0_4','next_2_3','next_0_5','hiS','_next_carry_T_46','_next_carry_T_52','_next_carry_T_58','_next_carry_T_64','_next_carry_T_70','_next_carry_T_76','_hiSumU_T','_GEN_14','_GEN_15','_GEN_16','_GEN_17','_GEN_18'])]
hi_set = {n for n, _ in hi_wires}
with open("mon_wires.inc", "w") as f:
    f.write(f"#define NUM_MON_WIRES {len(mon_wires)}\n#define TOTAL_MON_BITS {sum(w for _,w in mon_wires)}\n#define HI_MON_BITS {sum(w for _,w in hi_wires)}\n")
    f.write("static inline void snapshot_iso(VVIMacU_iso_VIMacU* m, uint32_t* dst) {\n" + "".join(f"  dst[{i}]=(uint32_t)(m->{n});\n" for i,(n,_) in enumerate(mon_wires)) + "}\n")
    f.write("static inline void snapshot_noiso(VVIMacU_noiso_VIMacU_noiso* m, uint32_t* dst) {\n" + "".join(f"  dst[{i}]=(uint32_t)(m->{n});\n" for i,(n,_) in enumerate(mon_wires)) + "}\n")
    f.write("static const int is_hi_wire[NUM_MON_WIRES] = {" + ",".join("1" if n in hi_set else "0" for n,_ in mon_wires) + "};\n")
PY

verilator --cc --Mdir obj_iso -Wno-WIDTHEXPAND -Wno-WIDTHTRUNC -Wno-UNSIGNED -Wno-UNOPTFLAT -y "$RTL" --top-module VIMacU VIMacU_iso.sv --prefix VVIMacU_iso >/dev/null
verilator --cc --Mdir obj_noiso -Wno-WIDTHEXPAND -Wno-WIDTHTRUNC -Wno-UNSIGNED -Wno-UNOPTFLAT -y "$RTL" --top-module VIMacU_noiso VIMacU_noiso.sv --prefix VVIMacU_noiso >/dev/null
make -j"$(nproc)" -C obj_iso -f VVIMacU_iso.mk VVIMacU_iso__ALL.a >/dev/null
make -j"$(nproc)" -C obj_noiso -f VVIMacU_noiso.mk VVIMacU_noiso__ALL.a >/dev/null

VROOT="$(verilator --getenv VERILATOR_ROOT)"
g++ -O2 -I"$VROOT/include" -I"$VROOT/include/vltstd" -Iobj_iso -I. "$SCRIPT_DIR/sim_1m_random_vimacu.cpp" "$VROOT/include/verilated.cpp" "$VROOT/include/verilated_threads.cpp" obj_iso/VVIMacU_iso__ALL.a -o sim_1m_random -pthread
g++ -O2 -I"$VROOT/include" -I"$VROOT/include/vltstd" -Iobj_iso -Iobj_noiso -I. "$SCRIPT_DIR/sim_toggle_vimacu.cpp" "$VROOT/include/verilated.cpp" "$VROOT/include/verilated_threads.cpp" obj_iso/VVIMacU_iso__ALL.a obj_noiso/VVIMacU_noiso__ALL.a -o sim_toggle -pthread

./sim_1m_random
./sim_toggle | tee /tmp/vdot_toggle_chk.log
[ "$(grep -c 'OUT_DIFF=0' /tmp/vdot_toggle_chk.log)" -eq 4 ] || { echo "ERROR: OUT_DIFF != 0" >&2; exit 1; }
