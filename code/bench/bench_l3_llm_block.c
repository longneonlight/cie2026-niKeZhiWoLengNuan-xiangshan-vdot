#include "baremetal.h"
#include "vdot_intrinsics.h"

/* W8A8 Integer Proxy Micro-Layer (llama2.c micro-layer; uses linear shift/clamp attention proxy, piecewise-linear FFN gate proxy,
 * fixed last-row KV write (rows 0..14 random), omitting float Softmax/RMSNorm/RoPE/causal mask)
 * Dimensions: D=32, n_heads=2, head_dim=16, seq_len=16, ffn_dim=64, vocab=16
 * Total MACs: 3072 (QKV) + 512 (QK^T) + 512 (weighted V) + 1024 (Wo) + 6144 (FFN) + 512 (LM Head) = 11,776 MACs.
 * Includes strict same-tiling 4-row vdot16.acc alongside 4-row strong RVV and 8-row vdot16.acc ablation.
 */
#define DIM     32
#define NHEAD   2
#define HDIM    16
#define SEQLEN  16
#define FFN     64
#define VOCAB   16

static int8_t X_in[DIM]             __attribute__((aligned(64)));
static int8_t W_q[DIM * DIM]        __attribute__((aligned(64)));
static int8_t W_k[DIM * DIM]        __attribute__((aligned(64)));
static int8_t W_v[DIM * DIM]        __attribute__((aligned(64)));
static int8_t W_o[DIM * DIM]        __attribute__((aligned(64)));
static int8_t W_gate[FFN * DIM]     __attribute__((aligned(64)));
static int8_t W_up[FFN * DIM]       __attribute__((aligned(64)));
static int8_t W_down[DIM * FFN]     __attribute__((aligned(64)));
static int8_t W_lm[VOCAB * DIM]     __attribute__((aligned(64)));
static int8_t K_cache[SEQLEN * DIM] __attribute__((aligned(64)));
static int8_t V_cache[SEQLEN * DIM] __attribute__((aligned(64)));
static int8_t k_head[SEQLEN * HDIM] __attribute__((aligned(64)));

static int32_t tmp32_a[FFN]    __attribute__((aligned(64)));
static int32_t tmp32_b[FFN]    __attribute__((aligned(64)));
static int32_t scores[SEQLEN]  __attribute__((aligned(64)));
static int8_t  q_buf[DIM]      __attribute__((aligned(64)));
static int8_t  k_buf[DIM]      __attribute__((aligned(64)));
static int8_t  v_buf[DIM]      __attribute__((aligned(64)));
static int8_t  att_out[DIM]    __attribute__((aligned(64)));
static int8_t  h_buf[DIM]      __attribute__((aligned(64)));
static int8_t  ffn_buf[FFN]    __attribute__((aligned(64)));

static int32_t logits_ref[VOCAB] __attribute__((aligned(64)));
static int32_t logits_out[VOCAB] __attribute__((aligned(64)));

static inline int8_t requant_s8(int32_t v, int shift) {
    int32_t q = v >> shift;
    if (q > 127) q = 127;
    if (q < -128) q = -128;
    return (int8_t)q;
}

static void gemv_scalar(const int8_t *W, const int8_t *x, int32_t *y, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k++) acc += (int32_t)row[k] * (int32_t)x[k];
        y[m] = acc;
    }
}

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

typedef void (*gemv_fn_t)(const int8_t *, const int8_t *, int32_t *, int, int);

