#include "baremetal.h"
#include "vdot_intrinsics.h"

static int8_t a[16] __attribute__((aligned(16)));
static int8_t b[16] __attribute__((aligned(16)));

#define RUN_SWEEP(NAME, PREP, BODY) \
static void sweep_##NAME(void) { \
    puts_u("L1_" #NAME ":"); \
    uint64_t c0, c1; \
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vle8.v v1, (%0)\n vle8.v v2, (%1)\n vmv.v.i v0, 0\n vmv.v.i v3, 0\n" :: "r"(a), "r"(b) : "memory"); \
    PREP; \
    fence_all(); c0 = rd_mcycle(); fence_all(); \
    asm volatile(".rept 200\n" BODY "\n.endr\n" ::: "t0", "t1", "memory"); \
    fence_all(); c1 = rd_mcycle(); fence_all(); \
    puts_u(" N200="); putdec(c1 - c0); \
    PREP; \
    fence_all(); c0 = rd_mcycle(); fence_all(); \
    asm volatile(".rept 400\n" BODY "\n.endr\n" ::: "t0", "t1", "memory"); \
    fence_all(); c1 = rd_mcycle(); fence_all(); \
    puts_u(" N400="); putdec(c1 - c0); \
    PREP; \
    fence_all(); c0 = rd_mcycle(); fence_all(); \
    asm volatile(".rept 800\n" BODY "\n.endr\n" ::: "t0", "t1", "memory"); \
    fence_all(); c1 = rd_mcycle(); fence_all(); \
    puts_u(" N800="); putdec(c1 - c0); \
    puts_u("\n"); \
}

/* Contest baseline: 4 instr/iter (8 MACs/iter) */
RUN_SWEEP(base_contest,
    asm volatile("li t0, 8" ::: "t0"),
    "li t0, 8\n\tvsetvli t1, t0, e8, m1, ta, ma\n vwmul.vv v6, v1, v2\n vsetvli t1, t0, e16, m1, ta, ma\n vwredsum.vs v3, v6, v0")

/* vdot.vv independent throughput (8 MACs/iter) */
RUN_SWEEP(vdot_indep,
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma"),
    ".word 0xFA20A1D7")

/* vdot16.vv independent throughput (16 MACs/iter) */
RUN_SWEEP(vdot16_indep,
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma"),
    ".word 0xBA20A1D7")

/* vdot.acc.vv RAW dependency chain (same vd=v3 every cycle!) */
RUN_SWEEP(vdot_acc_raw,
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vmv.v.i v3, 0"),
    ".word 0xE620A1D7")

/* vdot16.acc.vv RAW dependency chain (same vd=v3 every cycle!) */
RUN_SWEEP(vdot16_acc_raw,
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vmv.v.i v3, 0"),
    ".word 0x5A20A1D7")

/* vdot16.acc.vv 4-way interleaved accumulators (v3, v4, v5, v6) hiding RAW latency */
RUN_SWEEP(vdot16_acc_4way,
    asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0"),
    ".word 0x5A20A1D7\n .word 0x5A20A257\n .word 0x5A20A2D7\n .word 0x5A20A357")

void kmain(void) {
    for (int i = 0; i < 16; i++) { a[i] = (int8_t)(i + 1); b[i] = (int8_t)(i + 1); }
    puts_u("=== L1 Peak Throughput & RAW Latency Sweep ===\n");
    sweep_base_contest();
    sweep_vdot_indep();
    sweep_vdot16_indep();
    sweep_vdot_acc_raw();
    sweep_vdot16_acc_raw();
    sweep_vdot16_acc_4way();
    puts_u("L1_DONE\n");
}
