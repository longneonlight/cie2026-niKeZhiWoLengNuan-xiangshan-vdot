#include "baremetal.h"
#include "vdot_intrinsics.h"

#define KLEN 1024
static int8_t vx[KLEN] __attribute__((aligned(64)));
static int8_t vy[KLEN] __attribute__((aligned(64)));

static int32_t dot_scalar(const int8_t *x, const int8_t *y, int k) {
    int32_t acc = 0;
    for (int i = 0; i < k; i++) acc += (int32_t)x[i] * (int32_t)y[i];
    return acc;
}

/* Contest naive baseline: vsetvli e8 + vwmul + vsetvli e16 + vwredsum every 8 elems */
static int32_t dot_rvv_naive(const int8_t *x, const int8_t *y, int k) {
    int32_t acc = 0;
    asm volatile("vsetivli zero, 8, e16, m1, ta, ma\n vmv.v.i v0, 0" ::: "memory");
    for (int i = 0; i < k; i += 8) {
        int32_t part;
        asm volatile(
            "vsetivli zero, 8, e8, m1, ta, ma\n"
            "vle8.v v1, (%1)\n"
            "vle8.v v2, (%2)\n"
            "vwmul.vv v6, v1, v2\n"
            "vsetivli zero, 8, e16, m1, ta, ma\n"
            "vwredsum.vs v3, v6, v0\n"
            "vsetivli zero, 4, e32, m1, ta, ma\n"
            "vmv.x.s %0, v3\n"
            : "=r"(part) : "r"(x + i), "r"(y + i) : "memory");
        acc += part;
    }
    return acc;
}

/* Strong RVV 1.0 baseline: vwmacc.vv tiled (NO vsetvli inside inner loop, 2 accumulators, reduce every 16 iters to avoid int16 overflow!)
 * Note: max |int8*int8| = 16384; wait: 2 products could reach 32768 which overflows int16!
 * So safe exact int32 accumulation in RVV 1.0 uses vwmul.vv (e8->e16) + vwadd.wv (e16->e32) with NO vsetvli thrashing?
 * Even better: e8->e16 vwmul.vv (8 elems, vl=8, m1->m2) or e8->e16 vwmacc.vv for 1 iter? Wait: 16-bit signed max is 32767,
 * and (-128)*(-128) = +16384, so 2 sums of (-128)*(-128) = 32768 OVERFLOWS int16!
 * Therefore, a truly exact RVV 1.0 int8->int32 kernel MUST widen to int32:
 *   vsetvli e8, m1 (vl=16) -> vwmul.vv v4(m2), v1, v2 -> vsetvli e16, m2 (vl=16) -> vwadd.wv v8(m4), v8(m4), v4(m2)
 * OR with e8->e16 vwmul (vl=8, m1->m1) + e16->e32 vwadd.wv (vl=8, m1->m2) -> single vredsum.vs at end!
 * AND we also benchmark a 16-elem/iter unrolled RVV 1.0 kernel (vle8 16B, vwmul m1->m2, vwadd.wv m2->m4, single vredsum at end)!
 */
static int32_t dot_rvv_strong_exact(const int8_t *x, const int8_t *y, int k) {
    int32_t res = 0;
    asm volatile(
        "vsetivli zero, 16, e32, m4, ta, ma\n"
        "vmv.v.i v8, 0\n"
        "vsetivli zero, 4, e32, m1, ta, ma\n"
        "vmv.v.i v0, 0\n"
        ::: "memory");
    for (int i = 0; i < k; i += 16) {
        asm volatile(
            "vsetivli zero, 16, e8, m1, ta, ma\n"
            "vle8.v v1, (%0)\n"
            "vle8.v v2, (%1)\n"
            "vwmul.vv v4, v1, v2\n"
            "vsetivli zero, 16, e16, m2, ta, ma\n"
            "vwadd.wv v8, v8, v4\n"
            :: "r"(x + i), "r"(y + i) : "memory");
    }
    asm volatile(
        "vsetivli zero, 16, e32, m4, ta, ma\n"
        "vredsum.vs v3, v8, v0\n"
        "vmv.x.s %0, v3\n"
        : "=r"(res) :: "memory");
    return res;
}

/* Contest vdot.vv (8 elems/op, scalar extract every 8 elems) */
static int32_t dot_vdot8(const int8_t *x, const int8_t *y, int k) {
    int32_t acc = 0;
    for (int i = 0; i < k; i += 8) {
        int32_t part;
        asm volatile(
            "vsetivli zero, 8, e8, m1, ta, ma\n"
            "vle8.v v1, (%0)\n"
            "vle8.v v2, (%1)\n"
            :: "r"(x + i), "r"(y + i) : "memory");
        VDOT_VV(3, 2, 1);
        asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.x.s %0, v3\n" : "=r"(part) :: "memory");
        acc += part;
    }
    return acc;
}

