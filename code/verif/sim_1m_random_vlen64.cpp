#include "VVIMacU.h"
#include "verilated.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>

static uint64_t rng_state = 0x2026122864ULL;
static inline uint64_t xorshift64() {
    uint64_t x = rng_state;
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    rng_state = x;
    return x;
}

static inline uint64_t ref_vdot64(uint32_t op, uint32_t sew, uint64_t vs1, uint64_t vs2, uint64_t oldVd) {
    uint32_t acc = (op == 0x077 || op == 0x0F7) ? (uint32_t)(oldVd & 0xFFFFFFFFULL) : 0U;
    if (sew == 0) {
        int32_t lo = 0, hi = 0;
        for (int i = 0; i < 4; ++i) {
            int8_t a = (int8_t)((vs1 >> (8 * i)) & 0xFF);
            int8_t b = (int8_t)((vs2 >> (8 * i)) & 0xFF);
            lo += (int32_t)a * (int32_t)b;
        }
        for (int i = 4; i < 8; ++i) {
            int8_t a = (int8_t)((vs1 >> (8 * i)) & 0xFF);
            int8_t b = (int8_t)((vs2 >> (8 * i)) & 0xFF);
            hi += (int32_t)a * (int32_t)b;
        }
        if (op == 0x067) return (uint64_t)(uint32_t)lo;
        if (op == 0x077) return (uint64_t)(uint32_t)(acc + (uint32_t)lo);
        if (op == 0x0E7) return (uint64_t)(uint32_t)(lo + hi);
        if (op == 0x0F7) return (uint64_t)(uint32_t)(acc + (uint32_t)(lo + hi));
        if (op == 0x167) return ((uint64_t)(uint32_t)hi << 32) | (uint64_t)(uint32_t)lo;
    } else {
        uint32_t s = 0;
        for (int i = 0; i < 4; ++i) {
            int16_t a = (int16_t)((vs1 >> (16 * i)) & 0xFFFF);
            int16_t b = (int16_t)((vs2 >> (16 * i)) & 0xFFFF);
            s += (uint32_t)((int32_t)a * (int32_t)b);
        }
        if (op == 0x0E7) return (uint64_t)s;
        if (op == 0x0F7) return (uint64_t)(uint32_t)(acc + s);
    }
    return 0ULL;
}

static void tick(VVIMacU *dut) {
    dut->clock = 0; dut->eval();
    dut->clock = 1; dut->eval();
}

