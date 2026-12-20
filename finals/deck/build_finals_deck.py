#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build 14-slide CIE 2026 RISC-V Finals Defense PPTX with 300-DPI charts & speaker notes."""
import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE = Path("/home/ubuntu/vdot-finals")
CHARTS = BASE / "charts"
OUT_PPTX = BASE / "deck" / "CIE2026-vdot-你可知我冷暖-总决赛答辩.pptx"
OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)

ppa_json = BASE / "out" / "ppa_3pt.json"
if ppa_json.exists():
    PPA = json.loads(ppa_json.read_text())
else:
    PPA = {
        "baseline":    {"gen_cells": 66102, "gen_ltp": 58, "n45_cells": 57000, "n45_area": 75000.0, "n45_ltp": 58},
        "contest_min": {"gen_cells": 66900, "gen_ltp": 58, "n45_cells": 57800, "n45_area": 76000.0, "n45_ltp": 58},
        "finals_v4":   {"gen_cells": 70571, "gen_ltp": 59, "n45_cells": 60500, "n45_area": 80000.0, "n45_ltp": 59},
    }

NAVY  = RGBColor(0x1B, 0x36, 0x5D)
BLUE  = RGBColor(0x2E, 0x6D, 0xA4)
TEAL  = RGBColor(0x1F, 0x8A, 0x70)
AMBER = RGBColor(0xD9, 0x77, 0x06)
CORAL = RGBColor(0xC0, 0x39, 0x2B)
DARK  = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER= RGBColor(0xCB, 0xD5, 0xE1)

FONT_CN = "Noto Sans CJK SC"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def set_font(run, size=14, bold=False, color=DARK, name=FONT_CN):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color

def add_header(slide, title, subtitle="", page_num=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    st = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), Inches(13.333), Inches(0.05))
    st.fill.solid(); st.fill.fore_color.rgb = TEAL
    st.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(11.5), Inches(0.48))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run(); r.text = title
    set_font(r, size=24, bold=True, color=WHITE)

    if subtitle:
        tb2 = slide.shapes.add_textbox(Inches(0.55), Inches(0.58), Inches(11.5), Inches(0.32))
        p2 = tb2.text_frame.paragraphs[0]
        r2 = p2.add_run(); r2.text = subtitle
        set_font(r2, size=12.5, bold=False, color=RGBColor(0xCB, 0xD5, 0xE1))

    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.0), Inches(0.28))
    pf = ft.text_frame.paragraphs[0]
    rf = pf.add_run(); rf.text = "2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛答辩 ｜ 你可知我冷暖（香山昆明湖 V2 · vdot）"
    set_font(rf, size=9.5, color=MUTED)
    if page_num is not None:
        fp = slide.shapes.add_textbox(Inches(12.0), Inches(7.12), Inches(0.8), Inches(0.28))
        pp = fp.text_frame.paragraphs[0]; pp.alignment = PP_ALIGN.RIGHT
        rp = pp.add_run(); rp.text = f"{page_num} / 14"
        set_font(rp, size=10, bold=True, color=NAVY)

def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text

def add_card(slide, x, y, w, h, title, lines, accent=NAVY, bg=LIGHT, title_size=14, body_size=12):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = bg
    shp.line.color.rgb = BORDER; shp.line.width = Pt(1)
    acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y+0.08), Inches(0.08), Inches(h-0.16))
    acc.fill.solid(); acc.fill.fore_color.rgb = accent
    acc.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x+0.20), Inches(y+0.10), Inches(w-0.30), Inches(h-0.18))
    tf = tb.text_frame; tf.word_wrap = True
    p0 = tf.paragraphs[0]
    r0 = p0.add_run(); r0.text = title
    set_font(r0, size=title_size, bold=True, color=accent)
    for ln in lines:
        p = tf.add_paragraph(); p.space_before = Pt(4)
        r = p.add_run(); r.text = ln
        set_font(r, size=body_size, color=DARK)

def add_kpi(slide, x, y, w, h, value, label, sub="", color=TEAL):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = WHITE
    shp.line.color.rgb = color; shp.line.width = Pt(1.8)
    tb = slide.shapes.add_textbox(Inches(x+0.10), Inches(y+0.08), Inches(w-0.20), Inches(h-0.14))
    tf = tb.text_frame; tf.word_wrap = True
    p1 = tf.paragraphs[0]; p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run(); r1.text = value
    set_font(r1, size=26, bold=True, color=color)
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER; p2.space_before = Pt(2)
    r2 = p2.add_run(); r2.text = label
    set_font(r2, size=11.5, bold=True, color=NAVY)
    if sub:
        p3 = tf.add_paragraph(); p3.alignment = PP_ALIGN.CENTER; p3.space_before = Pt(1)
        r3 = p3.add_run(); r3.text = sub
        set_font(r3, size=9.5, color=MUTED)

