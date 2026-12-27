#!/usr/bin/env python3
"""
Convert karpathy/llama2.c stories260K.bin (FP32) into a bare-metal C header
with per-row symmetric INT8 quantized weights (padded hidden_dim 172 -> 176 with exact zeros),
FP32 RMSNorm weights, precomputed RoPE cos/sin tables, and prints 6 Python reference tokens to stdout (source: karpathy/tinyllamas, llama2.c format).
"""
import argparse, struct, math, sys, os

_ap = argparse.ArgumentParser(description="Quantize karpathy/llama2.c stories260K.bin to bare-metal W8A8 C header.")
_ap.add_argument("--bin", default=os.environ.get("STORIES260K_BIN", "stories260K.bin"), help="Path to stories260K.bin")
_ap.add_argument("--tok", default=os.environ.get("STORIES260K_TOK", "tok512.bin"), help="Path to tok512.bin")
_ap.add_argument("--out", default=os.environ.get("STORIES260K_OUT", "/tmp/stories260k_q8.h"), help="Output C header path")
_args = _ap.parse_args()
BIN_PATH = _args.bin
TOK_PATH = _args.tok
OUT_H    = _args.out

data = open(BIN_PATH, "rb").read()
dim, hidden_dim, n_layers, n_heads, n_kv_heads, vocab_raw, seq_len = struct.unpack_from("7i", data, 0)
shared_weights = vocab_raw > 0
vocab_size = abs(vocab_raw)
kv_dim = (dim * n_kv_heads) // n_heads
head_size = dim // n_heads
hidden_pad = 176  # 172 padded to multiple of 16 (and 8) with exact zeros

print(f"stories260K: dim={dim}, hidden={hidden_dim}(pad={hidden_pad}), layers={n_layers}, heads={n_heads}/{n_kv_heads}, vocab={vocab_size}, shared={shared_weights}")

off = 28
def read_f32(n):
    global off
    arr = list(struct.unpack_from(f"{n}f", data, off))
    off += 4 * n
    return arr

token_emb  = read_f32(vocab_size * dim)
rms_att    = read_f32(n_layers * dim)
wq         = read_f32(n_layers * dim * dim)
wk         = read_f32(n_layers * kv_dim * dim)
wv         = read_f32(n_layers * kv_dim * dim)
wo         = read_f32(n_layers * dim * dim)
rms_ffn    = read_f32(n_layers * dim)
w1         = read_f32(n_layers * hidden_dim * dim)
w2         = read_f32(n_layers * dim * hidden_dim)
w3         = read_f32(n_layers * hidden_dim * dim)
rms_final  = read_f32(dim)
# skip freq_cis if present
print(f"Read {off} / {len(data)} bytes")

def quant_mat(flat, rows, cols, pad_rows=None, pad_cols=None):
    pr = pad_rows if pad_rows is not None else rows
    pc = pad_cols if pad_cols is not None else cols
    q_out = [0] * (pr * pc)
    s_out = [0.0] * pr
    for r in range(rows):
        row = flat[r*cols : (r+1)*cols]
        m = max(abs(v) for v in row)
        sc = (m / 127.0) if m > 1e-12 else 1.0
        s_out[r] = sc
        inv = 1.0 / sc
        for c in range(cols):
            q = int(round(row[c] * inv))
            if q > 127: q = 127
            if q < -127: q = -127
            q_out[r*pc + c] = q
    return q_out, s_out

def quant_layers(flat, n_l, rows, cols, pad_rows=None, pad_cols=None):
    pr = pad_rows if pad_rows is not None else rows
    pc = pad_cols if pad_cols is not None else cols
    qs, ss = [], []
    stride = rows * cols
    for l in range(n_l):
        q, s = quant_mat(flat[l*stride:(l+1)*stride], rows, cols, pr, pc)
        qs.extend(q); ss.extend(s)
    return qs, ss

wcls_q, wcls_s = quant_mat(token_emb, vocab_size, dim)
wq_q, wq_s     = quant_layers(wq, n_layers, dim, dim)
wk_q, wk_s     = quant_layers(wk, n_layers, kv_dim, dim)
wv_q, wv_s     = quant_layers(wv, n_layers, kv_dim, dim)
wo_q, wo_s     = quant_layers(wo, n_layers, dim, dim)
w1_q, w1_s     = quant_layers(w1, n_layers, hidden_dim, dim, hidden_pad, dim)
w2_q, w2_s     = quant_layers(w2, n_layers, dim, hidden_dim, dim, hidden_pad)
w3_q, w3_s     = quant_layers(w3, n_layers, hidden_dim, dim, hidden_pad, dim)