static int run_proxy_micro_layer(gemv_fn_t gemv, int32_t *logits) {
    gemv(W_q, X_in, tmp32_a, DIM, DIM); for (int i = 0; i < DIM; i++) q_buf[i] = requant_s8(tmp32_a[i], 7);
    gemv(W_k, X_in, tmp32_a, DIM, DIM); for (int i = 0; i < DIM; i++) k_buf[i] = requant_s8(tmp32_a[i], 7);
    gemv(W_v, X_in, tmp32_a, DIM, DIM); for (int i = 0; i < DIM; i++) v_buf[i] = requant_s8(tmp32_a[i], 7);

    for (int i = 0; i < DIM; i++) {
        K_cache[(SEQLEN - 1) * DIM + i] = k_buf[i];
        V_cache[(SEQLEN - 1) * DIM + i] = v_buf[i];
    }

    for (int h = 0; h < NHEAD; h++) {
        for (int t = 0; t < SEQLEN; t++)
            for (int d = 0; d < HDIM; d++) k_head[t * HDIM + d] = K_cache[t * DIM + h * HDIM + d];
        gemv(k_head, q_buf + h * HDIM, scores, SEQLEN, HDIM);

        for (int t = 0; t < SEQLEN; t++) {
            int32_t s = (scores[t] >> 6) + 32;
            if (s < 1) s = 1;
            if (s > 127) s = 127;
            scores[t] = s;
        }
        for (int d = 0; d < HDIM; d++) {
            int32_t acc = 0;
            for (int t = 0; t < SEQLEN; t++) acc += scores[t] * (int32_t)V_cache[t * DIM + h * HDIM + d];
            att_out[h * HDIM + d] = requant_s8(acc, 9);
        }
    }

    gemv(W_o, att_out, tmp32_a, DIM, DIM);
    for (int i = 0; i < DIM; i++) h_buf[i] = requant_s8((int32_t)X_in[i] + (tmp32_a[i] >> 7), 0);

    gemv(W_gate, h_buf, tmp32_a, FFN, DIM);
    gemv(W_up,   h_buf, tmp32_b, FFN, DIM);
    for (int i = 0; i < FFN; i++) {
        int32_t g = tmp32_a[i] >> 7;
        int32_t gate_lin = (g > 0) ? g : (g >> 2);
        ffn_buf[i] = requant_s8((gate_lin * (tmp32_b[i] >> 7)) >> 6, 0);
    }
    gemv(W_down, ffn_buf, tmp32_a, DIM, FFN);
    for (int i = 0; i < DIM; i++) h_buf[i] = requant_s8((int32_t)h_buf[i] + (tmp32_a[i] >> 7), 0);

    gemv(W_lm, h_buf, logits, VOCAB, DIM);
    int best_id = 0;
    for (int v = 1; v < VOCAB; v++) if (logits[v] > logits[best_id]) best_id = v;
    return best_id;
}

static void fill_s8(int8_t *p, int n, uint32_t *rng) {
    for (int i = 0; i < n; i++) p[i] = (int8_t)((int32_t)(xorshift32(rng) & 0x7f) - 64);
}

void kmain(void) {
    puts_u("=== L3 W8A8 Integer Proxy Micro-Layer (D=32, H=2, FFN=64, V=16, 11,776 MACs) ===\n");
    uint32_t rng = 0x20261115u;
    fill_s8(X_in, DIM, &rng);
    fill_s8(W_q, DIM*DIM, &rng); fill_s8(W_k, DIM*DIM, &rng);
    fill_s8(W_v, DIM*DIM, &rng); fill_s8(W_o, DIM*DIM, &rng);
    fill_s8(W_gate, FFN*DIM, &rng); fill_s8(W_up, FFN*DIM, &rng); fill_s8(W_down, DIM*FFN, &rng);
    fill_s8(W_lm, VOCAB*DIM, &rng);
    fill_s8(K_cache, SEQLEN*DIM, &rng); fill_s8(V_cache, SEQLEN*DIM, &rng);

    int ref_tok = run_proxy_micro_layer(gemv_scalar, logits_ref);

    const char *names[4] = { "LLM_layer_scalar     ", "LLM_layer_rvv_4row   ", "LLM_layer_vdot16_4row", "LLM_layer_vdot16_8row" };
    gemv_fn_t   fns[4]   = { gemv_scalar, gemv_rvv_4row, gemv_vdot16_4row, gemv_vdot16_8row };
    for (int k = 0; k < 4; k++) {
        (void)run_proxy_micro_layer(fns[k], logits_out); /* warmup */
        fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all();
        int tok = run_proxy_micro_layer(fns[k], logits_out);
        fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all();
        int ok = (tok == ref_tok);
        for (int v = 0; v < VOCAB; v++) if (logits_out[v] != logits_ref[v]) ok = 0;
        puts_u(names[k]); puts_u(" cyc="); putdec(c1 - c0);
        puts_u(" inst="); putdec(i1 - i0);
        puts_u(" tok="); putdec((uint64_t)tok);
        puts_u(" top0="); puthex8((uint32_t)logits_out[tok]);
        puts_u(ok ? " OK\n" : " MISMATCH!\n");
    }
    puts_u("LLM_LAYER_DONE\n");
}