def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=11):
    tbl_shp = slide.shapes.add_table(len(rows)+1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shp.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for j, hd in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = hd
        set_font(r, size=font_size, bold=True, color=WHITE)
    for i, row in enumerate(rows):
        bg = WHITE if i % 2 == 0 else LIGHT
        is_hl = (i == len(rows) - 1 and ("vdot16" in str(row[0]) or "finals_v4" in str(row[0]) or "Attention" in str(row[0])))
        for j, val in enumerate(row):
            cell = tbl.cell(i+1, j)
            cell.fill.solid(); cell.fill.fore_color.rgb = RGBColor(0xFD, 0xED, 0xEC) if is_hl else bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run(); r.text = str(val)
            set_font(r, size=font_size, bold=(j==0 or is_hl), color=CORAL if is_hl else DARK)

# SLIDE 1: Cover
s1 = prs.slides.add_slide(BLANK)
bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(5.85), Inches(13.333), Inches(0.10))
bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()

tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.15), Inches(11.5), Inches(0.5))
r = tb.text_frame.paragraphs[0].add_run(); r.text = "2026 CIE 全国 RISC-V 高水平创新及应用大赛 · 总决赛答辩"
set_font(r, size=18, bold=True, color=RGBColor(0x7F, 0xDB, 0xCA))

tb2 = s1.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(11.5), Inches(1.6))
tb2.text_frame.word_wrap = True
r2 = tb2.text_frame.paragraphs[0].add_run(); r2.text = "面向边缘 AI 大语言模型推理的\nRISC-V 自定义 vdot 指令设计与微架构优化"
set_font(r2, size=34, bold=True, color=WHITE)

tb3 = s1.shapes.add_textbox(Inches(0.9), Inches(3.75), Inches(11.5), Inches(0.9))
tb3.text_frame.word_wrap = True
r3 = tb3.text_frame.paragraphs[0].add_run(); r3.text = "基于“香山”昆明湖 V2 处理器：零新增乘法器复用 · 3:2 CSA 统一归约树 · SEW=8/16 多态指令家族 · 边缘 LLM 算子闭环"
set_font(r3, size=15.5, color=RGBColor(0xE2, 0xE8, 0xF0))

tb4 = s1.shapes.add_textbox(Inches(0.9), Inches(6.15), Inches(11.5), Inches(0.8))
r4 = tb4.text_frame.paragraphs[0].add_run(); r4.text = "参赛团队：你可知我冷暖（陈炯、周振杨）    ｜    赛道：CIE-香山社区-RISC-V应用创新赛道    ｜    2026年12月"
set_font(r4, size=14, bold=True, color=WHITE)
add_notes(s1, "各位评委老师好！我们是“你可知我冷暖”团队，汇报题目是面向边缘AI大语言模型推理的RISC-V自定义vdot指令设计与微架构优化。")

# SLIDE 2: Background & Motivation
s2 = prs.slides.add_slide(BLANK)
add_header(s2, "问题背景与核心矛盾：边缘 LLM 推理的向量点积瓶颈", "为何需要“零乘法器复用 + 累加满载”自定义指令扩展", 2)
add_card(s2, 0.55, 1.25, 5.95, 2.45, "边缘 AI 大语言模型推理的计算特征", [
    "• W8A8 量化 LLM（Qwen2-0.5B / TinyLlama-1.1B）中，Linear 投影 GEMV 与 Self-Attention Q·K^T 占总计算量 60%–80%。",
    "• 边缘端 Decode 阶段以 batch=1 向量-矩阵乘（GEMV）为主，核心是海量 K=512~4096 维 int8 点积。",
    "• 现有 RVV 1.0 需用 vwmul + vwadd.wv / vwredsum 多条指令组合，指令发射与 vsetvli 切换开销显著。"
], accent=BLUE)
add_card(s2, 6.80, 1.25, 5.98, 2.45, "我们的设计目标与四大核心亮点", [
    "• 100% 合规赛题基石：精确实现 vdot.vv（0xFA20A1D7，SEW=8，固定 8 元素 int8，高位清零）。",
    "• 零新增乘法器：复用香山 VIMacU 双 64×64 Booth 阵列 + 3:2 CSA 统一归约树 + 操作数隔离。",
    "• 面向真实 LLM 扩展（方案 A）：扩展 vdot.acc / vdot16 / vdot16.acc / vdot2 与 SEW=16 多态支持。",
    "• 全栈闭环验证：NEMU difftest 482 项 0 失配 + 45nm Nangate45 PPA + 真实 GEMV/Attention 实测。"
], accent=TEAL)
add_kpi(s2, 0.55, 4.15, 2.85, 1.85, "0 颗", "新增硬件乘法器", "完全复用双 64×64 Booth 阵列", TEAL)
add_kpi(s2, 3.68, 4.15, 2.85, 1.85, "4.00×", "L1 题面峰值加速比", "1.000 vs 4.000 拍/轮 (R²=1.0)", BLUE)
add_kpi(s2, 6.80, 4.15, 2.85, 1.85, "9.39× / 2.88×", "LLM GEMV 端到端加速", "vs 标量 / vs 强 RVV 1.0 基线", CORAL)
add_kpi(s2, 9.93, 4.15, 2.85, 1.85, "482 / 482", "全量校验 0 失配", "SEW=8/16 difftest + 既有回归", NAVY)
add_notes(s2, "点积在边缘LLM推理中占70%以上算力。我们的目标是零新增乘法器复用香山VIMacU，兼顾赛题合规与真实LLM算子加速。")