int main(int argc, char **argv) {
    Verilated::commandArgs(argc, argv);
    auto *dut = new VVIMacU;
    dut->reset = 1;
    dut->io_in_valid = 0;
    dut->io_out_ready = 1;
    for (int i = 0; i < 4; ++i) tick(dut);
    dut->reset = 0;

    struct Mode { const char *name; uint32_t op; uint32_t sew; };
    Mode modes[] = {
        {"vdot.vv (e8, 4xint8)",          0x067, 0},
        {"vdot.acc.vv (e8, 4xint8)",      0x077, 0},
        {"vdot16.vv (e8, 8xint8)",        0x0E7, 0},
        {"vdot16.acc.vv (e8, 8xint8)",    0x0F7, 0},
        {"vdot2.vv (e8, 2x4xint8)",       0x167, 0},
        {"vdot16.vv (e16, 4xint16)",      0x0E7, 1},
        {"vdot16.acc.vv (e16, 4xint16)",  0x0F7, 1},
    };
    const int N = 150000;
    uint64_t total = 0, fails = 0;
    std::printf("=== VIMacU (VLEN=64, 1xVIMac64b) Verilator RTL 1,050,000-Vector Random Equivalence Test ===\n");

    for (const auto &m : modes) {
        uint64_t q_exp[4] = {0, 0, 0, 0};
        bool q_vld[4] = {false, false, false, false};
        uint64_t q_op[4] = {0}, q_sew[4] = {0}, q_old[4] = {0};
        uint64_t m_fails = 0;

        for (int t = 0; t < N + 3; ++t) {
            bool inj = (t < N);
            uint64_t vs1 = 0, vs2 = 0, oldVd = 0;
            if (inj) {
                if (t == 0) { vs1 = 0x8080808080808080ULL; vs2 = 0x8080808080808080ULL; oldVd = 0x0001FFFFULL; }
                else if (t == 1) { vs1 = 0x7F7F7F7F7F7F7F7FULL; vs2 = 0x8080808080808080ULL; oldVd = 0x00020000ULL; }
                else if (t == 2) { vs1 = 0ULL; vs2 = 0ULL; oldVd = 0xDEADBEEF0001FFFFULL; }
                else { vs1 = xorshift64(); vs2 = xorshift64(); oldVd = xorshift64(); }
            }

            dut->io_in_valid = inj ? 1 : 0;
            dut->io_in_bits_ctrl_fuOpType = m.op;
            dut->io_in_bits_ctrl_vpu_vsew = m.sew;
            dut->io_in_bits_ctrl_vpu_vlmul = 0;
            dut->io_in_bits_ctrl_vpu_vstart = 0;
            dut->io_in_bits_ctrl_vpu_vm = 1;
            dut->io_in_bits_ctrl_vpu_vta = 1;
            dut->io_in_bits_ctrl_vpu_vma = 1;
            dut->io_in_bits_data_src_0 = vs1;
            dut->io_in_bits_data_src_1 = vs2;
            dut->io_in_bits_data_src_2 = oldVd;
            dut->io_in_bits_data_src_4 = 8;

            // External S2 pipe signals (2-cycle latency)
            dut->io_in_bits_validPipe_2 = q_vld[1] ? 1 : 0;
            dut->io_in_bits_ctrlPipe_2_fuOpType = q_op[1];
            dut->io_in_bits_ctrlPipe_2_vpu_vsew = q_sew[1];
            dut->io_in_bits_ctrlPipe_2_vpu_vlmul = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vstart = 0;
            dut->io_in_bits_ctrlPipe_2_vpu_vm = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vta = 1;
            dut->io_in_bits_ctrlPipe_2_vpu_vma = 1;
            dut->io_in_bits_dataPipe_2_src_2 = q_old[1];
            dut->io_in_bits_dataPipe_2_src_4 = 8;

            dut->clock = 0; dut->eval();

            if (q_vld[1]) {
                uint64_t got = dut->io_out_bits_res_data;
                uint64_t exp = q_exp[1];
                if (!dut->io_out_valid || got != exp) {
                    if (m_fails < 5) {
                        std::printf("FAIL %s t=%d vld=%d got=0x%016lx exp=0x%016lx\n",
                            m.name, t, (int)dut->io_out_valid, (unsigned long)got, (unsigned long)exp);
                    }
                    m_fails++;
                }
                total++;
            }

            dut->clock = 1; dut->eval();

            q_exp[1] = q_exp[0]; q_vld[1] = q_vld[0]; q_op[1] = q_op[0]; q_sew[1] = q_sew[0]; q_old[1] = q_old[0];
            q_exp[0] = inj ? ref_vdot64(m.op, m.sew, vs1, vs2, oldVd) : 0ULL;
            q_vld[0] = inj;
            q_op[0]  = m.op;
            q_sew[0] = m.sew;
            q_old[0] = oldVd;
        }
        fails += m_fails;
        std::printf("  %-32s : %d vectors, fails=%lu\n", m.name, N, (unsigned long)m_fails);
    }
    std::printf("TOTAL_VECTORS=%lu TOTAL_FAILS=%lu RESULT=%s\n",
        (unsigned long)total, (unsigned long)fails, fails == 0 ? "PASS" : "FAIL");
    delete dut;
    return fails == 0 ? 0 : 1;
}
