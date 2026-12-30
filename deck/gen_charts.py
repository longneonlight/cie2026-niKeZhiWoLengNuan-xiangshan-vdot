from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.font_manager as fm

for _f in [
    str(Path.home() / ".local/share/fonts/msyh.ttc"),
    str(Path.home() / ".local/share/fonts/msyhbd.ttc"),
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
# FIG 08: Pipeline Timing Diagram (from evidence/wave_800_burst.txt + L1)
# =========================================================================
fig, ax = plt.subplots(figsize=(11.2, 3.8))
in_v   = np.array([0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0])
out_v  = np.array([0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0])
base_v = np.array([0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0])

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
ax.set_xlabel("相对时钟周期（每格 1 拍；依据 evidence/wave_800_burst.txt 与 L1 实测按比例绘制）", fontsize=8.8, color=C_NAVY)
ax.set_yticks([])
for sp in ["top", "right", "left"]:
    ax.spines[sp].set_visible(False)
ax.set_title("VIMacU 流水线时序示意图（按比例重绘）：2 拍固定延迟、稳态 1 条/拍吞吐", fontsize=11.0, fontweight="bold", color=C_NAVY)
plt.tight_layout()
plt.savefig(f"{OUT}/fig08_waveform_burst.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()

# =========================================================================
# FIG 09: L2 Strong RVV + GEMV Memory-Wall Curve (4KB->128KB) + stories260K
# =========================================================================
fig, (ax0, ax1, ax2) = plt.subplots(1, 3, figsize=(15.0, 4.9))
colors6 = [C_GRAY, "#5DADE2", C_BLUE, C_AMBER, C_TEAL, C_CORAL]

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

sizes_lbl = ["4KB\n(热L1D)", "16KB\n(热L1D)", "64KB\n(冷权重)", "96KB\n(超L1D)", "128KB\n(超L1D)"]
rvv4_c = [1993, 6974, 29664, 44303, 59007]
vd4_c  = [941,  2867, 11314, 16704, 22186]
vd8_c  = [814,  2668, 11604, 17158, 22805]
sp_v4  = [r / v for r, v in zip(rvv4_c, vd4_c)]
sp_v8  = [r / v for r, v in zip(rvv4_c, vd8_c)]
x1 = np.arange(len(sizes_lbl))
w1 = 0.36
b1a = ax1.bar(x1 - w1/2, sp_v4, width=w1, color=C_TEAL,  edgecolor="#1F2937", lw=0.7, label="4行 vdot16.acc (同分块)")
b1b = ax1.bar(x1 + w1/2, sp_v8, width=w1, color=C_AMBER, edgecolor="#1F2937", lw=0.7, label="8行 vdot16.acc (消融)")
ax1.axvline(1.5, color=C_CORAL, ls="--", lw=1.2)
ax1.text(1.56, 2.98, "←64KB L1D 边界\n冷点 4行反超 8行", fontsize=7.2, color=C_CORAL, fontweight="bold", va="top")
ax1.set_title("L3: GEMV 4KB→128KB 冷热实测\n(完整 DefaultConfig, 相对 4行强RVV)", fontsize=9.4, fontweight="bold", color=C_NAVY, pad=10)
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

s_cycs = [562401, 317060, 278279]
s_lbls = ["4行强RVV\n(基准 1.00×)", "4行 vdot16.acc\n(严格同分块)", "8行 vdot16.acc\n(分块消融)"]
sp2 = [s_cycs[0] / c for c in s_cycs]
x2 = np.arange(len(s_lbls))
b2 = ax2.bar(x2, sp2, color=[C_BLUE, C_TEAL, C_CORAL], width=0.46, edgecolor="#1F2937", lw=0.7)
ax2.set_title("L3: 真实 5 层 stories260K 整网\n(真FP32 RMSNorm/RoPE/Softmax/SwiGLU)", fontsize=9.4, fontweight="bold", color=C_NAVY, pad=10)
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

fig.suptitle("完整 DefaultConfig 实测：L2 对称强 RVV + GEMV 4KB→128KB 访存曲线 + 真实 5 层 stories260K",
             fontsize=11.0, fontweight="bold", color=C_NAVY, y=1.02)
plt.tight_layout()
plt.savefig(f"{OUT}/fig09_l2_l3_speedup.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()

# =========================================================================
# FIG 10: 4-Point Nangate 45nm Area + Timing Evolution
# =========================================================================
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6))

names = ["Baseline\n(原版)", "Contest-Min\n(19b CSA)", "pre_bypass\n(旧 io.vd)", "最终版\n(vdFull直出)"]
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
    "85.08k µm²\n(+4.62% FU,\n0新增DFF)",
]
for b, t, i in zip(bars, a_lbls, range(4)):
    ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 1.8, t, ha="center", va="bottom",
             fontsize=7.6, fontweight="bold" if i == 3 else "normal", color=cols[i] if i > 0 else "#1F2937")

abc_d  = [1.517, 1.644, 1.689, 1.569]
osta_d = [2.157, 2.875, 3.034, 2.286]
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
plt.savefig(f"{OUT}/fig10_ppa_45nm.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close()
print("All quantitative charts (fig08, fig09, fig10) generated cleanly.")