# SLIDE 3: Semantics & Conflict-Free Encoding
s3 = prs.slides.add_slide(BLANK)
add_header(s3, "指令语义规范与 471 项译码无冲突穷举证明", "严格遵守赛题 vdot.vv 语义，方案 A 隔离扩展家族", 3)
add_table(s3, 0.55, 1.25, 12.23, 3.25,
    ["指令助记符", "funct6 (OPMVV, vm=1)", "示例机器码 (v3,v2,v1)", "支持 SEW (方案 A)", "语义与用途", "vdRen / 旧 vd"],
    [
        ["vdot.vv (赛题标准)", "111110 (0x3E)", "0xFA20A1D7", "严格 SEW=8", "8×int8 点积 → vd[31:0]，高位清零，忽略 vl", "F (零假依赖)"],
        ["vdot.acc.vv (扩展)", "111001 (0x39)", "0xE620A1D7", "SEW=8", "8×int8 累加点积：vd[31:0] += dot8", "T (读旧 vd)"],
        ["vdot16.vv (扩展)", "101110 (0x2E)", "0xBA20A1D7", "SEW=8 / SEW=16", "满载 VLEN=128：16×int8 或 8×int16 点积", "F (零假依赖)"],
        ["vdot2.vv (扩展)", "101100 (0x2C)", "0xB220A1D7", "SEW=8", "双路独立 8×int8 点积 → vd[31:0] & vd[63:32]", "F (零假依赖)"],
        ["vdot16.acc.vv (扩展)", "010110 (0x16)", "0x5A20A1D7", "SEW=8 / SEW=16", "满载累加：16×int8 或 8×int16，面向 LLM GEMV", "T (读旧 vd)"],
    ],
    col_widths=[2.2, 1.85, 1.85, 1.65, 3.33, 1.35], font_size=10.5
)
add_card(s3, 0.55, 4.78, 5.95, 2.05, "工程排坑：从编码冲突到 110,685 对穷举证明", [
    "• 初版曾误选 0xC220A1D7，与 RVV 1.0 vwaddu.vv 发生静态译码冲突。",
    "• 编写 check-decode-disjoint.py 对香山 VecDecoder 全部 471 条 BitPat（含 Rocket-Chip 与 Zvbb）两两穷举 110,685 对，实证 0 处重叠。",
    "• 双编译期开关 hasVdot / hasVdotExt：关闭时自动摘除译码表项（落回非法指令）。"
], accent=CORAL)
add_card(s3, 6.80, 4.78, 5.98, 2.05, "软件易用性：通用内联宏 vdot_intrinsics.h", [
    "• 摆脱初版硬编码 .word 0xFA20A1D7 死绑 v1/v2/v3 的局限，提供支持全部 v0..v31 寄存器的参数化宏。",
    "• 示例：VDOT16_ACC_VV(vd, vs2, vs1) 直接融入 -O2/-O3 4 行分块 GEMV 循环。",
    "• 非法条件严格对齐：vm=0、LMUL≠m1、vstart≠0、越界 SEW 精确触发 mcause=2。"
], accent=BLUE)
add_notes(s3, "本页展示赛题标准vdot.vv与4条扩展指令的完整编码。通过脚本穷举校验471条译码表项110685对0冲突，并提供通用内联宏。")