# Precompute RoPE cos/sin for pos=0..15, head_size/2 = 4 pairs
MAX_POS = 16
rope_cos, rope_sin = [], []
for pos in range(MAX_POS):
    for i in range(0, head_size, 2):
        freq = 1.0 / (10000.0 ** (i / float(head_size)))
        val = pos * freq
        rope_cos.append(math.cos(val))
        rope_sin.append(math.sin(val))

# Load vocab strings for readability
tok_data = open(TOK_PATH, "rb").read()
max_tok_len = struct.unpack_from("i", tok_data, 0)[0]
toff = 4
vocab_str = []
for _ in range(vocab_size):
    _score = struct.unpack_from("f", tok_data, toff)[0]; toff += 4
    slen = struct.unpack_from("i", tok_data, toff)[0]; toff += 4
    s = tok_data[toff:toff+slen].decode("utf-8", errors="replace")
    toff += slen
    vocab_str.append(s)

# Quick Python reference check of Q8 forward pass (6 tokens starting from BOS=1)
def rmsnorm(x, w):
    ss = sum(v*v for v in x) / len(x) + 1e-5
    inv = 1.0 / math.sqrt(ss)
    return [x[i] * inv * w[i] for i in range(len(x))]

def quant_vec(x):
    m = max(abs(v) for v in x)
    sc = (m / 127.0) if m > 1e-12 else 1.0
    inv = 1.0 / sc
    q = [max(-127, min(127, int(round(v * inv)))) for v in x]
    return q, sc

def matmul_q8(wq_l, ws_l, xq, xs, M, K):
    out = [0.0] * M
    for r in range(M):
        acc = 0
        base = r * K
        for c in range(K):
            acc += wq_l[base + c] * xq[c]
        out[r] = acc * ws_l[r] * xs
    return out

k_cache = [[0.0] * (MAX_POS * kv_dim) for _ in range(n_layers)]
v_cache = [[0.0] * (MAX_POS * kv_dim) for _ in range(n_layers)]
kv_mul = n_heads // n_kv_heads

