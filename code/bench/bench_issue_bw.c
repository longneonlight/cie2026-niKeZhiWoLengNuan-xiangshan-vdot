#include "baremetal.h"
#include "vdot_intrinsics.h"

/* Microbenchmark: Vector Issue/Dispatch Bandwidth vs 7-cycle RAW Latency
 * Measures alternating independent vle8.v + vdot16.acc pairs (4/8 independent accumulators)
 * vs pure vdot16.acc independent throughput and pure vle8.v throughput.
 * Measures isolated marginal throughput to assess whether GEMV 5.05-5.82
 *   (finals_v7 L3 32x256 hot L1D; v8 memwall 4.35-5.91) MAC/cycle is bounded by vector issue/dispatch rate
 * rather than 7-cycle RAW latency (which has a 9.14 MAC/cycle roof at 4 rows).
 */
static int8_t buf_x[64] __attribute__((aligned(64)));
static int8_t buf_w[256] __attribute__((aligned(64)));

static void run_case(const char *name, int mode, int iters) {
    /* mode 0: 8x independent vdot16.acc (compute only, 8 insts/iter)
     * mode 1: 8x independent vle8.v (load only, 8 insts/iter)
     * mode 2: 4x interleaved (vle8.v + vdot16.acc) = 8 vec insts/iter (4 pairs, 4 accs)
     * mode 3: 8x interleaved (vle8.v + vdot16.acc) = 16 vec insts/iter (8 pairs, 8 accs)
     */
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vle8.v v1, (%0)\n"
        "vle8.v v2, (%1)\n vle8.v v3, (%1)\n vle8.v v4, (%1)\n vle8.v v5, (%1)\n"
        "vle8.v v6, (%1)\n vle8.v v7, (%1)\n vle8.v v8, (%1)\n vle8.v v9, (%1)\n"
        "vmv.v.i v10, 0\n vmv.v.i v11, 0\n vmv.v.i v12, 0\n vmv.v.i v13, 0\n"
        "vmv.v.i v14, 0\n vmv.v.i v15, 0\n vmv.v.i v16, 0\n vmv.v.i v17, 0\n"
        :: "r"(buf_x), "r"(buf_w) : "memory");

    /* Warmup */
    for (int i = 0; i < 8; i++) {
        asm volatile("vle8.v v2, (%0)\n" :: "r"(buf_w) : "memory");
        VDOT16_ACC_VV(10, 2, 1);
    }

    fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all();
    if (mode == 0) {
        for (int i = 0; i < iters; i++) {
            VDOT16_ACC_VV(10, 2, 1); VDOT16_ACC_VV(11, 3, 1);
            VDOT16_ACC_VV(12, 4, 1); VDOT16_ACC_VV(13, 5, 1);
            VDOT16_ACC_VV(14, 6, 1); VDOT16_ACC_VV(15, 7, 1);
            VDOT16_ACC_VV(16, 8, 1); VDOT16_ACC_VV(17, 9, 1);
        }
    } else if (mode == 1) {
        for (int i = 0; i < iters; i++) {
            asm volatile(
                "vle8.v v2, (%0)\n vle8.v v3, (%1)\n vle8.v v4, (%2)\n vle8.v v5, (%3)\n"
                "vle8.v v6, (%0)\n vle8.v v7, (%1)\n vle8.v v8, (%2)\n vle8.v v9, (%3)\n"
                :: "r"(buf_w), "r"(buf_w+16), "r"(buf_w+32), "r"(buf_w+48) : "memory");
        }
    } else if (mode == 2) {
        for (int i = 0; i < iters; i++) {
            asm volatile("vle8.v v2, (%0)\n" :: "r"(buf_w)    : "memory"); VDOT16_ACC_VV(10, 2, 1);
            asm volatile("vle8.v v3, (%0)\n" :: "r"(buf_w+16) : "memory"); VDOT16_ACC_VV(11, 3, 1);
            asm volatile("vle8.v v4, (%0)\n" :: "r"(buf_w+32) : "memory"); VDOT16_ACC_VV(12, 4, 1);
            asm volatile("vle8.v v5, (%0)\n" :: "r"(buf_w+48) : "memory"); VDOT16_ACC_VV(13, 5, 1);
        }
    } else {
        for (int i = 0; i < iters; i++) {
            asm volatile("vle8.v v2, (%0)\n" :: "r"(buf_w)     : "memory"); VDOT16_ACC_VV(10, 2, 1);
            asm volatile("vle8.v v3, (%0)\n" :: "r"(buf_w+16)  : "memory"); VDOT16_ACC_VV(11, 3, 1);
            asm volatile("vle8.v v4, (%0)\n" :: "r"(buf_w+32)  : "memory"); VDOT16_ACC_VV(12, 4, 1);
            asm volatile("vle8.v v5, (%0)\n" :: "r"(buf_w+48)  : "memory"); VDOT16_ACC_VV(13, 5, 1);
            asm volatile("vle8.v v6, (%0)\n" :: "r"(buf_w+64)  : "memory"); VDOT16_ACC_VV(14, 6, 1);
            asm volatile("vle8.v v7, (%0)\n" :: "r"(buf_w+80)  : "memory"); VDOT16_ACC_VV(15, 7, 1);
            asm volatile("vle8.v v8, (%0)\n" :: "r"(buf_w+96)  : "memory"); VDOT16_ACC_VV(16, 8, 1);
            asm volatile("vle8.v v9, (%0)\n" :: "r"(buf_w+112) : "memory"); VDOT16_ACC_VV(17, 9, 1);
        }
    }
    fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all();

    puts_u(name); puts_u(" iters="); putdec((uint64_t)iters);
    puts_u(" cyc="); putdec(c1 - c0);
    puts_u(" inst="); putdec(i1 - i0);
    puts_u("\n");
}

void kmain(void) {
    puts_u("=== Vector Issue/Dispatch Bandwidth Microbenchmark (vle8 + vdot16.acc) ===\n");
    for (int i = 0; i < 64; i++) buf_x[i] = (int8_t)(i - 32);
    for (int i = 0; i < 256; i++) buf_w[i] = (int8_t)((i * 7) & 0x3f);

    run_case("PURE_8x_VDOT16_ACC ", 0, 64);
    run_case("PURE_8x_VDOT16_ACC ", 0, 128);
    run_case("PURE_8x_VLE8       ", 1, 64);
    run_case("PURE_8x_VLE8       ", 1, 128);
    run_case("PAIR_4x_VLE8_VDOT  ", 2, 64);
    run_case("PAIR_4x_VLE8_VDOT  ", 2, 128);
    run_case("PAIR_8x_VLE8_VDOT  ", 3, 64);
    run_case("PAIR_8x_VLE8_VDOT  ", 3, 128);
    puts_u("ISSUE_BW_DONE\n");
}
