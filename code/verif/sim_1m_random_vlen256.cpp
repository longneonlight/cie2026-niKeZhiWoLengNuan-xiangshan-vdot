// Verilator RTL Unit-Level 1,050,000-Vector Randomized Equivalence Test for VLEN=256 VIMacU
// Tests all 7 legal (op, SEW) modes x 150,000 random 256-bit vectors (32x int8 / 16x int16),
// including 2^19 Baugh-Wooley borrow boundaries (0x0007FFFF / 0x00080000) and upper-bit zeroing.
#include <cstdio>
#include <cstdint>
#include <cstring>
#include "VVIMacU.h"
#include "verilated.h"

static uint64_t rng_s = 0x9e3779b97f4a7c15ULL;
static inline uint32_t next32() {
    uint64_t x = rng_s;
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    rng_s = x;
    return (uint32_t)x;
}

static void calc_ref(uint32_t op, int sew, const uint32_t s0[8], const uint32_t s1[8], const uint32_t s2[8], uint32_t exp[8]) {
    memset(exp, 0, 32);
    const int8_t*  a8  = reinterpret_cast<const int8_t*>(s0);
    const int8_t*  b8  = reinterpret_cast<const int8_t*>(s1);
    const int16_t* a16 = reinterpret_cast<const int16_t*>(s0);
    const int16_t* b16 = reinterpret_cast<const int16_t*>(s1);
    uint32_t old_lo = s2[0];

    if (sew == 0) {
        int32_t lo = 0, hi = 0;
        for (int i = 0; i < 16; i++) lo += (int32_t)a8[i] * (int32_t)b8[i];
        for (int i = 16; i < 32; i++) hi += (int32_t)a8[i] * (int32_t)b8[i];
        if (op == 0x067)      exp[0] = (uint32_t)lo;
        else if (op == 0x077) exp[0] = old_lo + (uint32_t)lo;
        else if (op == 0x0E7) exp[0] = (uint32_t)(lo + hi);
        else if (op == 0x0F7) exp[0] = old_lo + (uint32_t)(lo + hi);
        else if (op == 0x167) { exp[0] = (uint32_t)lo; exp[1] = (uint32_t)hi; }
    } else {
        uint32_t sum = 0;
        for (int i = 0; i < 16; i++) sum += (uint32_t)((int32_t)a16[i] * (int32_t)b16[i]);
        if (op == 0x0E7)      exp[0] = sum;
        else if (op == 0x0F7) exp[0] = old_lo + sum;
    }
}

template <class T>
static auto set_out_ready(T *d, int) -> decltype((void)(d->io_out_ready = 1)) {
    d->io_out_ready = 1;
}
template <class T>
static void set_out_ready(T *, long) {}

