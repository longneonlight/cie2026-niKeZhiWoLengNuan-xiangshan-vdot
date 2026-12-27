from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.font_manager as fm
import numpy as np

for _f in [
    "/home/ubuntu/.local/share/fonts/msyh.ttc",
    "/home/ubuntu/.local/share/fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]:
    if Path(_f).exists():
        fm.fontManager.addfont(_f)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 300

REPO_ROOT = Path(__file__).resolve().parent.parent
OUT = str(REPO_ROOT / "charts")
Path(OUT).mkdir(parents=True, exist_ok=True)
C_NAVY  = "#1B365D"
C_BLUE  = "#2E6DA4"
C_TEAL  = "#1F8A70"
C_AMBER = "#D97706"
C_CORAL = "#C0392B"
C_GRAY  = "#7F8C8D"

# =========================================================================
# FIG 1: Clean Orthogonal VIMacU Architecture (Zero Arrow/Text Collisions!)
# =========================================================================
fig, ax = plt.subplots(figsize=(12.2, 5.8))
ax.set_xlim(0, 12.2)
ax.set_ylim(0, 5.8)
ax.axis("off")

def box(x, y, w, h, title, sub="", fc="#F8FAFC", ec=C_NAVY, tc="#111827", lw=1.6, fs=9.5, subfs=7.9):
    r = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.09",
                               facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(r)
    if sub:
        ax.text(x + w/2, y + h*0.66, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc)
        ax.text(x + w/2, y + h*0.28, sub, ha="center", va="center", fontsize=subfs, color="#374151")
    else:
        ax.text(x + w/2, y + h/2, title, ha="center", va="center", fontsize=fs, fontweight="bold", color=tc)

def arrow(x1, y1, x2, y2, color=C_NAVY, lw=1.5, ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>,head_width=0.20,head_length=0.28", color=color, lw=lw, ls=ls))

ax.text(6.1, 5.52, "香山 VIMacU 极简面积微架构 (finals_v8)：vdFull(63,0) 直出旁路 + 共享 32b CSA + 19b 高半区",
        ha="center", va="center", fontsize=12.0, fontweight="bold", color=C_NAVY)

# Stage headers & dividers
for lbl, xc, col in [
    ("输入分组 (S0)", 1.05, C_BLUE),
    ("既有 Booth 阵列 (S0→S1)", 3.55, C_TEAL),
    ("新增：门控 + 共享 CSA (S2)", 6.70, C_CORAL),
    ("单级 CPA & 单级 Mux (S2)", 10.35, C_NAVY),
]:
    ax.text(xc, 5.10, lbl, ha="center", fontsize=9.2, fontweight="bold", color=col)
for xv in [2.25, 4.88, 8.55]:
    ax.plot([xv, xv], [0.25, 4.95], color="#CBD5E1", ls="--", lw=1.1)

# S0
box(0.20, 3.45, 1.85, 1.20, "vs1 / vs2 (VLEN)", "useWiden = widen || isVdotIn\n32b 交错分组", fc="#EBF5FB", ec=C_BLUE)
box(0.20, 1.85, 1.85, 1.15, "oldVd (VLEN)", "vdot.vv: vdRen=F (零假依赖)\nvdot*.acc: vdRen=T", fc="#FEF9E7", ec=C_AMBER)
box(0.20, 0.45, 1.85, 1.00, "译码 / 控制", "471 条 0 冲突 (5 指令)\nScheme A: SEW=8/16", fc="#F4F6F7", ec=C_GRAY)

# S0->S1
box(2.50, 2.90, 2.15, 1.75, "N× VIMac64b (既有)", "N = VLEN / 64 (参数化)\n64×64 Booth 切槽复用\nSEW=8: 16×16b (vdFull)\nSEW=16: 8×32b (vdFull)", fc="#E8F8F5", ec=C_TEAL, lw=2.0)
box(2.50, 0.70, 2.15, 1.45, "既有 Mgu 单元", "普通 vmul/vmacc/vwmul\n数据通路完全不变\n(vdot 家族直接旁路)", fc="#F4F6F7", ec=C_GRAY)

arrow(2.05, 4.05, 2.50, 4.05, C_BLUE)
arrow(3.57, 2.90, 3.57, 2.15, C_GRAY)

# S2 CSA (cleanly stacked, zero arrow crossings!)
box(5.15, 3.30, 3.15, 1.45, "共享主 32b 3:2 CSA 树", "前置 Mux 复用 SEW=8 低半区 & SEW=16\n+ Operand Isolation (非 vdot 清零)\n+ oldVd 并入首轮 9→6 压缩 (4 级 FA)", fc="#FDEDEC", ec=C_CORAL, lw=1.9)
box(5.15, 1.65, 3.15, 1.25, "高半区 19b 无符号 CSA 树", "Baugh-Wooley 符号位取反消除符号扩展\nint8×int8: ≤393,216 < 2^19 (0 溢出)\n(hiS19, hiC19) 较 32b 树省 40% FA", fc="#E8F6F3", ec=C_TEAL, lw=1.6)

arrow(4.65, 4.10, 5.15, 4.10, C_CORAL)
arrow(4.65, 3.40, 5.15, 2.40, C_TEAL)
# Clean orthogonal routing for oldVd -> Shared CSA via bottom-left corridor
ax.plot([2.05, 2.38, 2.38, 4.98, 4.98], [2.42, 2.42, 4.82, 4.82, 4.55], color=C_AMBER, ls=":", lw=1.4)
arrow(4.98, 4.55, 5.15, 4.55, C_AMBER, ls=":")

# S2 Output
box(8.80, 3.15, 3.20, 1.55, "单级最终 32b CPA + vdot2", "4→2 CSA + 1 个 32b CPA (finalSum32)\nvdot2 复用 finalSum32 + 19b CPA+反相器\n整条路径深度 ≤ 原版 58 级 (+0 级!)", fc="#FDEDEC", ec=C_CORAL, lw=1.9)
box(8.80, 1.50, 3.20, 1.15, "单级 2:1 输出 Mux", "Mux(outIsVdot, vdotRes, mgu.vd)\n既有 Mgu 路径仅 1 级 Mux, 零恶化", fc="#EBF5FB", ec=C_NAVY, lw=1.8)
box(8.80, 0.40, 3.20, 0.78, "写回结果 (2 拍延迟 / 1 条每拍)", "vd[31:0]=sum (vdot2: vd[63:0]), vxsat=0", fc="#EBF5FB", ec=C_BLUE, lw=1.6)

arrow(8.30, 4.02, 8.80, 4.02, C_CORAL)
arrow(8.30, 2.28, 8.80, 3.55, C_TEAL)
# Clean routing from Mgu -> Single 2:1 Mux along y=1.05 corridor
ax.plot([4.65, 8.65, 8.65], [1.15, 1.15, 1.95], color=C_GRAY, lw=1.5)
arrow(8.65, 1.95, 8.80, 1.95, C_GRAY)
arrow(10.40, 3.15, 10.40, 2.65, C_CORAL)
arrow(10.40, 1.50, 10.40, 1.18, C_NAVY)

plt.tight_layout()
plt.savefig(f"{OUT}/fig1_vimacu_arch.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()

# =========================================================================
# FIG 2: L2 Strong RVV + Genuine v8 GEMV Memory-Wall Curve (4KB->128KB) + Real 5-Layer stories260K
# =========================================================================
fig, (ax0, ax1, ax2) = plt.subplots(1, 3, figsize=(15.0, 4.9))
colors6 = [C_GRAY, "#5DADE2", C_BLUE, C_AMBER, C_TEAL, C_CORAL]

# Panel 0: L2 K=1024 (v7/v8 identical ISA & pipeline)
l2_cycs = [2085, 699, 586, 1020, 582, 366]
l2_lbls = ["Scalar\nRV64I", "1路强RVV\nvwmul+add", "4路强RVV\n(最优RVV)", "Contest\nvdot.vv", "Ext\nvdot.acc", "Ext\nvdot16.acc"]
sp0 = [l2_cycs[0] / c for c in l2_cycs]
x0 = np.arange(len(l2_lbls))
b0 = ax0.bar(x0, sp0, color=colors6, width=0.58, edgecolor="#1F2937", lw=0.7)
ax0.set_title("L2: K=1024 长内积 (热 L1D)\n(含对称 4 路强 RVV 基线)", fontsize=9.6, fontweight="bold", color=C_NAVY, pad=10)
ax0.set_xticks(x0); ax0.set_xticklabels(l2_lbls, fontsize=7.4)
ax0.set_ylabel("相对标量加速比 (×)", fontsize=8.8, color=C_NAVY)
ax0.set_ylim(0, max(sp0) * 1.35)
ax0.grid(axis="y", ls="--", alpha=0.4); ax0.set_axisbelow(True)
for i, (b, c, sb) in enumerate(zip(b0, l2_cycs, sp0)):
    txt = f"{sb:.2f}×\n({c:,})"
    if i == 5:
        txt += f"\n[{586/366:.2f}×RVV]"
    ax0.text(b.get_x() + b.get_width()/2, b.get_height() + 0.12, txt, ha="center", va="bottom",
             fontsize=6.9, fontweight="bold" if i == 5 else "normal", color=C_CORAL if i == 5 else "#1F2937")

# Panel 1: Genuine v8 GEMV 4KB -> 128KB Memory-Wall Curve (emu-finals-v8 DefaultConfig)
sizes_lbl = ["4KB\n(热L1D)", "16KB\n(热L1D)", "64KB\n(冷权重)", "96KB\n(超L1D)", "128KB\n(超L1D)"]
rvv4_c = [1993, 6974, 29664, 44303, 59007]
v4_c   = [941,  2867, 11314, 16704, 22186]
v8_c   = [814,  2668, 11604, 17158, 22805]
sp_v4  = [r / v for r, v in zip(rvv4_c, v4_c)]
sp_v8  = [r / v for r, v in zip(rvv4_c, v8_c)]
x1 = np.arange(len(sizes_lbl))
w1 = 0.36
b1a = ax1.bar(x1 - w1/2, sp_v4, width=w1, color=C_TEAL,  edgecolor="#1F2937", lw=0.7, label="4行 vdot16.acc (同分块)")
b1b = ax1.bar(x1 + w1/2, sp_v8, width=w1, color=C_AMBER, edgecolor="#1F2937", lw=0.7, label="8行 vdot16.acc (消融)")
ax1.axvline(1.5, color=C_CORAL, ls="--", lw=1.2)
ax1.text(1.56, 2.98, "←64KB L1D 边界\n冷点 4行反超 8行", fontsize=7.2, color=C_CORAL, fontweight="bold", va="top")
ax1.set_title("L3: GEMV 4KB→128KB 冷热实测 (v8)\n(emu-finals-v8 DefaultConfig, 相对 4行强RVV)", fontsize=9.4, fontweight="bold", color=C_NAVY, pad=10)
ax1.set_xticks(x1); ax1.set_xticklabels(sizes_lbl, fontsize=7.5)
ax1.set_ylabel("相对 4 行强 RVV 加速比 (×)", fontsize=8.8, color=C_NAVY)
ax1.set_ylim(0, 3.18)
ax1.grid(axis="y", ls="--", alpha=0.4); ax1.set_axisbelow(True)
ax1.legend(loc="lower right", fontsize=7.2, framealpha=0.92)
for i, (ba, bb, sa, sb) in enumerate(zip(b1a, b1b, sp_v4, sp_v8)):
    ax1.text(ba.get_x() + ba.get_width()/2, ba.get_height() + 0.04, f"{sa:.2f}×",
             ha="center", va="bottom", fontsize=6.9, fontweight="bold" if i >= 2 else "normal", color=C_TEAL)
    ax1.text(bb.get_x() + bb.get_width()/2, bb.get_height() + 0.04, f"{sb:.2f}×",
             ha="center", va="bottom", fontsize=6.7, color="#92400E")

# Panel 2: Real 5-Layer stories260K Transformer (emu-finals-v8 DefaultConfig)
s_cycs = [562401, 317060, 278279]
s_lbls = ["4行强RVV\n(基准 1.00×)", "4行 vdot16.acc\n(严格同分块)", "8行 vdot16.acc\n(分块消融)"]
sp2 = [s_cycs[0] / c for c in s_cycs]
x2 = np.arange(len(s_lbls))
b2 = ax2.bar(x2, sp2, color=[C_BLUE, C_TEAL, C_CORAL], width=0.46, edgecolor="#1F2937", lw=0.7)
ax2.set_title("L3: 真实 5 层 stories260K (v8)\n(真FP32 RMSNorm/RoPE/Softmax/SwiGLU)", fontsize=9.4, fontweight="bold", color=C_NAVY, pad=10)
ax2.set_xticks(x2); ax2.set_xticklabels(s_lbls, fontsize=7.8)
ax2.set_ylabel("相对 4 行强 RVV 加速比 (×)", fontsize=8.8, color=C_NAVY)
ax2.set_ylim(0, 2.72)
ax2.grid(axis="y", ls="--", alpha=0.4); ax2.set_axisbelow(True)
for i, (b, c, sb) in enumerate(zip(b2, s_cycs, sp2)):
    txt = f"{sb:.2f}×\n({c:,})"
    if i > 0:
        txt += "\n[Once upon OK]"
    ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.05, txt, ha="center", va="bottom",
             fontsize=7.2, fontweight="bold" if i == 2 else "normal", color=C_CORAL if i == 2 else "#1F2937")

fig.suptitle("完整 DefaultConfig 实测：L2 对称强 RVV + v8 GEMV 4KB→128KB 访存曲线 + 真实 5 层 stories260K",
             fontsize=11.0, fontweight="bold", color=C_NAVY, y=1.02)
plt.tight_layout()
plt.savefig(f"{OUT}/fig2_l2_l3_speedup.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()

# =========================================================================
# FIG 3: L1 RAW Chain + Honest XiangShan Roofline & Cycle Bottleneck Breakdown
# =========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.6))

l1_names = ["自建朴素环\n(4指令/轮)", "vdot.vv\n(独立吞吐)", "vdot16.vv\n(独立吞吐)", "vdot*.acc\n(背靠背RAW)", "vdot16.acc\n(4路交错)"]
l1_cpi   = [4.00, 1.00, 1.00, 7.00, 1.75]
l1_cols  = [C_GRAY, C_BLUE, C_TEAL, C_CORAL, C_AMBER]
x1 = np.arange(len(l1_names))
b1 = ax1.bar(x1, l1_cpi, color=l1_cols, width=0.55, edgecolor="#1F2937", lw=0.7)
ax1.set_title("L1 微基准：稳态每操作周期数 (emu-finals-v7, R²=1.0)", fontsize=10.2, fontweight="bold", color=C_NAVY)
ax1.set_xticks(x1); ax1.set_xticklabels(l1_names, fontsize=8.3)
ax1.set_ylabel("稳态周期数 (cycles / op)", fontsize=9.2, color=C_NAVY)
ax1.set_ylim(0, 8.6)
ax1.grid(axis="y", ls="--", alpha=0.4); ax1.set_axisbelow(True)
for bar, txt in zip(b1, ["4.00 拍\n(2 MAC/拍)", "1.00 拍\n(8 MAC/拍, 4×)", "1.00 拍\n(16 MAC/拍, 8×)", "7.00 拍\n(RAW环路)", "1.75 拍\n(7/4 隐藏)"]):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.15, txt,
             ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#1F2937")

# Right: Honest Roofline (32 B/cyc dual-load L1D ceiling vs 16 MAC/cyc compute peak)
oi = np.logspace(-1, 1.3, 200)
bw_l1d = 32.0
ax2.loglog(oi, np.minimum(bw_l1d * oi, 16.0), color=C_CORAL, lw=2.2, label="vdot16.acc 峰值 (16 MAC/拍, 假设 32B/拍 L1D)")
ax2.loglog(oi, np.minimum(bw_l1d * oi, 8.0),  color=C_BLUE,  lw=1.7, ls="--", label="vdot.vv 峰值 (8 MAC/拍)")
oi_raw = np.logspace(np.log10(9.142857/bw_l1d), np.log10(8.0), 80)
ax2.loglog(oi_raw, np.full_like(oi_raw, 9.142857), color=C_AMBER, lw=1.8, ls=":", label="4路累加器 RAW 上界 (4×16/7 = 9.14)")

pts = [
    (0.50, 8192/15961, "Scalar (0.51)", C_GRAY, "o"),
    (0.50, 8192/7053,  "vdot.vv (1.16)", C_AMBER, "s"),
    (0.80, 8192/3654,  "4行强RVV (2.24)", C_BLUE, "^"),
    (0.80, 8192/3005,  "vdot.acc 4行 (2.73)", C_TEAL, "D"),
    (0.80, 8192/1623,  "vdot16.acc 4行 (5.05)", "#E67E22", "P"),
    (0.89, 8192/1407,  "vdot16.acc 8行消融 (5.82)", C_CORAL, "*"),
]
for ox, perf, lbl, col, mk in pts:
    ax2.scatter([ox], [perf], color=col, marker=mk, s=120 if mk == "*" else 65, zorder=5, edgecolors="#111827", lw=0.7)
    dx = 1.16 if ox > 0.6 else 0.90
    ha = "left" if ox > 0.6 else "right"
    y_mul = 1.18 if mk=="*" else (0.86 if mk=="P" else 0.96)
    ax2.annotate(lbl, xy=(ox, perf), xytext=(ox*dx, perf*y_mul),
                 ha=ha, va="center", fontsize=7.8, fontweight="bold" if mk=="*" else "normal", color=col)

ax2.set_title("香山昆明湖 V2 Roofline (v7 GEMV 32×256，含 4 路 RAW 上界与 8 行消融)", fontsize=10.2, fontweight="bold", color=C_NAVY)
ax2.set_xlabel("计算强度 Operational Intensity (MACs / Byte)", fontsize=9.2, color=C_NAVY)
ax2.set_ylabel("实测有效吞吐 (MACs / cycle)", fontsize=9.2, color=C_NAVY)
ax2.set_xlim(0.15, 8); ax2.set_ylim(0.3, 25)
ax2.grid(True, which="both", ls="--", alpha=0.35)
ax2.legend(loc="lower right", fontsize=7.8, framealpha=0.92)

plt.tight_layout()
plt.savefig(f"{OUT}/fig3_roofline_raw.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()

# =========================================================================
# FIG 4: Pipeline Timing Diagram (Reconstructed from wave-vdot-full-burst.txt + Baseline)
# =========================================================================
fig, ax = plt.subplots(figsize=(11.2, 3.8))
in_v  = np.array([0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0])
out_v = np.array([0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0])
base_v= np.array([0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0])

def draw_wave(ax, y0, sig, label, color):
    xs, ys = [], []
    for i, v in enumerate(sig):
        xs.extend([i, i + 1]); ys.extend([y0 + v * 0.55, y0 + v * 0.55])
    ax.plot(xs, ys, color=color, lw=2.1)
    ax.fill_between(xs, y0, ys, color=color, alpha=0.14)
    ax.text(-0.3, y0 + 0.27, label, ha="right", va="center", fontsize=8.8, fontweight="bold", color=color)

clk_x, clk_y = [], []
for i in range(18):
    clk_x.extend([i, i, i+0.5, i+0.5]); clk_y.extend([3.28, 3.60, 3.60, 3.28])
ax.plot(clk_x, clk_y, color=C_GRAY, lw=1.2)
ax.text(-0.3, 3.44, "clock", ha="right", va="center", fontsize=9.0, fontweight="bold", color=C_GRAY)

draw_wave(ax, 2.15, in_v,   "vdot io_in_valid\n(实测 800/800 拍)", C_BLUE)
draw_wave(ax, 1.20, out_v,  "vdot io_out_valid\n(实测 800/800 拍)", C_TEAL)
draw_wave(ax, 0.25, base_v, "基线 vwmul 发射节奏\n(4 拍/轮, 穿插 vset/red)", C_AMBER)

ax.annotate("", xy=(3.0, 2.86), xytext=(1.0, 2.86), arrowprops=dict(arrowstyle="<->", color=C_CORAL, lw=1.7))
ax.text(2.0, 2.92, "2 拍 FU 延迟 (CertainLatency(2))", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=C_CORAL)

ax.set_xlim(-3.8, 18.2); ax.set_ylim(0.0, 3.85)
ax.set_xticks(range(0, 19, 1))
ax.set_xlabel("相对时钟周期（每格 1 拍；依据 wave-vdot-full-burst.txt 与 L1 实测按比例绘制的时序示意图）", fontsize=8.8, color=C_NAVY)
ax.set_yticks([])
for sp in ["top", "right", "left"]: ax.spines[sp].set_visible(False)
ax.set_title("VIMacU 流水线时序示意图（按比例重绘）：2 拍固定延迟、稳态 1 条/拍吞吐", fontsize=11.0, fontweight="bold", color=C_NAVY)
plt.tight_layout()
plt.savefig(f"{OUT}/fig4_waveform_burst.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()

# =========================================================================
# FIG 5: 4-Point Nangate 45nm Area + Timing Evolution (Baseline -> Contest-Min 19b -> v7 -> v8 vdFull Bypass)
# =========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6))

names = ["Baseline\n(原版)", "Contest-Min\n(19b CSA)", "finals_v7\n(旧 io.vd)", "finals_v8\n(vdFull直出)"]
areas = [81.328, 82.518, 86.365, 85.083]
cols  = [C_GRAY, C_TEAL, C_AMBER, C_CORAL]
x = np.arange(len(names))
bars = ax1.bar(x, areas, color=cols, width=0.50, edgecolor="#1F2937", lw=0.8)
ax1.set_title("45nm 标准单元面积 (单 VIMacU, perfVec 裁剪同口径)", fontsize=9.8, fontweight="bold", color=C_NAVY)
ax1.set_xticks(x); ax1.set_xticklabels(names, fontsize=8.2)
ax1.set_ylabel("标准单元面积 (×10³ µm²)", fontsize=9.0, color=C_NAVY)
ax1.set_ylim(0, 108)
ax1.grid(axis="y", ls="--", alpha=0.4); ax1.set_axisbelow(True)
a_lbls = [
    "81.33k µm²\n(基准, 58级)",
    "82.52k µm²\n(+1.46%, 58级)",
    "86.36k µm²\n(+6.19%)",
    "85.08k µm²\n(+4.62% FU!\n0新增DFF)"
]
for b, t, i in zip(bars, a_lbls, range(4)):
    ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 1.8, t, ha="center", va="bottom",
             fontsize=7.6, fontweight="bold" if i == 3 else "normal", color=cols[i] if i > 0 else "#1F2937")

abc_d   = [1.517, 1.644, 1.689, 1.569]
osta_d  = [2.157, 2.875, 3.034, 2.286]
w = 0.34
b2a = ax2.bar(x - w/2, abc_d,  width=w, color=C_BLUE,  edgecolor="#1F2937", lw=0.7, label="ABC stime (无SDC)")
b2b = ax2.bar(x + w/2, osta_d, width=w, color=C_CORAL, edgecolor="#1F2937", lw=0.7, label="OpenSTA S2 (2ns SDC, 0错)")
ax2.set_title("45nm 综合后延迟 (非签核)：ABC vs OpenSTA S2", fontsize=9.8, fontweight="bold", color=C_NAVY)
ax2.set_xticks(x); ax2.set_xticklabels(names, fontsize=8.2)
ax2.set_ylabel("延迟 (ns)", fontsize=9.0, color=C_NAVY)
ax2.set_ylim(0, 3.65)
ax2.grid(axis="y", ls="--", alpha=0.4); ax2.set_axisbelow(True)
ax2.legend(loc="upper left", fontsize=7.6, framealpha=0.92)
for b, v in zip(b2a, abc_d):
    ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.05, f"{v:.3f}", ha="center", va="bottom", fontsize=7.1, color=C_BLUE)
for b, v, i in zip(b2b, osta_d, range(4)):
    ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 0.05, f"{v:.3f}", ha="center", va="bottom",
             fontsize=7.2, fontweight="bold" if i == 3 else "normal", color=C_CORAL)

plt.tight_layout()
plt.savefig(f"{OUT}/fig5_ppa_45nm.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print("All 5 finals_v8 300-DPI charts generated cleanly!")
