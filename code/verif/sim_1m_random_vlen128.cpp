#include <cstdio>
#include <cstdint>
#include <cstring>
#include "VVIMacU_iso.h"

static uint64_t rng = 0x20261226cafe1234ull;
static inline uint32_t next32() {
    rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17;
    return (uint32_t)rng;
}

static void golden_vdot(uint32_t op, uint32_t sew, const uint32_t s0[4], const uint32_t s1[4], const uint32_t s2[4], uint32_t out[4]) {
    const int8_t* a8 = (const int8_t*)s0;
    const int8_t* b8 = (const int8_t*)s1;
    const int16_t* a16 = (const int16_t*)s0;
    const int16_t* b16 = (const int16_t*)s1;
    uint32_t old0 = s2[0];
    out[0] = out[1] = out[2] = out[3] = 0;
    if (sew == 0) {
        uint32_t lo = 0, hi = 0;
        for (int i = 0; i < 8; i++) lo += (uint32_t)((int32_t)a8[i] * (int32_t)b8[i]);
        for (int i = 8; i < 16; i++) hi += (uint32_t)((int32_t)a8[i] * (int32_t)b8[i]);
        if (op == 0x67) out[0] = lo;
        else if (op == 0x77) out[0] = lo + old0;
        else if (op == 0xE7) out[0] = lo + hi;
        else if (op == 0xF7) out[0] = lo + hi + old0;
        else if (op == 0x167) { out[0] = lo; out[1] = hi; }
    } else {
        uint32_t sum = 0;
        for (int i = 0; i < 8; i++) sum += (uint32_t)((int32_t)a16[i] * (int32_t)b16[i]);
        if (op == 0xE7) out[0] = sum;
        else if (op == 0xF7) out[0] = sum + old0;
    }
}

int main() {
    VVIMacU_iso* dut = new VVIMacU_iso;
    dut->reset = 1;
    for (int i = 0; i < 4; i++) { dut->clock = 0; dut->eval(); dut->clock = 1; dut->eval(); }
    dut->reset = 0;

    // 7 valid (op, sew) combinations x 150,000 random vectors = 1,050,000 hardware evaluations!
    struct Case { const char* name; uint32_t op; uint32_t sew; };
    Case cases[7] = {
        {"vdot.vv (SEW=8)",       0x67,  0},
        {"vdot.acc.vv (SEW=8)",   0x77,  0},
        {"vdot16.vv (SEW=8)",     0xE7,  0},
        {"vdot16.acc.vv (SEW=8)", 0xF7,  0},
        {"vdot2.vv (SEW=8)",      0x167, 0},
        {"vdot16.vv (SEW=16)",    0xE7,  1},
        {"vdot16.acc.vv (SEW=16)",0xF7,  1},
    };
    const int N = 150000;
    uint64_t total = 0, fails = 0;

    // VIMacU has 2-cycle latency: drive input at cycle t, check output at cycle t+2
    uint32_t pipe_s0[3][4], pipe_s1[3][4], pipe_s2[3][4];
    uint32_t pipe_op[3] = {0}, pipe_sew[3] = {0};

    printf("=== VIMacU (VLEN=128) Verilator RTL 1,050,000-Vector Randomized Equivalence Test ===\n");
    for (int ci = 0; ci < 7; ci++) {
        uint64_t cfails = 0;
        for (int t = 0; t < N + 2; t++) {
            uint32_t s0[4], s1[4], s2[4];
            for (int k = 0; k < 4; k++) { s0[k] = next32(); s1[k] = next32(); s2[k] = next32(); }
            if (t == 0) s2[0] = 0x0003FFFFu;
            if (t == 1) s2[0] = 0x00040000u;

            int idx = t % 3;
            int chk = (t + 1) % 3; // t - 2 mod 3
            memcpy(pipe_s0[idx], s0, 16);
            memcpy(pipe_s1[idx], s1, 16);
            memcpy(pipe_s2[idx], s2, 16);
            pipe_op[idx] = cases[ci].op;
            pipe_sew[idx] = cases[ci].sew;

            dut->io_in_valid = 1;
            dut->io_in_bits_ctrl_fuOpType = cases[ci].op;
            dut->io_in_bits_ctrl_vpu_vsew = cases[ci].sew;
            for (int k = 0; k < 4; k++) {
                dut->io_in_bits_data_src_0[k] = s0[k];
                dut->io_in_bits_data_src_1[k] = s1[k];
                dut->io_in_bits_data_src_2[k] = s2[k];
            }

            // Stage-2 ctrlPipe_2 & dataPipe_2 correspond to t-2 (chk)
            dut->io_in_bits_validPipe_2 = (t >= 2) ? 1 : 0;
            dut->io_in_bits_ctrlPipe_2_fuOpType = pipe_op[chk];
            dut->io_in_bits_ctrlPipe_2_vpu_vsew = pipe_sew[chk];
            dut->io_in_bits_ctrlPipe_2_vpu_vlmul = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vm = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vstart = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vta = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vma = 1;
            dut->io_in_bits_dataPipe_2_src_4 = 16;
            for (int k = 0; k < 4; k++) {
                dut->io_in_bits_dataPipe_2_src_2[k] = pipe_s2[chk][k];
                dut->io_in_bits_dataPipe_2_src_3[k] = 0xffffffffu;
            }

            dut->clock = 0; dut->eval();
            if (t >= 2) {
                uint32_t exp[4];
                golden_vdot(pipe_op[chk], pipe_sew[chk], pipe_s0[chk], pipe_s1[chk], pipe_s2[chk], exp);
                total++;
                if (dut->io_out_bits_res_data[0] != exp[0] || dut->io_out_bits_res_data[1] != exp[1] ||
                    dut->io_out_bits_res_data[2] != exp[2] || dut->io_out_bits_res_data[3] != exp[3] ||
                    dut->io_out_bits_ctrl_exceptionVec_2 != 0 || dut->io_out_bits_res_vxsat != 0) {
                    if (cfails < 3) {
                        printf("FAIL %s t=%d got=%08x_%08x exp=%08x_%08x exc=%d sat=%d\n",
                               cases[ci].name, t, dut->io_out_bits_res_data[1], dut->io_out_bits_res_data[0],
                               exp[1], exp[0], dut->io_out_bits_ctrl_exceptionVec_2, dut->io_out_bits_res_vxsat);
                    }
                    cfails++; fails++;
                }
            }
            dut->clock = 1; dut->eval();
        }
        printf("  %-24s : %7d random vectors | FAILS=%lu | %s\n", cases[ci].name, N, cfails, cfails == 0 ? "PASS" : "FAIL");
    }
    printf("TOTAL_VECTORS=%lu TOTAL_FAILS=%lu RESULT=%s\n", total, fails, fails == 0 ? "PASS" : "FAIL");
    delete dut;
    return fails ? 1 : 0;
}