int main() {
    VVIMacU* dut = new VVIMacU;
    dut->reset = 1; dut->io_in_valid = 0; set_out_ready(dut, 0);
    for (int i = 0; i < 4; i++) {
        dut->clock = 0; dut->eval();
        dut->clock = 1; dut->eval();
    }
    dut->reset = 0;

    struct Mode { const char* name; uint32_t op; int sew; };
    Mode modes[7] = {
        {"vdot.vv (SEW=8, 16x int8)",        0x067, 0},
        {"vdot.acc.vv (SEW=8, 16x int8)",    0x077, 0},
        {"vdot16.vv (SEW=8, 32x int8)",      0x0E7, 0},
        {"vdot16.acc.vv (SEW=8, 32x int8)",  0x0F7, 0},
        {"vdot2.vv (SEW=8, 2x16x int8)",     0x167, 0},
        {"vdot16.vv (SEW=16, 16x int16)",    0x0E7, 1},
        {"vdot16.acc.vv (SEW=16, 16x int16)",0x0F7, 1},
    };

    const int N = 150000;
    uint64_t total_fails = 0;
    uint32_t pipe_s0[3][8], pipe_s1[3][8], pipe_s2[3][8];
    uint32_t pipe_op[3] = {0}, pipe_sew[3] = {0};

    printf("=== VIMacU (VLEN=256, 4xVIMac64b) Verilator RTL 1,050,000-Vector Randomized Equivalence Test ===\n");
    for (int ci = 0; ci < 7; ci++) {
        uint64_t cfails = 0;
        for (int t = 0; t < N + 2; t++) {
            uint32_t s0[8], s1[8], s2[8];
            for (int k = 0; k < 8; k++) { s0[k] = next32(); s1[k] = next32(); s2[k] = next32(); }
            if (t == 0) { s2[0] = 0x0007FFFFu; }
            else if (t == 1) { s2[0] = 0x00080000u; }
            else if (t == 2) { memset(s0, 0x80, 32); memset(s1, 0x80, 32); s2[0] = 0xFFFFFFFFu; }
            else if (t == 3) { memset(s0, 0x7F, 32); memset(s1, 0x80, 32); s2[0] = 0x00080000u; }

            int idx = t % 3;
            int chk = (t + 1) % 3; // t - 2 mod 3
            memcpy(pipe_s0[idx], s0, 32);
            memcpy(pipe_s1[idx], s1, 32);
            memcpy(pipe_s2[idx], s2, 32);
            pipe_op[idx] = modes[ci].op;
            pipe_sew[idx] = modes[ci].sew;

            dut->io_in_valid = 1;
            dut->io_in_bits_ctrl_fuOpType = modes[ci].op;
            dut->io_in_bits_ctrl_vpu_vsew = modes[ci].sew;
            for (int k = 0; k < 8; k++) {
                dut->io_in_bits_data_src_0[k] = s0[k];
                dut->io_in_bits_data_src_1[k] = s1[k];
                dut->io_in_bits_data_src_2[k] = s2[k];
            }

            dut->io_in_bits_validPipe_2 = (t >= 2) ? 1 : 0;
            dut->io_in_bits_ctrlPipe_2_fuOpType = pipe_op[chk];
            dut->io_in_bits_ctrlPipe_2_vpu_vsew = pipe_sew[chk];
            dut->io_in_bits_ctrlPipe_2_vpu_vlmul = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vm = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vstart = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vta = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vma = 1;
            dut->io_in_bits_dataPipe_2_src_4 = 32;
            for (int k = 0; k < 8; k++) dut->io_in_bits_dataPipe_2_src_2[k] = pipe_s2[chk][k];

            dut->clock = 0; dut->eval();
            if (t >= 2) {
                uint32_t exp[8];
                calc_ref(pipe_op[chk], pipe_sew[chk], pipe_s0[chk], pipe_s1[chk], pipe_s2[chk], exp);
                bool bad = (!dut->io_out_valid) || (dut->io_out_bits_res_vxsat != 0);
                for (int k = 0; k < 8; k++) {
                    if (dut->io_out_bits_res_data[k] != exp[k]) bad = true;
                }
                if (bad) {
                    if (cfails < 3) {
                        printf("  MISMATCH %s t=%d got=%08x/%08x exp=%08x/%08x vld=%d\n",
                               modes[ci].name, t,
                               dut->io_out_bits_res_data[0], dut->io_out_bits_res_data[1],
                               exp[0], exp[1], (int)dut->io_out_valid);
                    }
                    cfails++;
                }
            }
            dut->clock = 1; dut->eval();
        }
        total_fails += cfails;
        printf("  %-34s : %7d random vectors | FAILS=%lu | %s\n",
               modes[ci].name, N, cfails, cfails == 0 ? "PASS" : "FAIL");
    }

    printf("TOTAL_VECTORS=%d TOTAL_FAILS=%lu RESULT=%s\n", 7 * N, total_fails, total_fails == 0 ? "PASS" : "FAIL");
    delete dut;
    return total_fails ? 1 : 0;
}
