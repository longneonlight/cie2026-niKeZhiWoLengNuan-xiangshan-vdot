#include <cstdio>
#include <cstdint>
#include <cstring>
#include "VVIMacU_iso.h"
#include "VVIMacU_iso_VIMacU.h"
#include "VVIMacU_noiso.h"
#include "VVIMacU_noiso_VIMacU_noiso.h"
#include "mon_wires.inc"

static uint32_t rng_state = 0x20261226u;
static inline uint32_t xorshift32() {
    uint32_t x = rng_state;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    return rng_state = x;
}
static inline int popcnt32(uint32_t x) { return __builtin_popcount(x); }

// Real XiangShan VimacOpcode values: vmul=0x60, vwmul=0x68, vmacc=0x72
static const uint32_t REAL_NON_VDOT_OPS[3] = {0x60, 0x68, 0x72};

struct Stats { uint64_t total_toggles, hi_toggles, out_mismatches; };

static uint64_t run_workload(const char* name, int mode, int cycles, VVIMacU_iso* iso, VVIMacU_noiso* noiso) {
    uint32_t prev_iso[NUM_MON_WIRES] = {0}, cur_iso[NUM_MON_WIRES] = {0};
    uint32_t prev_no[NUM_MON_WIRES]  = {0}, cur_no[NUM_MON_WIRES]  = {0};
    uint32_t pipe_op[3] = {0x60, 0x60, 0x60}, pipe_sew[3] = {0, 0, 0}, pipe_s2[3][4] = {{0}};
    Stats s_iso = {0, 0, 0}, s_no = {0, 0, 0};

    iso->reset = 1; noiso->reset = 1;
    for (int c = 0; c < 4; c++) {
        iso->clock = 0; noiso->clock = 0; iso->eval(); noiso->eval();
        iso->clock = 1; noiso->clock = 1; iso->eval(); noiso->eval();
    }
    iso->reset = 0; noiso->reset = 0;

    for (int c = 0; c < cycles + 6; c++) {
        uint32_t op = 0x60, sew = 0;
        if (mode == 0)      { op = REAL_NON_VDOT_OPS[c % 3]; sew = 0; }
        else if (mode == 1) { op = 0x77; sew = 0; } // 100% 8-elem vdot.acc.vv
        else if (mode == 2) { op = (c % 10 == 0) ? 0xF7 : REAL_NON_VDOT_OPS[c % 3]; sew = 0; } // 10% vdot16.acc + 90% real RVV
        else                { op = 0xF7; sew = 0; } // 100% 16-elem vdot16.acc.vv

        uint32_t s0[4], s1[4], s2[4];
        for (int i = 0; i < 4; i++) { s0[i] = xorshift32(); s1[i] = xorshift32(); s2[i] = xorshift32(); }
        int idx = c % 3, chk = (c + 1) % 3; // 2-cycle pipeline alignment (t vs t-2)
        pipe_op[idx] = op; pipe_sew[idx] = sew; memcpy(pipe_s2[idx], s2, 16);

        auto drive = [&](auto* dut) {
            dut->io_in_valid = 1;
            dut->io_in_bits_ctrl_fuOpType = op;
            dut->io_in_bits_ctrl_vpu_vsew = sew;
            dut->io_in_bits_validPipe_2 = (c >= 2) ? 1 : 0;
            dut->io_in_bits_ctrlPipe_2_fuOpType = pipe_op[chk];
            dut->io_in_bits_ctrlPipe_2_vpu_vsew = pipe_sew[chk];
            dut->io_in_bits_ctrlPipe_2_vpu_vlmul = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vm = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vstart = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vta = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vma = 1;
            dut->io_in_bits_dataPipe_2_src_4 = 16;
            for (int i = 0; i < 4; i++) {
                dut->io_in_bits_data_src_0[i] = s0[i];
                dut->io_in_bits_data_src_1[i] = s1[i];
                dut->io_in_bits_data_src_2[i] = s2[i];
                dut->io_in_bits_dataPipe_2_src_2[i] = pipe_s2[chk][i];
                dut->io_in_bits_dataPipe_2_src_3[i] = 0xffffffffu;
            }
        };
        drive(iso); drive(noiso);

        iso->clock = 0; noiso->clock = 0; iso->eval(); noiso->eval();
        if (c >= 6) {
            // Strictly assert bit-exact architectural output equivalence every measured cycle!
            for (int i = 0; i < 4; i++) {
                if (iso->io_out_bits_res_data[i] != noiso->io_out_bits_res_data[i]) s_iso.out_mismatches++;
            }
            if (iso->io_out_bits_res_vxsat != noiso->io_out_bits_res_vxsat ||
                iso->io_out_bits_ctrl_exceptionVec_2 != noiso->io_out_bits_ctrl_exceptionVec_2) s_iso.out_mismatches++;
        }
        iso->clock = 1; noiso->clock = 1; iso->eval(); noiso->eval();

        snapshot_iso(iso->VIMacU, cur_iso);
        snapshot_noiso(noiso->VIMacU_noiso, cur_no);
        if (c >= 6) {
            for (int i = 0; i < NUM_MON_WIRES; i++) {
                int ti = popcnt32(cur_iso[i] ^ prev_iso[i]);
                int tn = popcnt32(cur_no[i] ^ prev_no[i]);
                s_iso.total_toggles += ti; s_no.total_toggles += tn;
                if (is_hi_wire[i]) { s_iso.hi_toggles += ti; s_no.hi_toggles += tn; }
            }
        }
        memcpy(prev_iso, cur_iso, sizeof(cur_iso));
        memcpy(prev_no,  cur_no,  sizeof(cur_no));
    }

    double rate_iso = 100.0 * s_iso.total_toggles / ((double)cycles * TOTAL_MON_BITS);
    double rate_no  = 100.0 * s_no.total_toggles  / ((double)cycles * TOTAL_MON_BITS);
    double red_all  = s_no.total_toggles ? 100.0 * (1.0 - (double)s_iso.total_toggles / s_no.total_toggles) : 0.0;
    double red_hi   = s_no.hi_toggles    ? 100.0 * (1.0 - (double)s_iso.hi_toggles    / s_no.hi_toggles)    : 0.0;
    printf("%-38s | no_iso=%8lu (%5.2f%%) | iso=%8lu (%5.2f%%) | ALL_RED=%6.2f%% | HI19B_RED=%6.2f%% | OUT_DIFF=%lu\n",
           name, s_no.total_toggles, rate_no, s_iso.total_toggles, rate_iso, red_all, red_hi, s_iso.out_mismatches);
    return s_iso.out_mismatches;
}

