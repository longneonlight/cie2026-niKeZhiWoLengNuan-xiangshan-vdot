#include "baremetal.h"
#include "vdot_intrinsics.h"
#include "stories260k_q8.h"

/* Real 5-Layer W8A8 Transformer Inference (karpathy/llama2.c stories260K.bin)
 * Full Architecture: dim=64, hidden=172(pad176), n_layers=5, n_heads=8, n_kv_heads=4 (GQA 2:1), vocab=512
 * Real FP32 RMSNorm + Real FP32 RoPE + Real Causal GQA Softmax + Real FP32 SwiGLU + W8A8 Per-Row Linear Layers.
 * Compares: 4-row Strong RVV vs 4-row vdot16.acc (same-tiling) vs 8-row vdot16.acc across 2 generated tokens (scalar helper unused).
 */

static inline float hw_sqrtf(float x) {
    float r;
    asm volatile("fsqrt.s %0, %1" : "=f"(r) : "f"(x));
    return r;
}

static inline float fast_fabsf(float x) {
    return x < 0.0f ? -x : x;
}

/* Accurate bare-metal expf (range reduction x = k*ln2 + r, |r| <= ln2/2, 6th-order polynomial) */
static float bm_expf(float x) {
    if (x < -80.0f) return 0.0f;
    if (x >  80.0f) x = 80.0f;
    const float inv_ln2 = 1.4426950408889634f;
    const float ln2_hi  = 0.693145751953125f;
    const float ln2_lo  = 1.4286068203094172e-6f;
    float kf = x * inv_ln2;
    int k = (kf >= 0.0f) ? (int)(kf + 0.5f) : (int)(kf - 0.5f);
    float r = (x - (float)k * ln2_hi) - (float)k * ln2_lo;
    float p = 1.0f + r * (1.0f + r * (0.5f + r * (0.16666667f + r * (0.041666668f + r * (0.0083333338f + r * 0.0013888889f)))));
    union { uint32_t u; float f; } sc;
    sc.u = (uint32_t)(k + 127) << 23;
    return p * sc.f;
}

static void rmsnorm(float *o, const float *x, const float *w, int n) {
    float ss = 0.0f;
    for (int i = 0; i < n; i++) ss += x[i] * x[i];
    ss = ss / (float)n + 1e-5f;
    float inv = 1.0f / hw_sqrtf(ss);
    for (int i = 0; i < n; i++) o[i] = x[i] * inv * w[i];
}

static float quantize_act(int8_t *q, const float *x, int n) {
    float m = 0.0f;
    for (int i = 0; i < n; i++) {
        float a = fast_fabsf(x[i]);
        if (a > m) m = a;
    }
    float sc = (m > 1e-12f) ? (m / 127.0f) : 1.0f;
    float inv = 1.0f / sc;
    for (int i = 0; i < n; i++) {
        float v = x[i] * inv;
        int qi = (v >= 0.0f) ? (int)(v + 0.5f) : (int)(v - 0.5f);
        if (qi > 127) qi = 127;
        if (qi < -127) qi = -127;
        q[i] = (int8_t)qi;
    }
    return sc;
}

static void gemv_q8_scalar(float *y, const int8_t *W, const float *ws, const int8_t *x, float xs, int M, int K) {
    for (int m = 0; m < M; m++) {
        const int8_t *row = W + m * K;
        int32_t acc = 0;
        for (int k = 0; k < K; k++) acc += (int32_t)row[k] * (int32_t)x[k];
        y[m] = (float)acc * ws[m] * xs;
    }
}

static void gemv_q8_rvv4(float *y, const int8_t *W, const float *ws, const int8_t *x, float xs, int M, int K) {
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
        y[m+0] = (float)a0 * ws[m+0] * xs;
        y[m+1] = (float)a1 * ws[m+1] * xs;
        y[m+2] = (float)a2 * ws[m+2] * xs;
        y[m+3] = (float)a3 * ws[m+3] * xs;
    }
}

static void gemv_q8_vdot4(float *y, const int8_t *W, const float *ws, const int8_t *x, float xs, int M, int K) {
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
        y[m+0] = (float)a0 * ws[m+0] * xs;
        y[m+1] = (float)a1 * ws[m+1] * xs;
        y[m+2] = (float)a2 * ws[m+2] * xs;
        y[m+3] = (float)a3 * ws[m+3] * xs;
    }
}

static void gemv_q8_vdot8(float *y, const int8_t *W, const float *ws, const int8_t *x, float xs, int M, int K) {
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
        y[m+0] = (float)a0 * ws[m+0] * xs; y[m+1] = (float)a1 * ws[m+1] * xs;
        y[m+2] = (float)a2 * ws[m+2] * xs; y[m+3] = (float)a3 * ws[m+3] * xs;
        y[m+4] = (float)a4 * ws[m+4] * xs; y[m+5] = (float)a5 * ws[m+5] * xs;
        y[m+6] = (float)a6 * ws[m+6] * xs; y[m+7] = (float)a7 * ws[m+7] * xs;
    }
}