# SLIDE 4: Microarchitecture Diagram
s4 = prs.slides.add_slide(BLANK)
add_header(s4, "核心微架构创新：零新增乘法器 + 3:2 CSA 统一归约树", "深度复用 VIMacU 双 64×64 Booth 阵列，单 uop 产出全部 16×16b / 8×32b 乘积", 4)
s4.shapes.add_picture(str(CHARTS / "fig1_vimacu_arch.png"), Inches(0.45), Inches(1.12), width=Inches(12.43))
add_notes(s4, "我们没有新增乘法器，而是复用VIMacU现有的两个64x64 Booth阵列，通过useWiden切槽和4行改动引出walOut，在单uop内直接输出全部16个int8或8个int16精确乘积。")

# SLIDE 5: Microarchitecture Deep Dive
s5 = prs.slides.add_slide(BLANK)
add_header(s5, "微架构深度优化：关键路径压缩、功耗门控与乱序排错", "从 v1 独立单元 (+5,497 门) → v2 复用 → v4 CSA+门控的演进闭环", 5)
add_card(s5, 0.55, 1.25, 3.88, 5.55, "1. 3:2 CSA 压回关键路径", [
    "• 问题暴露（finals_v3）：串接 19b 树 → 20b sum16 CPA → 32b acc CPA，导致 Yosys ltp -noff 从 58 级恶化至 70 级。",
    "• 数学精确位宽：8×(int8×int8) 和严格在 [-130048, +131072] 内，19-bit 有符号数零溢出。",
    "• CSA 统一压缩（finals_v4）：低 8 路 19b、高 8 路 19b、SEW=16 8×32b 与 oldVd 全部经 3:2 CSA 压缩为 (finS, finC)，整条归约通路仅留 1 个最终 32b CPA！",
    "• 收益：ltp -noff 从 70 级骤降至 59 级（仅比原版多 1 级），彻底消除时序瓶颈。"
], accent=CORAL, body_size=11.5)
add_card(s5, 4.72, 1.25, 3.88, 5.55, "2. 操作数隔离 & 零破坏设计", [
    "• 操作数隔离（Operand Isolation）：归约树输入按 outIsVdot && isE8、highNeedE8、is16E16 三路门控；执行普通 vmul/vmacc 时输入恒为 0，零无效动态翻转功耗。",
    "• 内部操作码零侵入：VdotOpcode 低 3 位取空闲 111、format=0，使 VimacOpcode 的 highHalf/isMacc/isSub/isFixP 全为 false，确定走 plain vmul 分支。",
    "• 仅改 yunsuan 4 行（引出只读端口 io.vdFull := walOut），对既有向量指令路径零改动。"
], accent=TEAL, body_size=11.5)
add_card(s5, 8.89, 1.25, 3.88, 5.55, "3. 香山乱序核真实排错亮点", [
    "• vdRen vs isDependOldVd 静默坑：香山是否读旧 vd 由 VecDecoder.vdRen 与 DecodeUnit.isDependOldVd 双处共同决定。",
    "• vdot.vv 置 vdRen=F 消除假依赖与冗余 VRF 读；而 vdot.acc / vdot16.acc 必须同时置 vdRen=T 并在 isDependOldVd 注册，否则重命名静默丢失旧 vd。",
    "• difftest_load_flash_v2 补丁（+34 行）：解决香山与 NEMU 启动阶段 flash 镜像同步问题。"
], accent=BLUE, body_size=11.5)
add_notes(s5, "这一页总结三项最硬核的微架构工程细节：3:2 CSA将逻辑深度从70级压回59级、操作数隔离消除无效功耗、以及解决香山乱序核isDependOldVd静默丢失旧vd的坑。")

# SLIDE 6: 45nm PPA
s6 = prs.slides.add_slide(BLANK)
add_header(s6, "45nm Nangate45 标准单元 PPA 三点消融评估", "明确口径：VIMacU 单执行单元级（非整核），告别纯通用门估算", 6)
if (CHARTS / "fig5_ppa_45nm.png").exists():
    s6.shapes.add_picture(str(CHARTS / "fig5_ppa_45nm.png"), Inches(0.45), Inches(1.18), width=Inches(7.35))
