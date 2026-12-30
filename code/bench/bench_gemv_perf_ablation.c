#include "baremetal.h"
#include "vdot_intrinsics.h"

/* Isolated 128KB Cold-Weight GEMV Hardware [PERF] Counter Ablation (4-row vs 8-row vdot16.acc).
 *
 * Build & run three modes sequentially on XiangShan emu (--no-diff) and diff [PERF] counters
 * against ABLATION_MODE=0 (empty init + L1D eviction baseline):
 *   -DABLATION_MODE=0 : warm L2 + 128KB L1D eviction only (baseline)
 *   -DABLATION_MODE=1 : baseline + 128x1024 4-row vdot16.acc (vd4)
 *   -DABLATION_MODE=2 : baseline + 128x1024 8-row vdot16.acc (vd8)
 */
#define MAX_K 1024
#define MAX_M 128

/* Fixed 64KB-aligned buffers ensure identical cache-set and bank alignment across all 3 modes. */
static int8_t  *const W_mat = (int8_t  *)0x80040000UL;
static int8_t  *const X_vec = (int8_t  *)0x80080000UL;
static int32_t *const Y_out = (int32_t *)0x80081000UL;

#ifndef ABLATION_MODE
#define ABLATION_MODE 0
#endif

__attribute__((noinline))
static void gemv_vdot16_4row(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K, *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K, *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vmv.v.i v10, 0\n vmv.v.i v11, 0\n vmv.v.i v12, 0\n vmv.v.i v13, 0\n" ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile("vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+k), "r"(r0+k) : "memory"); VDOT16_ACC_VV(10, 2, 1);
            asm volatile("vle8.v v3, (%0)\n" :: "r"(r1+k) : "memory"); VDOT16_ACC_VV(11, 3, 1);
            asm volatile("vle8.v v4, (%0)\n" :: "r"(r2+k) : "memory"); VDOT16_ACC_VV(12, 4, 1);
            asm volatile("vle8.v v5, (%0)\n" :: "r"(r3+k) : "memory"); VDOT16_ACC_VV(13, 5, 1);
        }
        asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.x.s %0, v10\n vmv.x.s %1, v11\n vmv.x.s %2, v12\n vmv.x.s %3, v13\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
    }
}

__attribute__((noinline))
static void gemv_vdot16_8row(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m += 8) {
        const int8_t *r0 = W + (m + 0) * K, *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K, *r3 = W + (m + 3) * K;
        const int8_t *r4 = W + (m + 4) * K, *r5 = W + (m + 5) * K;
        const int8_t *r6 = W + (m + 6) * K, *r7 = W + (m + 7) * K;
        int32_t a0, a1, a2, a3, a4, a5, a6, a7;
        asm volatile(
            "vsetivli zero, 16, e8, m1, ta, ma\n"
            "vmv.v.i v10, 0\n vmv.v.i v11, 0\n vmv.v.i v12, 0\n vmv.v.i v13, 0\n"
            "vmv.v.i v14, 0\n vmv.v.i v15, 0\n vmv.v.i v16, 0\n vmv.v.i v17, 0\n"
            ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile("vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+k), "r"(r0+k) : "memory"); VDOT16_ACC_VV(10, 2, 1);
            asm volatile("vle8.v v3, (%0)\n" :: "r"(r1+k) : "memory"); VDOT16_ACC_VV(11, 3, 1);
            asm volatile("vle8.v v4, (%0)\n" :: "r"(r2+k) : "memory"); VDOT16_ACC_VV(12, 4, 1);
            asm volatile("vle8.v v5, (%0)\n" :: "r"(r3+k) : "memory"); VDOT16_ACC_VV(13, 5, 1);
            asm volatile("vle8.v v6, (%0)\n" :: "r"(r4+k) : "memory"); VDOT16_ACC_VV(14, 6, 1);
            asm volatile("vle8.v v7, (%0)\n" :: "r"(r5+k) : "memory"); VDOT16_ACC_VV(15, 7, 1);
            asm volatile("vle8.v v8, (%0)\n" :: "r"(r6+k) : "memory"); VDOT16_ACC_VV(16, 8, 1);
            asm volatile("vle8.v v9, (%0)\n" :: "r"(r7+k) : "memory"); VDOT16_ACC_VV(17, 9, 1);
        }
        asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.x.s %0, v10\n vmv.x.s %1, v11\n vmv.x.s %2, v12\n vmv.x.s %3, v13\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        asm volatile("vmv.x.s %0, v14\n vmv.x.s %1, v15\n vmv.x.s %2, v16\n vmv.x.s %3, v17\n"
            : "=r"(a4), "=r"(a5), "=r"(a6), "=r"(a7) :: "memory");
        y[m+0]=a0; y[m+1]=a1; y[m+2]=a2; y[m+3]=a3; y[m+4]=a4; y[m+5]=a5; y[m+6]=a6; y[m+7]=a7;
    }
}

void kmain(void) {
    /* Touch 1 byte per 64B cache line to warm L2, then stream upper 128KB to evict 64KB L1D. */
    volatile uint8_t sink = 0;
    for (int off = 0; off < MAX_K; off += 64) { X_vec[off] = (int8_t)((off >> 6) + 1); }
    for (int off = 0; off < 131072; off += 64) { W_mat[off] = (int8_t)((((off >> 6) * 7 + 3) & 63) - 32); }
    for (int off = 0; off < 131072; off += 64) { sink ^= (uint8_t)W_mat[131072 + off]; }
    (void)sink;

    fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all();
#if ABLATION_MODE == 1
    gemv_vdot16_4row(W_mat, X_vec, Y_out, MAX_M, MAX_K);
#elif ABLATION_MODE == 2
    gemv_vdot16_8row(W_mat, X_vec, Y_out, MAX_M, MAX_K);
#endif
    fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all();

    uint32_t cksum = 0;
    for (int m = 0; m < MAX_M; m++) cksum = cksum * 131u + (uint32_t)Y_out[m];
    puts_u("ABLATION_MODE="); putdec(ABLATION_MODE);
    puts_u(" cyc="); putdec(c1 - c0);
    puts_u(" inst="); putdec(i1 - i0);
    puts_u(" cksum=0x"); puthex8(cksum);
    puts_u("\n");
}