typedef void (*gemv_q8_fn_t)(float *, const int8_t *, const float *, const int8_t *, float, int, int);

/* Runtime activation buffers */
static float  x_buf[S260_DIM]         __attribute__((aligned(64)));
static float  xb_buf[S260_DIM]        __attribute__((aligned(64)));
static float  xb2_buf[S260_DIM]       __attribute__((aligned(64)));
static float  q_buf[S260_DIM]         __attribute__((aligned(64)));
static float  hb_buf[S260_HIDDEN_PAD] __attribute__((aligned(64)));
static float  hb2_buf[S260_HIDDEN_PAD]__attribute__((aligned(64)));
static float  att_buf[S260_MAXPOS]    __attribute__((aligned(64)));
static float  k_cache[S260_NLAYERS * S260_MAXPOS * S260_KVDIM] __attribute__((aligned(64)));
static float  v_cache[S260_NLAYERS * S260_MAXPOS * S260_KVDIM] __attribute__((aligned(64)));
static int8_t act_q[S260_HIDDEN_PAD]  __attribute__((aligned(64)));
static float  logits_ref[S260_VOCAB]  __attribute__((aligned(64)));
static float  logits_out[S260_VOCAB]  __attribute__((aligned(64)));

static int forward_step(gemv_q8_fn_t gemv, int token, int pos, float *logits) {
    const int dim = S260_DIM, hdim = S260_HIDDEN, hpad = S260_HIDDEN_PAD;
    const int kvdim = S260_KVDIM, hs = S260_HEADSIZE;
    const int kv_mul = S260_NHEADS / S260_NKVHEADS;
    const float inv_sqrt_hs = 1.0f / hw_sqrtf((float)hs);

    for (int i = 0; i < dim; i++) x_buf[i] = s260_tok_emb[token * dim + i];

    for (int l = 0; l < S260_NLAYERS; l++) {
        rmsnorm(xb_buf, x_buf, s260_rms_att + l * dim, dim);
        float xs = quantize_act(act_q, xb_buf, dim);
        float *k_dst = k_cache + (l * S260_MAXPOS + pos) * kvdim;
        float *v_dst = v_cache + (l * S260_MAXPOS + pos) * kvdim;

        gemv(q_buf, s260_wq_q + l * dim * dim,   s260_wq_s + l * dim,   act_q, xs, dim,   dim);
        gemv(k_dst, s260_wk_q + l * kvdim * dim, s260_wk_s + l * kvdim, act_q, xs, kvdim, dim);
        gemv(v_dst, s260_wv_q + l * kvdim * dim, s260_wv_s + l * kvdim, act_q, xs, kvdim, dim);

        /* Real FP32 RoPE */
        for (int i = 0; i < dim; i += 2) {
            int hi = (i % hs) >> 1;
            float fcr = s260_rope_cos[pos * (hs >> 1) + hi];
            float fci = s260_rope_sin[pos * (hs >> 1) + hi];
            float q0 = q_buf[i], q1 = q_buf[i + 1];
            q_buf[i]     = q0 * fcr - q1 * fci;
            q_buf[i + 1] = q0 * fci + q1 * fcr;
            if (i < kvdim) {
                float k0 = k_dst[i], k1 = k_dst[i + 1];
                k_dst[i]     = k0 * fcr - k1 * fci;
                k_dst[i + 1] = k0 * fci + k1 * fcr;
            }
        }

        /* Real Causal GQA Multi-Head Attention + FP32 Softmax */
        for (int h = 0; h < S260_NHEADS; h++) {
            float *qh = q_buf + h * hs;
            int kvh = (h / kv_mul) * hs;
            float mx = -1e30f;
            for (int t = 0; t <= pos; t++) {
                float *kh = k_cache + (l * S260_MAXPOS + t) * kvdim + kvh;
                float sc = 0.0f;
                for (int d = 0; d < hs; d++) sc += qh[d] * kh[d];
                sc *= inv_sqrt_hs;
                att_buf[t] = sc;
                if (sc > mx) mx = sc;
            }
            float sum = 0.0f;
            for (int t = 0; t <= pos; t++) {
                att_buf[t] = bm_expf(att_buf[t] - mx);
                sum += att_buf[t];
            }
            float inv_sum = 1.0f / sum;
            for (int t = 0; t <= pos; t++) att_buf[t] *= inv_sum;

            float *out_h = xb_buf + h * hs;
            for (int d = 0; d < hs; d++) out_h[d] = 0.0f;
            for (int t = 0; t <= pos; t++) {
                float a = att_buf[t];
                float *vh = v_cache + (l * S260_MAXPOS + t) * kvdim + kvh;
                for (int d = 0; d < hs; d++) out_h[d] += a * vh[d];
            }
        }

        xs = quantize_act(act_q, xb_buf, dim);
        gemv(xb2_buf, s260_wo_q + l * dim * dim, s260_wo_s + l * dim, act_q, xs, dim, dim);
        for (int i = 0; i < dim; i++) x_buf[i] += xb2_buf[i];

        /* Real FP32 RMSNorm + SwiGLU FFN */
        rmsnorm(xb_buf, x_buf, s260_rms_ffn + l * dim, dim);
        xs = quantize_act(act_q, xb_buf, dim);
        gemv(hb_buf,  s260_w1_q + l * hpad * dim, s260_w1_s + l * hpad, act_q, xs, hpad, dim);
        gemv(hb2_buf, s260_w3_q + l * hpad * dim, s260_w3_s + l * hpad, act_q, xs, hpad, dim);
        for (int i = 0; i < hdim; i++) {
            float v = hb_buf[i];
            float silu = v / (1.0f + bm_expf(-v));
            hb_buf[i] = silu * hb2_buf[i];
        }
        for (int i = hdim; i < hpad; i++) hb_buf[i] = 0.0f;
        xs = quantize_act(act_q, hb_buf, hpad);
        gemv(xb2_buf, s260_w2_q + l * dim * hpad, s260_w2_s + l * dim, act_q, xs, dim, hpad);
        for (int i = 0; i < dim; i++) x_buf[i] += xb2_buf[i];
    }

    rmsnorm(xb_buf, x_buf, s260_rms_final, dim);
    float xs = quantize_act(act_q, xb_buf, dim);
    gemv(logits, s260_wcls_q, s260_wcls_s, act_q, xs, S260_VOCAB, dim);

    int best = 0;
    for (int i = 1; i < S260_VOCAB; i++) if (logits[i] > logits[best]) best = i;
    return best;
}

