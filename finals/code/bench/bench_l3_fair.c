#include "baremetal.h"
#include "vdot_intrinsics.h"

#define GM 32
#define GK 256
#define AT 32
#define AD 128

static int8_t W_mat[GM * GK] __attribute__((aligned(64)));
static int8_t X_vec[GK]      __attribute__((aligned(64)));
static int32_t Y_ref[GM]     __attribute__((aligned(64)));
static int32_t Y_out[GM]     __attribute__((aligned(64)));

static int8_t K_cache[AT * AD] __attribute__((aligned(64)));
static int8_t Q_vec[AD]        __attribute__((aligned(64)));
static int32_t S_ref[AT]       __attribute__((aligned(64)));
static int32_t S_out[AT]       __attribute__((aligned(64)));

static void gemv_scalar(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k++) acc += (int32_t)row[k] * (int32_t)x[k];
        y[m] = acc;
    }
}

/* FAIR 4-row output-stationary Strong RVV 1.0 baseline:
 * Reuses X_vec across 4 rows (identical tiling to vdot8_acc / vdot16_acc!)
 * Uses 4 m4 int32 accumulators (v8, v12, v16, v20) and amortizes vsetivli across 4 rows!
 */
static void gemv_rvv_strong_4row(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.v.i v0, 0" ::: "memory");
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K;
        const int8_t *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K;
        const int8_t *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile(
            "vsetivli zero, 16, e32, m4, ta, ma\n"
            "vmv.v.i v8, 0\n vmv.v.i v12, 0\n vmv.v.i v16, 0\n vmv.v.i v20, 0\n"
            ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile(
                "vsetivli zero, 16, e8, m1, ta, ma\n"
                "vle8.v v1, (%0)\n"
                "vle8.v v2, (%1)\n vwmul.vv v24, v1, v2\n"
                "vle8.v v3, (%2)\n vwmul.vv v26, v1, v3\n"
                "vle8.v v4, (%3)\n vwmul.vv v28, v1, v4\n"
                "vle8.v v5, (%4)\n vwmul.vv v30, v1, v5\n"
                "vsetivli zero, 16, e16, m2, ta, ma\n"
                "vwadd.wv v8,  v8,  v24\n"
                "vwadd.wv v12, v12, v26\n"
                "vwadd.wv v16, v16, v28\n"
                "vwadd.wv v20, v20, v30\n"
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

/* Contest vdot.vv (using vdot_intrinsics.h macro!) */
static void gemv_vdot8(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k += 8) {
            int32_t part;
            asm volatile("vsetivli zero, 8, e8, m1, ta, ma\n vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(row+k), "r"(x+k) : "memory");
            VDOT_VV(3, 2, 1);
            asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.x.s %0, v3\n" : "=r"(part) :: "memory");
            acc += part;
        }
        y[m] = acc;
    }
}

/* Extended vdot.acc.vv (4-row output-stationary tiling, using vdot_intrinsics.h macros!) */
static void gemv_vdot8_acc(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K, *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K, *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile("vsetivli zero, 8, e8, m1, ta, ma\n vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0\n" ::: "memory");
        for (int k = 0; k < K; k += 8) {
            asm volatile("vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+k), "r"(r0+k) : "memory");
            VDOT_ACC_VV(3, 2, 1);
            asm volatile("vle8.v v7, (%0)\n" :: "r"(r1+k) : "memory");
            VDOT_ACC_VV(4, 7, 1);
            asm volatile("vle8.v v8, (%0)\n" :: "r"(r2+k) : "memory");
            VDOT_ACC_VV(5, 8, 1);
            asm volatile("vle8.v v9, (%0)\n" :: "r"(r3+k) : "memory");
            VDOT_ACC_VV(6, 9, 1);
        }
        asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.x.s %0, v3\n vmv.x.s %1, v4\n vmv.x.s %2, v5\n vmv.x.s %3, v6\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
    }
}

/* Extended vdot16.acc.vv (4-row output-stationary tiling, using vdot_intrinsics.h macros!) */
static void gemv_vdot16_acc(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K, *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K, *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile("vsetivli zero, 16, e8, m1, ta, ma\n vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0\n" ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile("vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+k), "r"(r0+k) : "memory");
            VDOT16_ACC_VV(3, 2, 1);
            asm volatile("vle8.v v7, (%0)\n" :: "r"(r1+k) : "memory");
            VDOT16_ACC_VV(4, 7, 1);
            asm volatile("vle8.v v8, (%0)\n" :: "r"(r2+k) : "memory");
            VDOT16_ACC_VV(5, 8, 1);
            asm volatile("vle8.v v9, (%0)\n" :: "r"(r3+k) : "memory");
            VDOT16_ACC_VV(6, 9, 1);
        }
        asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.x.s %0, v3\n vmv.x.s %1, v4\n vmv.x.s %2, v5\n vmv.x.s %3, v6\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
    }
}

static int verify_vec(const int32_t *a, const int32_t *b, int n) {
    for (int i = 0; i < n; i++) if (a[i] != b[i]) return 0;
    return 1;
}

/* Unified warmup BEFORE timing so EVERY kernel runs on warm L1/L2 cache! */
#define BENCH_WARM(PREFIX, FN, W, X, Y, REF, M, K) do { \
    FN(W, X, Y, M, K); \
    fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all(); \
    FN(W, X, Y, M, K); \
    fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all(); \
    puts_u(PREFIX " cyc="); putdec(c1 - c0); \
    puts_u(" inst="); putdec(i1 - i0); \
    puts_u(verify_vec(Y, REF, M) ? " OK\n" : " MISMATCH!\n"); \
} while (0)

void kmain(void) {
    uint32_t rng = 0xCAFEBABEu;
    for (int i = 0; i < GM * GK; i++) W_mat[i] = (int8_t)(xorshift32(&rng) & 0xff);
    for (int i = 0; i < GK; i++)      X_vec[i] = (int8_t)(xorshift32(&rng) & 0xff);
    for (int i = 0; i < AT * AD; i++) K_cache[i] = (int8_t)(xorshift32(&rng) & 0xff);
    for (int i = 0; i < AD; i++)      Q_vec[i] = (int8_t)(xorshift32(&rng) & 0xff);

    /* Compute reference once (also warms W_mat/X_vec) */
    gemv_rvv_strong_4row(W_mat, X_vec, Y_ref, GM, GK);
    gemv_rvv_strong_4row(K_cache, Q_vec, S_ref, AT, AD);

    puts_u("=== L3 FAIR (Warm Cache + 4-Row Tiled Strong RVV) GEMV 32x256 ===\n");
    BENCH_WARM("GEMV_rvv_4row  ", gemv_rvv_strong_4row, W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot8     ", gemv_vdot8,           W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot8_acc ", gemv_vdot8_acc,       W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot16_acc", gemv_vdot16_acc,      W_mat, X_vec, Y_out, Y_ref, GM, GK);

    puts_u("=== L3 FAIR (Warm Cache + 4-Row Tiled Strong RVV) ATTN 32x128 ===\n");
    BENCH_WARM("ATTN_rvv_4row  ", gemv_rvv_strong_4row, K_cache, Q_vec, S_out, S_ref, AT, AD);
    BENCH_WARM("ATTN_vdot8     ", gemv_vdot8,           K_cache, Q_vec, S_out, S_ref, AT, AD);
    BENCH_WARM("ATTN_vdot8_acc ", gemv_vdot8_acc,       K_cache, Q_vec, S_out, S_ref, AT, AD);
    BENCH_WARM("ATTN_vdot16_acc", gemv_vdot16_acc,      K_cache, Q_vec, S_out, S_ref, AT, AD);
    puts_u("L3_FAIR_DONE\n");
}