def forward_py(token, pos):
    x = token_emb[token*dim : (token+1)*dim]
    for l in range(n_layers):
        xb = rmsnorm(x, rms_att[l*dim:(l+1)*dim])
        xq, xs = quant_vec(xb)
        q = matmul_q8(wq_q[l*dim*dim:], wq_s[l*dim:], xq, xs, dim, dim)
        k = matmul_q8(wk_q[l*kv_dim*dim:], wk_s[l*kv_dim:], xq, xs, kv_dim, dim)
        v = matmul_q8(wv_q[l*kv_dim*dim:], wv_s[l*kv_dim:], xq, xs, kv_dim, dim)
        for i in range(0, dim, 2):
            hi = (i % head_size) // 2
            fcr = rope_cos[pos * (head_size // 2) + hi]
            fci = rope_sin[pos * (head_size // 2) + hi]
            q0, q1 = q[i], q[i+1]
            q[i]   = q0 * fcr - q1 * fci
            q[i+1] = q0 * fci + q1 * fcr
            if i < kv_dim:
                k0, k1 = k[i], k[i+1]
                k[i]   = k0 * fcr - k1 * fci
                k[i+1] = k0 * fci + k1 * fcr
        k_cache[l][pos*kv_dim:(pos+1)*kv_dim] = k
        v_cache[l][pos*kv_dim:(pos+1)*kv_dim] = v
        xb_att = [0.0] * dim
        inv_sqrt_h = 1.0 / math.sqrt(head_size)
        for h in range(n_heads):
            qh = q[h*head_size:(h+1)*head_size]
            kvh = (h // kv_mul) * head_size
            att = []
            for t in range(pos + 1):
                kh = k_cache[l][t*kv_dim + kvh : t*kv_dim + kvh + head_size]
                att.append(sum(qh[d]*kh[d] for d in range(head_size)) * inv_sqrt_h)
            mx = max(att)
            ex = [math.exp(a - mx) for a in att]
            sm = sum(ex)
            ex = [e / sm for e in ex]
            for d in range(head_size):
                xb_att[h*head_size + d] = sum(ex[t] * v_cache[l][t*kv_dim + kvh + d] for t in range(pos + 1))
        xq, xs = quant_vec(xb_att)
        xb2 = matmul_q8(wo_q[l*dim*dim:], wo_s[l*dim:], xq, xs, dim, dim)
        x = [x[i] + xb2[i] for i in range(dim)]
        xb = rmsnorm(x, rms_ffn[l*dim:(l+1)*dim])
        xq, xs = quant_vec(xb)
        hb  = matmul_q8(w1_q[l*hidden_pad*dim:], w1_s[l*hidden_pad:], xq, xs, hidden_pad, dim)
        hb2 = matmul_q8(w3_q[l*hidden_pad*dim:], w3_s[l*hidden_pad:], xq, xs, hidden_pad, dim)
        for i in range(hidden_dim):
            v_silu = hb[i] / (1.0 + math.exp(-hb[i]))
            hb[i] = v_silu * hb2[i]
        for i in range(hidden_dim, hidden_pad):
            hb[i] = 0.0
        hq, hs = quant_vec(hb)
        xb2 = matmul_q8(w2_q[l*dim*hidden_pad:], w2_s[l*dim:], hq, hs, dim, hidden_pad)
        x = [x[i] + xb2[i] for i in range(dim)]
    x = rmsnorm(x, rms_final)
    xq, xs = quant_vec(x)
    logits = matmul_q8(wcls_q, wcls_s, xq, xs, vocab_size, dim)
    return max(range(vocab_size), key=lambda i: logits[i])

tok = 1
gen = []
for p in range(6):
    tok = forward_py(tok, p)
    gen.append((tok, vocab_str[tok]))
print("Python Q8 generated 6 tokens from BOS=1:", gen)

def fmt_i8(name, arr):
    lines = [f"static const int8_t {name}[{len(arr)}] __attribute__((aligned(64))) = {{"]
    for i in range(0, len(arr), 24):
        lines.append("  " + ",".join(str(x) for x in arr[i:i+24]) + ",")
    lines.append("};\n")
    return "\n".join(lines)

def fmt_f32(name, arr):
    lines = [f"static const float {name}[{len(arr)}] __attribute__((aligned(64))) = {{"]
    for i in range(0, len(arr), 8):
        lines.append("  " + ",".join(f"{x:.7e}f" for x in arr[i:i+8]) + ",")
    lines.append("};\n")
    return "\n".join(lines)

with open(OUT_H, "w") as f:
    f.write("/* Auto-generated W8A8 per-row quantized weights from karpathy/tinyllamas stories260K.bin */\n")
    f.write("#ifndef STORIES260K_Q8_H\n#define STORIES260K_Q8_H\n#include <stdint.h>\n")
    f.write(f"#define S260_DIM {dim}\n#define S260_HIDDEN {hidden_dim}\n#define S260_HIDDEN_PAD {hidden_pad}\n")
    f.write(f"#define S260_NLAYERS {n_layers}\n#define S260_NHEADS {n_heads}\n#define S260_NKVHEADS {n_kv_heads}\n")
    f.write(f"#define S260_KVDIM {kv_dim}\n#define S260_HEADSIZE {head_size}\n#define S260_VOCAB {vocab_size}\n#define S260_MAXPOS {MAX_POS}\n\n")
    f.write(fmt_f32("s260_tok_emb", token_emb))
    f.write(fmt_f32("s260_rms_att", rms_att))
    f.write(fmt_f32("s260_rms_ffn", rms_ffn))
    f.write(fmt_f32("s260_rms_final", rms_final))
    f.write(fmt_f32("s260_rope_cos", rope_cos))
    f.write(fmt_f32("s260_rope_sin", rope_sin))
    f.write(fmt_i8("s260_wq_q", wq_q));     f.write(fmt_f32("s260_wq_s", wq_s))
    f.write(fmt_i8("s260_wk_q", wk_q));     f.write(fmt_f32("s260_wk_s", wk_s))
    f.write(fmt_i8("s260_wv_q", wv_q));     f.write(fmt_f32("s260_wv_s", wv_s))
    f.write(fmt_i8("s260_wo_q", wo_q));     f.write(fmt_f32("s260_wo_s", wo_s))
    f.write(fmt_i8("s260_w1_q", w1_q));     f.write(fmt_f32("s260_w1_s", w1_s))
    f.write(fmt_i8("s260_w2_q", w2_q));     f.write(fmt_f32("s260_w2_s", w2_s))
    f.write(fmt_i8("s260_w3_q", w3_q));     f.write(fmt_f32("s260_w3_s", w3_s))
    f.write(fmt_i8("s260_wcls_q", wcls_q)); f.write(fmt_f32("s260_wcls_s", wcls_s))
    f.write("#endif\n")
print(f"Wrote {OUT_H} ({os.path.getsize(OUT_H)} bytes)")