/* Extended vdot.acc.vv (8 elems/op, 4-way unrolled accumulators v3..v6, ZERO vsetvli in loop!) */
static int32_t dot_vdot8_acc(const int8_t *x, const int8_t *y, int k) {
    int32_t r0, r1, r2, r3;
    asm volatile(
        "vsetivli zero, 8, e8, m1, ta, ma\n"
        "vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0\n"
        ::: "memory");
    for (int i = 0; i < k; i += 32) {
        asm volatile(
            "vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+i), "r"(y+i) : "memory");
        VDOT_ACC_VV(3, 2, 1);
        asm volatile("vle8.v v7, (%0)\n vle8.v v8, (%1)\n" :: "r"(x+i+8), "r"(y+i+8) : "memory");
        VDOT_ACC_VV(4, 8, 7);
        asm volatile("vle8.v v9, (%0)\n vle8.v v10, (%1)\n" :: "r"(x+i+16), "r"(y+i+16) : "memory");
        VDOT_ACC_VV(5, 10, 9);
        asm volatile("vle8.v v11, (%0)\n vle8.v v12, (%1)\n" :: "r"(x+i+24), "r"(y+i+24) : "memory");
        VDOT_ACC_VV(6, 12, 11);
    }
    asm volatile(
        "vsetivli zero, 4, e32, m1, ta, ma\n"
        "vmv.x.s %0, v3\n vmv.x.s %1, v4\n vmv.x.s %2, v5\n vmv.x.s %3, v6\n"
        : "=r"(r0), "=r"(r1), "=r"(r2), "=r"(r3) :: "memory");
    return r0 + r1 + r2 + r3;
}

/* Extended vdot16.acc.vv (16 elems/op full-VLEN, 4-way unrolled accumulators v3..v6, ZERO vsetvli in loop!) */
static int32_t dot_vdot16_acc(const int8_t *x, const int8_t *y, int k) {
    int32_t r0, r1, r2, r3;
    asm volatile(
        "vsetivli zero, 16, e8, m1, ta, ma\n"
        "vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0\n"
        ::: "memory");
    for (int i = 0; i < k; i += 64) {
        asm volatile(
            "vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+i), "r"(y+i) : "memory");
        VDOT16_ACC_VV(3, 2, 1);
        asm volatile("vle8.v v7, (%0)\n vle8.v v8, (%1)\n" :: "r"(x+i+16), "r"(y+i+16) : "memory");
        VDOT16_ACC_VV(4, 8, 7);
        asm volatile("vle8.v v9, (%0)\n vle8.v v10, (%1)\n" :: "r"(x+i+32), "r"(y+i+32) : "memory");
        VDOT16_ACC_VV(5, 10, 9);
        asm volatile("vle8.v v11, (%0)\n vle8.v v12, (%1)\n" :: "r"(x+i+48), "r"(y+i+48) : "memory");
        VDOT16_ACC_VV(6, 12, 11);
    }
    asm volatile(
        "vsetivli zero, 4, e32, m1, ta, ma\n"
        "vmv.x.s %0, v3\n vmv.x.s %1, v4\n vmv.x.s %2, v5\n vmv.x.s %3, v6\n"
        : "=r"(r0), "=r"(r1), "=r"(r2), "=r"(r3) :: "memory");
    return r0 + r1 + r2 + r3;
}

#define TIME_FN(TAG, FN) do { \
    /* warmup */ volatile int32_t w = FN(vx, vy, KLEN); (void)w; \
    fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all(); \
    int32_t res = FN(vx, vy, KLEN); \
    fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all(); \
    puts_u("L2_" TAG " res="); puthex8((uint32_t)res); \
    puts_u(" cyc="); putdec(c1 - c0); \
    puts_u(" inst="); putdec(i1 - i0); \
    puts_u(res == ref ? " OK\n" : " MISMATCH!\n"); \
} while (0)

void kmain(void) {
    uint32_t rng = 0x12345678u;
    for (int i = 0; i < KLEN; i++) {
        vx[i] = (int8_t)(xorshift32(&rng) & 0xff);
        vy[i] = (int8_t)(xorshift32(&rng) & 0xff);
    }
    int32_t ref = dot_scalar(vx, vy, KLEN);
    puts_u("=== L2 K=1024 Long Dot Product (Strong RVV vs vdot Family) ===\n");
    TIME_FN("scalar      ", dot_scalar);
    TIME_FN("rvv_naive   ", dot_rvv_naive);
    TIME_FN("rvv_strong  ", dot_rvv_strong_exact);
    TIME_FN("vdot8       ", dot_vdot8);
    TIME_FN("vdot8_acc   ", dot_vdot8_acc);
    TIME_FN("vdot16_acc  ", dot_vdot16_acc);
    puts_u("L2_DONE\n");
}
