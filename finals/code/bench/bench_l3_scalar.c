#include "baremetal.h"
#include "vdot_intrinsics.h"

#define GM 32
#define GK 256
#define AT 32
#define AD 128

static int8_t W_mat[GM * GK] __attribute__((aligned(64)));
static int8_t X_vec[GK]      __attribute__((aligned(64)));
static int32_t Y_out[GM]     __attribute__((aligned(64)));
static int8_t K_cache[AT * AD] __attribute__((aligned(64)));
static int8_t Q_vec[AD]        __attribute__((aligned(64)));
static int32_t S_out[AT]       __attribute__((aligned(64)));

static void gemv_scalar(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k++) acc += (int32_t)row[k] * (int32_t)x[k];
        y[m] = acc;
    }
}

void kmain(void) {
    uint32_t rng = 0xCAFEBABEu;
    for (int i = 0; i < GM * GK; i++) W_mat[i] = (int8_t)(xorshift32(&rng) & 0xff);
    for (int i = 0; i < GK; i++)      X_vec[i] = (int8_t)(xorshift32(&rng) & 0xff);
    for (int i = 0; i < AT * AD; i++) K_cache[i] = (int8_t)(xorshift32(&rng) & 0xff);
    for (int i = 0; i < AD; i++)      Q_vec[i] = (int8_t)(xorshift32(&rng) & 0xff);

    puts_u("=== L3 Scalar Baseline (emu-finals-v5) ===\n");
    fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all();
    gemv_scalar(W_mat, X_vec, Y_out, GM, GK);
    fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all();
    uint32_t ck1 = 0; for (int i = 0; i < GM; i++) ck1 ^= (uint32_t)Y_out[i];
    puts_u("GEMV_scalar     cyc="); putdec(c1 - c0); puts_u(" inst="); putdec(i1 - i0); puts_u(" ck="); puthex8(ck1); puts_u("\n");

    fence_all(); c0 = rd_mcycle(); i0 = rd_minstret(); fence_all();
    gemv_scalar(K_cache, Q_vec, S_out, AT, AD);
    fence_all(); c1 = rd_mcycle(); i1 = rd_minstret(); fence_all();
    uint32_t ck2 = 0; for (int i = 0; i < AT; i++) ck2 ^= (uint32_t)S_out[i];
    puts_u("ATTN_scalar     cyc="); putdec(c1 - c0); puts_u(" inst="); putdec(i1 - i0); puts_u(" ck="); puthex8(ck2); puts_u("\n");
    puts_u("L3_SCALAR_DONE\n");
}
