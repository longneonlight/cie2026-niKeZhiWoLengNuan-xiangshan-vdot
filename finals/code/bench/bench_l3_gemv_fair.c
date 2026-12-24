#include "baremetal.h"
#include "vdot_intrinsics.h"

#define GM 32
#define GK 256

static int8_t W_mat[GM * GK] __attribute__((aligned(64)));
static int8_t X_vec[GK]      __attribute__((aligned(64)));
static int32_t Y_ref[GM]     __attribute__((aligned(64)));
static int32_t Y_out[GM]     __attribute__((aligned(64)));

static void gemv_scalar(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k++) acc += (int32_t)row[k] * (int32_t)x[k];
        y[m] = acc;
    }
}

/* FAIR 4-row output-stationary Strong RVV 1.0 baseline (vwmul + vwadd.wv):
 * Reuses X_vec across 4 rows (identical tiling to vdot8_acc / vdot16_acc!)
 * Uses 4 m4 int32 accumulators (v8, v12, v16, v20) and amortizes vsetivli across 4 rows.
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

/* Fixed e16,m2 4-row Strong RVV 1.0 baseline (ZERO vsetvli in inner loop!):
 * Loads x & 4 weight rows via vle8.v (EEW=8, EMUL=1), sign-extends x once via vsext.vf2 -> v2(m2),
 * sign-extends each weight row -> v24/v26/v28/v30(m2), and accumulates with vwmacc.vv into v8/v12/v16/v20(m4).
 */
static void gemv_rvv_4row_e16m2(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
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
            "vsetivli zero, 16, e16, m2, ta, ma\n"
            ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile(
                "vle8.v v1, (%0)\n vsext.vf2 v2, v1\n"
                "vle8.v v4, (%1)\n vsext.vf2 v24, v4\n vwmacc.vv v8,  v2, v24\n"
                "vle8.v v5, (%2)\n vsext.vf2 v26, v5\n vwmacc.vv v12, v2, v26\n"
                "vle8.v v6, (%3)\n vsext.vf2 v28, v6\n vwmacc.vv v16, v2, v28\n"
                "vle8.v v7, (%4)\n vsext.vf2 v30, v7\n vwmacc.vv v20, v2, v30\n"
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

/* Contest vdot.vv (using vdot_intrinsics.h macro) */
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

/* Extended vdot.acc.vv (4-row output-stationary tiling) */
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

/* Extended vdot16.acc.vv (4-row output-stationary tiling) */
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

/* 8-row output-stationary tiling ablation for vdot16.acc.vv:
 * 8 independent accumulators (v10..v17) fully cover the 7-cycle RAW latency
 * (theoretical RAW ceiling rises from 9.14 to 16.0 MAC/cycle) and amortize X_vec load over 8 rows.
 */
static void gemv_vdot16_acc_8row(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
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
            asm volatile("vle8.v v1, (%0)\n vle8.v v2, (%1)\n" :: "r"(x+k), "r"(r0+k) : "memory");
            VDOT16_ACC_VV(10, 2, 1);
            asm volatile("vle8.v v3, (%0)\n" :: "r"(r1+k) : "memory");
            VDOT16_ACC_VV(11, 3, 1);
            asm volatile("vle8.v v4, (%0)\n" :: "r"(r2+k) : "memory");
            VDOT16_ACC_VV(12, 4, 1);
            asm volatile("vle8.v v5, (%0)\n" :: "r"(r3+k) : "memory");
            VDOT16_ACC_VV(13, 5, 1);
            asm volatile("vle8.v v6, (%0)\n" :: "r"(r4+k) : "memory");
            VDOT16_ACC_VV(14, 6, 1);
            asm volatile("vle8.v v7, (%0)\n" :: "r"(r5+k) : "memory");
            VDOT16_ACC_VV(15, 7, 1);
            asm volatile("vle8.v v8, (%0)\n" :: "r"(r6+k) : "memory");
            VDOT16_ACC_VV(16, 8, 1);
            asm volatile("vle8.v v9, (%0)\n" :: "r"(r7+k) : "memory");
            VDOT16_ACC_VV(17, 9, 1);
        }
        asm volatile(
            "vsetivli zero, 4, e32, m1, ta, ma\n"
            "vmv.x.s %0, v10\n vmv.x.s %1, v11\n vmv.x.s %2, v12\n vmv.x.s %3, v13\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        asm volatile(
            "vmv.x.s %0, v14\n vmv.x.s %1, v15\n vmv.x.s %2, v16\n vmv.x.s %3, v17\n"
            : "=r"(a4), "=r"(a5), "=r"(a6), "=r"(a7) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
        y[m+4] = a4; y[m+5] = a5; y[m+6] = a6; y[m+7] = a7;
    }
}

static int verify_vec(const int32_t *a, const int32_t *b, int n) {
    for (int i = 0; i < n; i++) if (a[i] != b[i]) return 0;
    return 1;
}

/* Unified warmup BEFORE timing so EVERY kernel (including scalar!) runs on warm L1/L2 cache
 * and is verified element-by-element against independent scalar reference Y_ref. */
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

    /* Independent scalar reference (never self-checked against RVV!) */
    gemv_scalar(W_mat, X_vec, Y_ref, GM, GK);

    puts_u("=== L3 UNIFIED FAIR (Warm Cache + Scalar Ref + 4/8-Row Tiling) GEMV 32x256 ===\n");
    BENCH_WARM("GEMV_scalar         ", gemv_scalar,          W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_rvv_4row       ", gemv_rvv_strong_4row, W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_rvv_4row_e16m2 ", gemv_rvv_4row_e16m2,  W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot8          ", gemv_vdot8,           W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot8_acc      ", gemv_vdot8_acc,       W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot16_acc     ", gemv_vdot16_acc,      W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_WARM("GEMV_vdot16_acc_8row", gemv_vdot16_acc_8row, W_mat, X_vec, Y_out, Y_ref, GM, GK);
    puts_u("L3_GEMV_FAIR_DONE\n");
}
