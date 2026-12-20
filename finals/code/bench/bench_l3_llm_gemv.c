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

/* Strong exact RVV 1.0 W8A8 GEMV (16 elem/iter, vwmul m1->m2 + vwadd.wv m2->m4 + single vredsum) */
static void gemv_rvv_strong(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    asm volatile("vsetivli zero, 4, e32, m1, ta, ma\n vmv.v.i v0, 0" ::: "memory");
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t res;
        asm volatile("vsetivli zero, 16, e32, m4, ta, ma\n vmv.v.i v8, 0" ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile(
                "vsetivli zero, 16, e8, m1, ta, ma\n"
                "vle8.v v1, (%0)\n"
                "vle8.v v2, (%1)\n"
                "vwmul.vv v4, v1, v2\n"
                "vsetivli zero, 16, e16, m2, ta, ma\n"
                "vwadd.wv v8, v8, v4\n"
                :: "r"(row + k), "r"(x + k) : "memory");
        }
        asm volatile(
            "vsetivli zero, 16, e32, m4, ta, ma\n"
            "vredsum.vs v3, v8, v0\n"
            "vmv.x.s %0, v3\n"
            : "=r"(res) :: "memory");
        y[m] = res;
    }
}

/* Contest vdot.vv GEMV */
static void gemv_vdot8(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k += 8) {
            int32_t part;
            asm volatile(
                "vsetivli zero, 8, e8, m1, ta, ma\n"
                "vle8.v v1, (%1)\n vle8.v v2, (%2)\n"
                ".word 0xFA20A1D7\n"
                "vsetivli zero, 4, e32, m1, ta, ma\n"
                "vmv.x.s %0, v3\n"
                : "=r"(part) : "r"(row + k), "r"(x + k) : "memory");
            acc += part;
        }
        y[m] = acc;
    }
}

/* Extended vdot.acc.vv GEMV (4-row output-stationary tiling: reuses x once across 4 rows! Zero vsetvli in inner loop!) */
static void gemv_vdot8_acc(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K;
        const int8_t *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K;
        const int8_t *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile(
            "vsetivli zero, 8, e8, m1, ta, ma\n"
            "vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0\n"
            ::: "memory");
        for (int k = 0; k < K; k += 8) {
            asm volatile(
                "vle8.v v1, (%0)\n"
                "vle8.v v2, (%1)\n .word 0xE620A1D7\n" /* v3 += dot(v2, v1) */
                "vle8.v v7, (%2)\n .word 0xE670A257\n" /* v4 += dot(v7, v1) */
                "vle8.v v8, (%3)\n .word 0xE680A2D7\n" /* v5 += dot(v8, v1) */
                "vle8.v v9, (%4)\n .word 0xE690A357\n" /* v6 += dot(v9, v1) */
                :: "r"(x+k), "r"(r0+k), "r"(r1+k), "r"(r2+k), "r"(r3+k) : "memory");
        }
        asm volatile(
            "vsetivli zero, 4, e32, m1, ta, ma\n"
            "vmv.x.s %0, v3\n vmv.x.s %1, v4\n vmv.x.s %2, v5\n vmv.x.s %3, v6\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
    }
}

/* Extended vdot16.acc.vv GEMV (4-row output-stationary tiling: reuses 16B x across 4 rows! 16 MACs/op, zero vsetvli!) */
static void gemv_vdot16_acc(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m += 4) {
        const int8_t *r0 = W + (m + 0) * K;
        const int8_t *r1 = W + (m + 1) * K;
        const int8_t *r2 = W + (m + 2) * K;
        const int8_t *r3 = W + (m + 3) * K;
        int32_t a0, a1, a2, a3;
        asm volatile(
            "vsetivli zero, 16, e8, m1, ta, ma\n"
            "vmv.v.i v3, 0\n vmv.v.i v4, 0\n vmv.v.i v5, 0\n vmv.v.i v6, 0\n"
            ::: "memory");
        for (int k = 0; k < K; k += 16) {
            asm volatile(
                "vle8.v v1, (%0)\n"
                "vle8.v v2, (%1)\n .word 0x5A20A1D7\n" /* v3 += dot16(v2, v1) */
                "vle8.v v7, (%2)\n .word 0x5A70A257\n" /* v4 += dot16(v7, v1) */
                "vle8.v v8, (%3)\n .word 0x5A80A2D7\n" /* v5 += dot16(v8, v1) */
                "vle8.v v9, (%4)\n .word 0x5A90A357\n" /* v6 += dot16(v9, v1) */
                :: "r"(x+k), "r"(r0+k), "r"(r1+k), "r"(r2+k), "r"(r3+k) : "memory");
        }
        asm volatile(
            "vsetivli zero, 4, e32, m1, ta, ma\n"
            "vmv.x.s %0, v3\n vmv.x.s %1, v4\n vmv.x.s %2, v5\n vmv.x.s %3, v6\n"
            : "=r"(a0), "=r"(a1), "=r"(a2), "=r"(a3) :: "memory");
        y[m+0] = a0; y[m+1] = a1; y[m+2] = a2; y[m+3] = a3;
    }
}

static int verify_vec(const int32_t *a, const int32_t *b, int n) {
    for (int i = 0; i < n; i++) if (a[i] != b[i]) return 0;
    return 1;
}

#define BENCH_KERNEL(PREFIX, FN, W, X, Y, REF, M, K) do { \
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


    puts_u("=== L3 Edge-LLM W8A8 Linear GEMV (32x256 = 8192 MACs) ===\n");
    BENCH_KERNEL("GEMV_scalar    ", gemv_scalar,     W_mat, X_vec, Y_ref, Y_ref, GM, GK);
    BENCH_KERNEL("GEMV_rvv_strong", gemv_rvv_strong, W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_KERNEL("GEMV_vdot8     ", gemv_vdot8,      W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_KERNEL("GEMV_vdot8_acc ", gemv_vdot8_acc,  W_mat, X_vec, Y_out, Y_ref, GM, GK);
    BENCH_KERNEL("GEMV_vdot16_acc", gemv_vdot16_acc, W_mat, X_vec, Y_out, Y_ref, GM, GK);

    puts_u("=== L3 Edge-LLM Self-Attention Q*K^T (T=32, D=128 = 4096 MACs) ===\n");
    BENCH_KERNEL("ATTN_scalar    ", gemv_scalar,     K_cache, Q_vec, S_ref, S_ref, AT, AD);
    BENCH_KERNEL("ATTN_rvv_strong", gemv_rvv_strong, K_cache, Q_vec, S_out, S_ref, AT, AD);
    BENCH_KERNEL("ATTN_vdot8     ", gemv_vdot8,      K_cache, Q_vec, S_out, S_ref, AT, AD);
    BENCH_KERNEL("ATTN_vdot8_acc ", gemv_vdot8_acc,  K_cache, Q_vec, S_out, S_ref, AT, AD);
    BENCH_KERNEL("ATTN_vdot16_acc", gemv_vdot16_acc, K_cache, Q_vec, S_out, S_ref, AT, AD);
    puts_u("L3_DONE\n");
}