static void run_generate(const char *name, gemv_q8_fn_t fn, int n_steps, int is_ref, int *ref_toks) {
    int toks[8];
    /* Cold-start real multi-step generation from BOS=1 (matches Python Q8 golden: 403=" Once", 407=" upon") */
    fence_all(); uint64_t c0 = rd_mcycle(), i0 = rd_minstret(); fence_all();
    int cur = 1; /* BOS */
    for (int p = 0; p < n_steps; p++) {
        cur = forward_step(fn, cur, p, is_ref ? logits_ref : logits_out);
        toks[p] = cur;
    }
    fence_all(); uint64_t c1 = rd_mcycle(), i1 = rd_minstret(); fence_all();

    int ok = 1;
    // Note: logits_ref/out are overwritten per step; non-ref checks final-step 512 logits bit-exactness
    if (is_ref) {
        for (int p = 0; p < n_steps; p++) ref_toks[p] = toks[p];
        if (n_steps >= 2 && (toks[0] != 403 || toks[1] != 407)) ok = 0;
    } else {
        for (int p = 0; p < n_steps; p++) if (toks[p] != ref_toks[p]) ok = 0;
        for (int v = 0; v < S260_VOCAB; v++) {
            union { float f; uint32_t u; } a, b;
            a.f = logits_out[v]; b.f = logits_ref[v];
            if (a.u != b.u) ok = 0;
        }
    }

    puts_u(name); puts_u(" cyc="); putdec(c1 - c0);
    puts_u(" inst="); putdec(i1 - i0);
    puts_u(" toks=");
    for (int p = 0; p < n_steps; p++) {
        putdec((uint64_t)toks[p]);
        if (p + 1 < n_steps) puts_u(",");
    }
    puts_u(ok ? (is_ref ? " GOLDEN_TOKENS_OK\n" : " FINAL_LOGITS_BIT_EXACT_OK\n") : " MISMATCH!\n");
}

void kmain(void) {
    /* Enable mstatus.FS (0x6000) in addition to mstatus.VS (0x600) for bare-metal FP32 RMSNorm/RoPE/Softmax/SwiGLU */
    asm volatile("li t0, 0x6000\n csrs mstatus, t0\n" ::: "t0", "memory");
    puts_u("=== Real 5-Layer W8A8 stories260K Transformer (RMSNorm+RoPE+Softmax+SwiGLU, 2 tokens: Once upon) ===\n");
    int ref_toks[8];
    run_generate("S260K_rvv_4row   ", gemv_q8_rvv4,  2, 1, ref_toks);
    run_generate("S260K_vdot16_4row", gemv_q8_vdot4, 2, 0, ref_toks);
    run_generate("S260K_vdot16_8row", gemv_q8_vdot8, 2, 0, ref_toks);
    puts_u("STORIES260K_DONE\n");
}