int main() {
    printf("=== VIMacU finals_v8 Operand Isolation Internal CSA/CPA Toggle-Rate (Verilator RTL, Bit-Exact Verified) ===\n");
    printf("Scope: vdot internal reduction network ONLY (%d wires, %d bits; high-half 19b CSA subset: %d bits), NOT full-FU power.\n",
           NUM_MON_WIRES, TOTAL_MON_BITS, HI_MON_BITS);
    printf("Non-vdot ops: real XiangShan VimacOpcode vmul(0x60)/vwmul(0x68)/vmacc(0x72), 2-cycle pipeline aligned.\n");
    VVIMacU_iso* iso = new VVIMacU_iso;
    VVIMacU_noiso* noiso = new VVIMacU_noiso;
    uint64_t total_diff = 0;
    total_diff += run_workload("W1: 100% Non-vdot RVV (2000 cyc)",      0, 2000, iso, noiso);
    total_diff += run_workload("W2: 100% 8-elem vdot.acc (2000 cyc)",    1, 2000, iso, noiso);
    total_diff += run_workload("W3: Mixed 10% vdot16.acc + 90% RVV",     2, 2000, iso, noiso);
    total_diff += run_workload("W4: 100% 16-elem vdot16.acc (sanity)",   3, 2000, iso, noiso);
    delete iso; delete noiso;
    return total_diff ? 1 : 0;
}
