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

template<typename T>
static void drive_rand(T* dut, uint32_t op, uint32_t sew) {
    dut->io_in_valid = 1;
    dut->io_in_bits_validPipe_2 = 1;
    dut->io_in_bits_ctrl_fuOpType = op;
    dut->io_in_bits_ctrlPipe_2_fuOpType = op;
    dut->io_in_bits_ctrl_vpu_vsew = sew;
    dut->io_in_bits_ctrlPipe_2_vpu_vsew = sew;
    dut->io_in_bits_ctrlPipe_2_vpu_vlmul = 0; // m1
    dut->io_in_bits_ctrlPipe_2_vpu_vm = 1;
    dut->io_in_bits_ctrlPipe_2_vpu_vstart = 0;
    dut->io_in_bits_ctrlPipe_2_vpu_vta = 1;
    dut->io_in_bits_ctrlPipe_2_vpu_vma = 1;
    dut->io_in_bits_dataPipe_2_src_4 = 16; // vl=16
    for (int i = 0; i < 4; i++) {
        uint32_t r0 = xorshift32(), r1 = xorshift32(), r2 = xorshift32();
        dut->io_in_bits_data_src_0[i] = r0;
        dut->io_in_bits_data_src_1[i] = r1;
        dut->io_in_bits_data_src_2[i] = r2;
        dut->io_in_bits_dataPipe_2_src_2[i] = r2;
        dut->io_in_bits_dataPipe_2_src_3[i] = 0xffffffffu;
    }
}

struct Stats {
    uint64_t total_toggles;
    uint64_t hi_toggles;
};

static void run_workload(const char* name, int mode, int cycles, VVIMacU_iso* iso, VVIMacU_noiso* noiso) {
    uint32_t prev_iso[NUM_MON_WIRES], cur_iso[NUM_MON_WIRES];
    uint32_t prev_no[NUM_MON_WIRES],  cur_no[NUM_MON_WIRES];
    Stats s_iso = {0, 0}, s_no = {0, 0};

    // Reset 4 cycles
    iso->reset = 1; noiso->reset = 1;
    for (int c = 0; c < 4; c++) {
        iso->clock = 0; noiso->clock = 0; iso->eval(); noiso->eval();
        iso->clock = 1; noiso->clock = 1; iso->eval(); noiso->eval();
    }
    iso->reset = 0; noiso->reset = 0;

    // 4-cycle pipeline warmup + N measured cycles
    const uint32_t non_vdot_ops[3] = {0x00, 0x08, 0x20}; // vmul / vmacc / vwmul
    for (int c = 0; c < cycles + 5; c++) {
        uint32_t op = 0x00, sew = 0;
        if (mode == 0) { // 100% non-vdot RVV (vmul/vmacc/vwmul)
            op = non_vdot_ops[c % 3]; sew = 0;
        } else if (mode == 1) { // 100% 8-elem vdot.acc.vv (high-half 19b CSA should be 0% toggle)
            op = 0x77; sew = 0;
        } else if (mode == 2) { // Mixed 10% vdot16.acc.vv + 90% non-vdot RVV
            op = (c % 10 == 0) ? 0xF7 : non_vdot_ops[c % 3]; sew = 0;
        } else { // 100% vdot16.acc.vv (full-load sanity check: iso == noiso output!)
            op = 0xF7; sew = 0;
        }
        uint32_t saved_rng = rng_state;
        drive_rand(iso, op, sew);
        rng_state = saved_rng;
        drive_rand(noiso, op, sew);

        iso->clock = 0; noiso->clock = 0; iso->eval(); noiso->eval();
        iso->clock = 1; noiso->clock = 1; iso->eval(); noiso->eval();

        snapshot_iso(iso->VIMacU, cur_iso);
        snapshot_noiso(noiso->VIMacU_noiso, cur_no);
        if (c >= 5) {
            for (int i = 0; i < NUM_MON_WIRES; i++) {
                int ti = popcnt32(cur_iso[i] ^ prev_iso[i]);
                int tn = popcnt32(cur_no[i] ^ prev_no[i]);
                s_iso.total_toggles += ti;
                s_no.total_toggles  += tn;
                if (is_hi_wire[i]) {
                    s_iso.hi_toggles += ti;
                    s_no.hi_toggles  += tn;
                }
            }
        }
        memcpy(prev_iso, cur_iso, sizeof(cur_iso));
        memcpy(prev_no,  cur_no,  sizeof(cur_no));
    }

    double rate_iso = 100.0 * s_iso.total_toggles / ((double)cycles * TOTAL_MON_BITS);
    double rate_no  = 100.0 * s_no.total_toggles  / ((double)cycles * TOTAL_MON_BITS);
    double red_all  = s_no.total_toggles ? 100.0 * (1.0 - (double)s_iso.total_toggles / s_no.total_toggles) : 0.0;
    double red_hi   = s_no.hi_toggles    ? 100.0 * (1.0 - (double)s_iso.hi_toggles    / s_no.hi_toggles)    : 0.0;
    printf("%-36s | no_iso=%8lu (%5.2f%%) | iso=%8lu (%5.2f%%) | ALL_REDUCTION=%6.2f%% | HI19B_REDUCTION=%6.2f%%\n",
           name, s_no.total_toggles, rate_no, s_iso.total_toggles, rate_iso, red_all, red_hi);
}

int main() {
    printf("=== VIMacU finals_v7 Operand Isolation Toggle-Rate Quantification (Verilator RTL) ===\n");
    printf("Monitored vdot CSA/CPA datapath: %d internal wires, %d total bits (high-half 19b CSA subset: %d bits)\n",
           NUM_MON_WIRES, TOTAL_MON_BITS, HI_MON_BITS);
    VVIMacU_iso* iso = new VVIMacU_iso;
    VVIMacU_noiso* noiso = new VVIMacU_noiso;
    run_workload("W1: 100% Non-vdot RVV (2000 cyc)",      0, 2000, iso, noiso);
    run_workload("W2: 100% 8-elem vdot.acc (2000 cyc)",    1, 2000, iso, noiso);
    run_workload("W3: Mixed 10% vdot16 + 90% RVV",         2, 2000, iso, noiso);
    run_workload("W4: 100% 16-elem vdot16.acc (sanity)",   3, 2000, iso, noiso);
    delete iso; delete noiso;
    return 0;
}