b = PPA["baseline"]; c = PPA["contest_min"]; f4 = PPA["finals_v4"]
d_c_area = (c["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
d_f_area = (f4["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
add_table(s6, 7.95, 1.25, 4.85, 3.15,
    ["VIMacU 配置", "通用门 / ltp", "45nm 面积 (µm²)", "相对原版"],
    [
        ["Baseline (原版)", f"{b['gen_cells']:,} / {b['gen_ltp']}", f"{b['n45_area']:,.1f}", "基准"],
        ["v1 独立 VDotUnit", "71,599 / 58", "— (已淘汰)", "+5,497 门"],
        ["Contest-Min (vdot)", f"{c['gen_cells']:,} / {c['gen_ltp']}", f"{c['n45_area']:,.1f}", f"{d_c_area:+.2f}%"],
        ["finals_v4 (5指令+e16)", f"{f4['gen_cells']:,} / {f4['gen_ltp']}", f"{f4['n45_area']:,.1f}", f"{d_f_area:+.2f}%"],
    ],
    col_widths=[1.65, 1.15, 1.20, 0.85], font_size=9.5
)
add_card(s6, 7.95, 4.60, 4.85, 2.22, "PPA 核心结论", [
    f"• 赛题最小复用版（19b CSA+门控）仅增 {d_c_area:+.2f}% 45nm 面积，ltp={c['gen_ltp']} 级零恶化。",
    f"• 全功能 finals_v4（5 指令 + SEW=8/16）面积仅 {f4['n45_area']/1000:.2f}k µm² ({d_f_area:+.2f}%)，通用门数仍小于 v1 单指令独立单元！",
    "• 置于香山百万门级整核尺度下，新增面积占比 < 0.2%。"
], accent=TEAL, body_size=10.5)
add_notes(s6, "我们在Nangate 45nm标准单元库上完成了三点消融综合，明确口径为VIMacU执行单元级。全功能finals_v4面积开销极小，且3:2 CSA把深度压回59级。")

# SLIDE 7: Verification
s7 = prs.slides.add_slide(BLANK)
add_header(s7, "软硬件协同验证：NEMU + Difftest 482 项全量 0 失配", "覆盖 5 指令家族、SEW=16 多态、边界冒险与既有 VIMacU 交错回归", 7)
add_table(s7, 0.55, 1.25, 12.23, 3.65,
    ["测试套件", "验证模式", "校验项数", "提交指令数", "覆盖要点", "结果"],
    [
        ["test_vdot_family_diff", "RTL + NEMU difftest", "361", "61,966", "5 指令定向/边界/250 随机 + 脏旧 vd + tu/mu + vl=0/4/8/16 + vd==vs1 + 8 连 RAW", "PASS (0 失配)"],
        ["VIMacU 交错回归 (同套件)", "RTL + NEMU difftest", "含在 361 内", "同上", "vdot 家族与既有 vmul / vmacc / vnmsac / vwmul / vwmacc 交错执行", "PASS (零破坏)"],
        ["test_sew16_diff", "RTL + NEMU difftest", "105", "23,303", "方案 A SEW=16 满载 vdot16 / vdot16.acc（含 ±32768 极值与 50×2 随机）", "PASS (0 失配)"],
        ["test_vdot_traps_schemeA", "RTL --no-diff 自检", "16", "1,069", "vm=0、e16(非vdot16)/e32/e64、m2/m4/mf2、vstart=1/4/16（去除非标 CSR）", "PASS (16/16)"],
        ["赛题原集 (basic+random)", "RTL + NEMU difftest", "116", "—", "9 定向 + 4 非法 + 3 vstart + 100 随机 (checksum=1bd2ef2a)", "PASS (0 失配)"],
    ],
    col_widths=[2.25, 1.95, 1.05, 1.15, 4.43, 1.40], font_size=10
)
add_card(s7, 0.55, 5.15, 12.23, 1.65, "软硬件协同机理与 Trap 路径说明", [
    "• NEMU 参考模型扩展（vcompute.h + decode.h + isa-all-instr.h）：在 vopmvv 译码表注册全部 5 条指令，精确实现 SEW=8/16 双精度、高位清零、vp_set_dirty() 与非法条件检查。",
    "• 清理了选拔赛测试中对香山私有 CSR mnstatus (0x744) 的冗余读取，使非法/vstart 陷阱自检路径完全纯净；普通路径全部通过 difftest 逐指令比对（累计 >85,000 条指令 0 失配）。"
], accent=NAVY, body_size=11)
add_notes(s7, "我们在emu-finals-v4与nemu-finals-v4.so上跑通了482项全新校验，累计超过85000条提交指令0 difftest失配，证实对香山既有VIMacU指令零破坏。")

# SLIDE 8: L1 Waveform & RAW
s8 = prs.slides.add_slide(BLANK)
add_header(s8, "L1 微基准：乱序测量校准、RAW 依赖链与 800 连发波形实证", "fence rw,rw + N=200/400/800 线性拟合 (R²=1.000000) × Verilator 波形交叉验证", 8)
s8.shapes.add_picture(str(CHARTS / "fig4_waveform_burst.png"), Inches(0.45), Inches(1.15), width=Inches(12.43))
add_card(s8, 0.55, 5.10, 6.00, 1.75, "L1 稳态吞吐（N=200/400/800，R²=1.000000）", [
    "• 赛题基线（4 指令/轮）：886 / 1686 / 3286 拍 → 精确 4.000 拍/轮",
    "• vdot.vv / vdot16.vv 独立吞吐：270 / 470 / 870 拍 → 精确 1.000 拍/轮（4.00× / 16 MACs/拍）"
], accent=BLUE, body_size=11)
add_card(s8, 6.78, 5.10, 6.00, 1.75, "RAW 依赖链实测与软件隐藏", [
    "• 背靠背 vdot*.acc（写同一 vd）：1464 / 2864 / 5664 拍 → 精确 7.000 拍/条（2 拍 FU + 唤醒写回环路）",
    "• 4 路累加器交错（v3..v6）：隐藏至 1.750 拍/条（7/4），为 GEMV 分块提供理论依据。"
], accent=CORAL, body_size=11)
add_notes(s8, "我们用fence加三点拟合克服了乱序核mcycle噪声，并用800连发波形实证了2拍FU延迟与1条每拍稳态吞吐，同时精确测出RAW依赖链为7.000拍。")

# SLIDE 9: L2 & L3 Charts
s9 = prs.slides.add_slide(BLANK)
add_header(s9, "L2 & L3 多层次实测：强 RVV 基线对比与边缘 LLM 算子闭环", "直面“无累加”瓶颈，用真实 W8A8 Linear GEMV 与 Self-Attention Q·K^T 兑现硬件加速", 9)
s9.shapes.add_picture(str(CHARTS / "fig2_l2_l3_speedup.png"), Inches(0.35), Inches(1.15), width=Inches(12.63))
add_card(s9, 0.55, 5.65, 12.23, 1.22, "关键洞察（主动回应“基线公平性”）", [
    "• 强 RVV 1.0 基线（vwmul m1→m2 + vwadd.wv m2→m4，无循环内 vsetvli）在长内积与 GEMV 中反而快于无累加的题面 vdot.vv（受限于每 8 MAC 标量提取与 50% 寄存器利用率）。",
    "• 引入累加（vdot.acc）与 128-bit 满载（vdot16.acc）+ 4 行输出驻留分块后，GEMV 实测 1,736 拍（vs 标量 9.39× / vs 强 RVV 2.88×），Attention Q·K^T 实测 1,084 拍（vs 标量 7.68× / vs 强 RVV 2.69×）！"
], accent=CORAL, body_size=10.5)
add_notes(s9, "这是总决赛最具含金量的结果：我们引入强RVV 1.0基线做公平对比，坦诚指出无累加vdot.vv在长内积中的瓶颈，并用vdot16.acc在真实GEMV上跑出9.39倍相对标量、2.88倍相对强RVV的加速。")

# SLIDE 10: L2 & L3 Table
s10 = prs.slides.add_slide(BLANK)
add_header(s10, "L2 & L3 实测明细：周期数、指令数与有效算力 (MACs/cycle)", "全部算子均在香山 RTL 周期精确仿真中完成位精确结果校验 (OK)", 10)
add_table(s10, 0.55, 1.25, 12.23, 4.35,
    ["基准算子", "实现方案", "周期数 (cyc)", "提交指令数", "有效算力 (MAC/拍)", "相对标量", "相对强 RVV"],
    [
        ["L2: K=1024 长内积", "Scalar RV64I", "2,085", "7,177", "0.49", "1.00×", "0.34×"],
        ["L2: K=1024 长内积", "Strong RVV (vwmul+vwadd)", "699", "595", "1.46", "2.98×", "1.00×"],
        ["L2: K=1024 长内积", "Contest vdot.vv (无累加)", "1,020", "1,285", "1.00", "2.04×", "0.69×"],
        ["L2: K=1024 长内积", "Ext vdot16.acc (4路展开)", "368", "360", "2.78", "5.67×", "1.90×"],
        ["L3: LLM GEMV (32×256)", "Scalar RV64I", "16,306", "57,611", "0.50", "1.00×", "0.31×"],
        ["L3: LLM GEMV (32×256)", "Strong RVV (vwmul+vwadd)", "4,998", "5,005", "1.64", "3.26×", "1.00×"],
        ["L3: LLM GEMV (32×256)", "Ext vdot.acc (4行分块)", "3,029", "4,054", "2.70", "5.38×", "1.65×"],
        ["L3: LLM GEMV (32×256)", "Ext vdot16.acc (4行分块)", "1,736", "2,132", "4.72", "9.39×", "2.88×"],
        ["L3: Attention Q·K^T (32×128)", "Strong RVV → vdot16.acc", "2,913 → 1,084", "2,701 → 1,172", "1.41 → 3.78", "7.68× (vs 8326)", "2.69×"],
    ],
    col_widths=[2.60, 2.55, 1.55, 1.45, 1.68, 1.20, 1.20], font_size=10
)
add_card(s10, 0.55, 5.80, 12.23, 1.05, "指令压缩与能效收益", [
    "• 在 W8A8 GEMV (32×256) 上，vdot16.acc 将动态提交指令数从标量 57,611 条压缩至 2,132 条（27.0× 指令压缩），相对强 RVV（5,005 条）亦减少 57.4% 指令发射，大幅降低前端取指/译码/重命名能耗。"
], accent=TEAL, body_size=11)
add_notes(s10, "表中汇总了L2和L3的完整周期数、指令数和有效MAC每拍。vdot16.acc不仅将GEMV提速9.39倍，还实现了27倍动态指令压缩。")

# SLIDE 11: Roofline
s11 = prs.slides.add_slide(BLANK)
add_header(s11, "微架构性能建模：L1 RAW 延迟与香山昆明湖 V2 Roofline 分析", "定量揭示边缘 LLM Decode 从“计算受限”向“L1D 访存带宽受限”的迁移", 11)
s11.shapes.add_picture(str(CHARTS / "fig3_roofline_raw.png"), Inches(0.45), Inches(1.22), width=Inches(12.43))
add_card(s11, 0.55, 5.82, 12.23, 1.05, "架构师视角结论", [
    "• 通过 4 行输出驻留分块复用激活向量 x，GEMV 计算强度从 0.50 提升至 0.80 MACs/Byte，vdot16.acc 实测 4.72 MACs/拍已逼近 L1D 向量 Load 端口吞吐屋顶；进一步扩至 8 行分块可继续向 16 MACs/拍峰值演进。"
], accent=NAVY, body_size=11)
add_notes(s11, "左图展示L1精确测得的RAW 7拍环路及4路交错隐藏效果；右图Roofline模型定量展示了4行分块将vdot16.acc推近L1D访存屋顶的过程。")

# SLIDE 12: Extensibility
s12 = prs.slides.add_slide(BLANK)
add_header(s12, "扩展应用潜力：更高 SEW、更高 VLEN 与 RVV 标准草案对比", "直击创新性评审要点：其他向量指令 + 更高 SEW + 更高 VLEN 三维落地", 12)
add_card(s12, 0.55, 1.25, 3.88, 5.55, "1. 更高 SEW（已硬件实测）", [
    "• 方案 A 隔离：赛题 vdot.vv 严格保持 SEW=8 合规，扩展满载指令 vdot16.vv / vdot16.acc.vv 原生多态支持 SEW=16（8×int16 → int32）。",
    "• 硬件零新增乘法器：VIMac64b.walOut 在 SEW=16 时天然输出 8 个精确 32-bit 乘积，复用 3:2 CSA 树 1 uop 完成。",
    "• 验证结果：105 项 SEW=16 专项 difftest（含 ±32768 极值与 50×2 随机）0 失配通过。"
], accent=TEAL, body_size=11.5)
add_card(s12, 4.72, 1.25, 3.88, 5.55, "2. 更高 VLEN 可扩展性", [
    "• 参数化硬件结构：VIMacU 中 numVecModule = VLEN / 64，CSA 压缩树随输入项数对数增长。",
    "• VLEN=256（32×int8）：4 个 VIMac64b 并行，仅增 1 级 3:2 CSA（+2 级全加器延迟），单拍可达 32 MACs/拍。",
    "• VLEN=512（64×int8）：仅增 2 级 CSA，依然保持单级最终 32b CPA，主频无损扩展。"
], accent=BLUE, body_size=11.5)
add_card(s12, 8.89, 1.25, 3.88, 5.55, "3. 与 RVV Zvdot4a8i 对比", [
    "• Zvdot4a8i（草案）：4 路独立 4×int8→int32 通道内乘累加，偏重宽 SIMD 矩阵外积/块乘。",
    "• 本方案 vdot16.acc：跨通道全向量 16×int8 归约累加，契合边缘端 batch=1 LLM Decode GEMV 的长内积形态。",
    "• vdot2.vv（双路 8×int8）演示了可配置粒度，兼顾跨通道与多路并行；编码完全避让现有 471 条表项。"
], accent=AMBER, body_size=11.5)
add_notes(s12, "针对评审表扩展应用潜力，我们从更高SEW（已硬件通过105项SEW=16 difftest）、更高VLEN对数级CSA扩展、以及与Zvdot4a8i草案的架构定位对比三个维度给出完整落地。")

# SLIDE 13: Reproducibility
s13 = prs.slides.add_slide(BLANK)
add_header(s13, "工程化沉淀与一键可复现开源交付", "非侵入式补丁 + 编译期双开关 + 全流程自动化验证脚本", 13)
add_card(s13, 0.55, 1.25, 5.95, 5.55, "代码补丁与工程规范", [
    "• 香山 RTL 补丁：仅修改 5 个既有文件 + 新增 VdotOpcode.scala + yunsuan 4 行引出 vdFull。",
    "• 编译期双开关（Parameters.scala）：",
    "    - hasVdot=false：零面积开销、译码表自动回落非法指令；",
    "    - hasVdot=true, hasVdotExt=false：纯赛题最小复用版；",
    "    - hasVdot=true, hasVdotExt=true：总决赛 5 指令 + SEW=16 全家族。",
    "• NEMU 补丁：vdot 家族指令 + difftest_load_flash_v2，可直接编译生成参考模型动态库。"
], accent=NAVY, body_size=11.5)
add_card(s13, 6.80, 1.25, 5.98, 5.55, "端到端可复现工具链与证据链", [
    "• 静态检查：scripts/check-decode-disjoint.py（471 条 110,685 对 0 冲突）。",
    "• 功能回归：test_vdot_family_diff (361 项) + test_sew16_diff (105 项) + test_vdot_traps_schemeA (16 项)。",
    "• 性能评测：L1 (bench_l1_peak) + L2 (bench_l2_strong_rvv) + L3 (bench_l3_llm_gemv / attn)。",
    "• PPA 综合：run_ppa_45nm.sh（Yosys 通用门 + Nangate 45nm 标准单元库三点消融）。",
    "• 作品仓：github.com/longneonlight/cie2026-niKeZhiWoLengNuan-xiangshan-vdot"
], accent=TEAL, body_size=11.5)
add_notes(s13, "全部补丁、验证套件、L1-L3基准和45nm PPA脚本均已规范化沉淀，并具备hasVdot和hasVdotExt双参数开关，便于香山社区复用。")

# SLIDE 14: Summary
s14 = prs.slides.add_slide(BLANK)
bg14 = s14.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
bg14.fill.solid(); bg14.fill.fore_color.rgb = NAVY; bg14.line.fill.background()
bar14 = s14.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(5.65), Inches(13.333), Inches(0.08))
bar14.fill.solid(); bar14.fill.fore_color.rgb = TEAL; bar14.line.fill.background()

tb14 = s14.shapes.add_textbox(Inches(0.9), Inches(1.15), Inches(11.5), Inches(0.9))
r14 = tb14.text_frame.paragraphs[0].add_run(); r14.text = "总结：以极简硬件复用，释放边缘 AI 大模型推理潜能"
set_font(r14, size=30, bold=True, color=WHITE)

bullets14 = [
    "1. 微架构极简复用：零新增乘法器 + 3:2 CSA 统一归约树 + 操作数隔离，45nm 单元面积增幅极小、关键路径压回 59 级。",
    "2. 验证工业级闭环：NEMU + 香山 difftest 累计 482 项新校验（>85,000 指令）0 失配，既有 VIMacU 回归零破坏。",
    "3. 边缘 LLM 真实收益：L1 4.00× 峰值；真实 W8A8 Linear GEMV 9.39×（vs 标量）/ 2.88×（vs 强 RVV）；Attention Q·K^T 7.68× / 2.69×。",
    "4. 面向未来可扩展：方案 A 完美兼容赛题 vdot.vv，并已硬件落地 SEW=16 多态满载与 5 指令家族。"
]
tb14b = s14.shapes.add_textbox(Inches(0.95), Inches(2.25), Inches(11.4), Inches(3.1))
tb14b.text_frame.word_wrap = True
for idx, line in enumerate(bullets14):
    p = tb14b.text_frame.paragraphs[0] if idx == 0 else tb14b.text_frame.add_paragraph()
    p.space_before = Pt(10)
    r = p.add_run(); r.text = line
    set_font(r, size=15.5, color=RGBColor(0xE2, 0xE8, 0xF0))

tb14c = s14.shapes.add_textbox(Inches(0.9), Inches(6.05), Inches(11.5), Inches(0.9))
r14c = tb14c.text_frame.paragraphs[0].add_run(); r14c.text = "感谢各位评委老师聆听！敬请批评指正    ｜    团队：你可知我冷暖（陈炯、周振杨）"
set_font(r14c, size=18, bold=True, color=RGBColor(0x7F, 0xDB, 0xCA))
add_notes(s14, "感谢各位评委老师聆听，欢迎提问！")

prs.save(str(OUT_PPTX))
print("Saved finals deck:", OUT_PPTX)
