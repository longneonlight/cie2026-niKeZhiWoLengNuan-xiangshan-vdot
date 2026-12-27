#include "baremetal.h"
#include "vdot_intrinsics.h"

/* GEMV Memory-Wall Inflection Curve Benchmark (Hot L1D -> L1D Edge -> Cold Beyond-L1D)
 * Sweeps weight matrix footprint from 4 KB (hot L1D) 4/16 KB hot + 64/96/128 KB cold
 *   (256 KB buffer = 128 KB weights + 128 KB eviction scratch) (cold beyond 64KB L1D)
 * comparing 4-row strong RVV vs 4-row vdot16.acc vs 8-row vdot16.acc with exact bit-level check.
 */
#define MAX_W_BYTES (256 * 1024)
#define MAX_K       1024
#define MAX_M       256

static int8_t  W_mat[MAX_W_BYTES] __attribute__((aligned(64)));
static int8_t  X_vec[MAX_K]       __attribute__((aligned(64)));
static int32_t Y_ref[MAX_M]       __attribute__((aligned(64)));
static int32_t Y_out[MAX_M]       __attribute__((aligned(64)));

static void gemv_rvv_4row(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.v.i v0, 0" ::: "memory");
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K, *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K, *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile("vsetivli zero, 16, e32, m4, ta, ma\n vmv.v.i v8, 0\n vmv.v.i v12, 0\n vmv.v.i v16, 0\n vmv.v.i v20, 0\n" ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile(
                "vsetivli zero, 16, e8, m1, ta, ma\n"
                "vle8.v v1, (%0)\n"
                "vle8.v v2, (%1)\n vwmul.vv v24, v1, v2\n"
                "vle8.v v3, (%2)\n vwmul.vv v26, v1, v3\n"
                "vle8.v v4, (%3)\n vwmul.vv v28, v1, v4\n"
                "vle8.v v5, (%4)\n vwmul.vv v30, v1, v5\n"
                "vsetivli zero, 16, e16, m2, ta, ma\n"
                "vwadd.wv v8,  v8,  v24\n vwadd.wv v12, v12, v26\n"
                "vwadd.wv v16, v16, v28\n vwadd.wv v20, v20, v30\n"
                :: "r"(x+k), "r"(r0+k), "r"(r1+k), "r"(r2+k), "r"(r3+k) : "memory");
        }
        asm volatile(
            "vsetivli zero, 16, e32, m4, ta, ma\n"
            "vredsum.vs v2, v8,  v0\n vmv.x.s %0, v2\n"
            "vredsum.vs v3, v12, v0\n vmv.x.s %1, v3\n"
            "vredsum.vs v4, v16, v0\n vmv.x.s %2, v4\n"
            "vredsum.vs v5, v20, v0\n vmv.x.s %3, v5\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
    }
}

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

static void run_point(const char *tag, int M, int K, int cold) {
    const char *knames[3] = { "rvv4 ", "vd4  ", "vd8  " };
    for (int ki = 0; ki < 3; ki++) {
        if (!cold) {
            if (ki == 0) gemv_rvv_4row(W_mat, X_vec, Y_out, M, K);
            else if (ki == 1) gemv_vdot16_4row(W_mat, X_vec, Y_out, M, K);
            else gemv_vdot16_8row(W_mat, X_vec, Y_out, M, K);
        } else {
            /* Evict L1D (64KB) by streaming 128KB from upper scratch area */
            volatile uint8_t sink = 0;
            for (int off = 0; off < 131072; off += 64) sink ^= (uint8_t)W_mat[(MAX_W_BYTES - 131072) + off];
            (void)sink;
        }
        fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all();
        if (ki == 0) gemv_rvv_4row(W_mat, X_vec, Y_ref, M, K);
        else if (ki == 1) gemv_vdot16_4row(W_mat, X_vec, Y_out, M, K);
        else gemv_vdot16_8row(W_mat, X_vec, Y_out, M, K);
        fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all();
        int ok = 1;
        if (ki > 0) for (int m = 0; m < M; m++) if (Y_out[m] != Y_ref[m]) ok = 0;
        puts_u(tag); puts_u(" "); puts_u(knames[ki]);
        puts_u(" cyc="); putdec(c1 - c0);
        puts_u(" inst="); putdec(i1 - i0);
        puts_u(ok ? " OK\n" : " FAIL\n");
    }
}

void kmain(void) {
    puts_u("=== GEMV Memory-Wall Inflection Curve (4KB Hot L1D -> 128KB Cold Beyond-L1D) ===\n");
    uint32_t rng = 0x20261227u;
    for (int i = 0; i < MAX_K; i++) X_vec[i] = (int8_t)((int32_t)(xorshift32(&rng) & 0x7f) - 64);
    /* Fast 8-byte-at-a-time init of 128KB weight matrix (16,384 stores instead of 131,072 byte stores) */
    uint64_t *w64 = (uint64_t *)W_mat;
    for (int i = 0; i < (128 * 1024) / 8; i++) {
        uint64_t v = ((uint64_t)xorshift32(&rng) << 32) | xorshift32(&rng);
        w64[i] = (v & 0x3f3f3f3f3f3f3f3full) ^ 0x1010101010101010ull; /* signed [0, 63] bytes */
    }

    run_point("4KB_HOT_16x256   ", 16,  256,  0);
    run_point("16KB_HOT_32x512  ", 32,  512,  0);
    run_point("64KB_COLD_64x1K  ", 64,  1024, 1);
    run_point("96KB_COLD_96x1K  ", 96,  1024, 1);
    run_point("128KB_COLD_128x1K", 128, 1024, 1);
    puts_u("MEMWALL_DONE\n");
}
