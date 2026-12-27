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

REPO_ROOT = Path(__file__).resolve().parent.parent
CHARTS = REPO_ROOT / "charts"
OUT_PPTX = REPO_ROOT / "deck" / "CIE2026-vdot-你可知我冷暖-总决赛答辩.pptx"
OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)

ppa_json = REPO_ROOT / "evidence" / "ppa5_3pt.json"
if ppa_json.exists():
    PPA = json.loads(ppa_json.read_text(encoding="utf-8"))
else:
    PPA = {
        "baseline":    {"gen_cells": 63768, "gen_ltp": 58, "n45_cells": 71725, "n45_area": 81328.170, "abc_delay_ps": 1516.96, "fmax_mhz": 659.2, "opensta_overall_ns": 2.1573},
        "contest_min": {"gen_cells": 64994, "gen_ltp": 58, "n45_cells": 73257, "n45_area": 82517.988, "abc_delay_ps": 1643.54, "fmax_mhz": 608.4, "opensta_overall_ns": 2.8747},
        "finals_v7":   {"gen_cells": 67336, "gen_ltp": 58, "n45_cells": 77166, "n45_area": 86364.614, "abc_delay_ps": 1689.23, "fmax_mhz": 592.0, "opensta_overall_ns": 3.0341},
        "finals_v8":   {"gen_cells": 67343, "gen_ltp": 58, "n45_cells": 75380, "n45_area": 85082.760, "abc_delay_ps": 1569.17, "fmax_mhz": 637.3, "opensta_overall_ns": 2.2861},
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
        is_hl = (i == len(rows) - 1 and ("vdot16" in str(row[0]) or "finals_v8" in str(row[0]) or "stories260K" in str(row[0])))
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
    "• 边缘端 Decode 阶段以 batch=1 向量-矩阵乘（GEMV）为主，核心是大量高密度 int8 点积；片上驻留/Prefill/小块 Attention 场景下计算侧瓶颈显著（注：后文 L2/L3 为 L1 热 Cache 计算侧上限，未含片外 DRAM 带宽）。",
    "• 现有 RVV 1.0 需用 vwmul + vwadd.wv / vwredsum 多条指令组合，指令发射与 vsetvli 切换开销显著。"
], accent=BLUE)
add_card(s2, 6.80, 1.25, 5.98, 2.45, "我们的设计目标与四大核心亮点", [
    "• 100% 合规赛题基石：精确实现 vdot.vv（0xFA20A1D7，SEW=8，固定 8 元素 int8，高位清零）。",
    "• 零新增乘法器：复用香山 VIMacU 双 64×64 Booth 阵列 + 3:2 CSA 统一归约树 + 操作数隔离。",
    "• 面向真实 LLM 扩展（方案 A）：扩展 vdot.acc / vdot16 / vdot16.acc / vdot2 与 SEW=16 多态支持。",
    "• 全栈闭环验证：2 套核内 lock-step difftest (88,199 指令 0 失配，480 断言) + 105 万次 RTL 随机 + GNU binutils + 操作数隔离翻转率实测。"
], accent=TEAL)
add_kpi(s2, 0.55, 4.15, 2.85, 1.85, "0 颗 / +4.62%", "新增乘法器 / 45nm FU 面积", "ltp=58, ABC +3.44%, OpenSTA -24.7%", TEAL)
add_kpi(s2, 3.68, 4.15, 2.85, 1.85, "2.12×→2.66×", "GEMV 4KB→128KB 同4行", "超L1D冷权重达 5.91 MAC/拍", BLUE)
add_kpi(s2, 6.80, 4.15, 2.85, 1.85, "1.77× / 2.02×", "真实5层 stories260K 加速", "同4行/8行 vs RVV, Once upon OK", CORAL)
add_kpi(s2, 9.93, 4.15, 2.85, 1.85, "Z3 + 105万 + 88k", "形式化 + 单元随机 + 全核", "12/12 UNSAT + DefaultConfig 0失配", NAVY)
add_notes(s2, "点积在边缘LLM推理中占70%以上算力。我们的目标是零新增乘法器复用香山VIMacU，兼顾赛题合规与真实LLM算子加速。")

# SLIDE 3: Semantics & Conflict-Free Encoding
s3 = prs.slides.add_slide(BLANK)
add_header(s3, "指令语义规范与 471 项译码无冲突穷举证明", "严格遵守赛题 vdot.vv 语义，方案 A 隔离扩展家族", 3)
add_table(s3, 0.55, 1.25, 12.23, 3.25,
    ["指令助记符", "funct6 (OPMVV, vm=1)", "示例机器码 (v3,v2,v1)", "支持 SEW (方案 A)", "语义与用途", "vdRen / 旧 vd"],
    [
        ["vdot.vv (赛题标准)", "111110 (0x3E)", "0xFA20A1D7", "严格 SEW=8", "自定义归约：8×int8→vd[31:0]，忽略 vl/vta/vma，高位清零", "F (零假依赖)"],
        ["vdot.acc.vv (扩展)", "111001 (0x39)", "0xE620A1D7", "SEW=8", "8×int8 累加：vd[31:0] += dot8，忽略 vl/vta/vma，高位清零", "T (读旧 vd)"],
        ["vdot16.vv (扩展)", "101110 (0x2E)", "0xBA20A1D7", "SEW=8 / SEW=16", "满载 VLEN=128：16×int8 或 8×int16 点积（funct3 避让）", "F (零假依赖)"],
        ["vdot16.acc.vv (扩展)", "010110 (0x16)", "0x5A20A1D7", "SEW=8 / SEW=16", "满载累加：16×int8 或 8×int16，面向 LLM GEMV", "T (读旧 vd)"],
        ["vdot2.vv (扩展)", "010101 (0x15)", "0x5620A1D7", "SEW=8", "双路独立 8×int8 → vd[63:0]（funct6+funct3 0 冲突）", "F (零假依赖)"],
    ],
    col_widths=[2.2, 1.85, 1.85, 1.65, 3.33, 1.35], font_size=10.5
)
add_card(s3, 0.55, 4.78, 5.95, 2.05, "工程排坑：从编码冲突到 110,685 对穷举证明", [
    "• 初版曾误选 0xC220A1D7，与 RVV 1.0 vwaddu.vv 发生静态译码冲突。",
    "• 编写 check-decode-disjoint.py 对香山 VecDecoder 全部 471 条 BitPat（含 Rocket-Chip 与 Zvbb）两两穷举 110,685 对，实证 0 处重叠。",
    "• 双编译期开关 hasVdot / hasVdotExt：关闭时自动摘除译码表项（落回非法指令）。"
], accent=CORAL)
add_card(s3, 6.80, 4.78, 5.98, 2.05, "软件与工具链：通用宏 + GNU Binutils 2.42 原生支持", [
    "• 通用内联宏 vdot_intrinsics.h 支持 v0..v31 任意向量寄存器，已在全部 L2/L3 与 W8A8 整数代理微层基准中启用。",
    "• 提交 GNU binutils 2.42 补丁（binutils-2.42-vdot.diff），as-new 原生汇编 vdot.vv v3,v2,v1 → 0xfa20a1d7，objdump -d 直接反汇编 W8A8 代理微层 ELF 为 vdot16.acc.vv。",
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
add_header(s5, "微架构深度优化：Baugh-Wooley 19b 偏置、58 级保持与乱序排错", "v1 (+5,497 门) → v3 (70级) → v4 (59级) → v6 → v7 → finals_v8：严格 58 级 (+0) & +4.62% 面积 & vdFull 直出", 5)
add_card(s5, 0.55, 1.25, 3.88, 5.55, "1. 共享主 CSA + Baugh-Wooley 19b 极简", [
    "• 问题暴露：v3 串行 CPA 恶化至 70 级；v4 并列 3 棵 CSA 树仍有 +1 级（59 级）；v6 32b 高半区存在 13 位符号扩展冗余。",
    "• v6/v7 极简重构：主 32b CSA 共享 SEW=8 低半区与 SEW=16（oldVd 并入 9→6）；高半区 Baugh-Wooley 符号翻转（偏置项上限 49,152，8×49,152=393,216 < 2¹⁹，0 溢出），-2¹⁸ 经 14b accHiDec 折叠；v8 仅 1 行改 vdFull 直出切断 S2 舍入链。",
    "• 单级输出 Mux + v8 vdFull 直出：既有 mgu 仅过 2:1 Mux（58 级 +0），v8 直连 walOut 切断 S2 舍入链。"
], accent=CORAL, body_size=10.6)
add_card(s5, 4.72, 1.25, 3.88, 5.55, "2. 操作数隔离翻转率实测 & 零破坏", [
    "• Verilator 监控 vdot 内部 82 线 (1,917 bit，真实 vmul/vmacc/vwmul，全工作负载 OUT_DIFF=0)：非 vdot RVV 无效翻转 100.00% 消除 (41.07% → 0.00%)；8 元素 vdot.acc 高半区 19b 树 100.00% 消除；10% vdot16.acc + 90% RVV 混合净降 78.82%。",
    "• 内部操作码零侵入：VdotOpcode 低 3 位取空闲 111、format=0，确定走 plain vmul 分支。",
    "• 仅改 yunsuan 4 行（引出只读端口 io.vdFull := walOut），对既有向量指令零改动。"
], accent=TEAL, body_size=10.4)
add_card(s5, 8.89, 1.25, 3.88, 5.55, "3. 香山乱序核真实排错亮点", [
    "• vdRen vs isDependOldVd 静默坑：香山是否读旧 vd 由 VecDecoder.vdRen 与 DecodeUnit.isDependOldVd 双处共同决定。",
    "• vdot.vv 置 vdRen=F 消除假依赖与冗余 VRF 读；而 vdot.acc / vdot16.acc 必须同时置 vdRen=T 并在 isDependOldVd 注册，否则重命名静默丢失旧 vd。",
    "• difftest_load_flash_v2 补丁（+34 行）：解决香山与 NEMU 启动阶段 flash 镜像同步问题。"
], accent=BLUE, body_size=11.5)
add_notes(s5, "这一页总结三项最硬核的微架构工程细节：finals_v7用Baugh-Wooley 19位无符号高半区CSA加并行14位accHiDec偏置将组合面积大幅压缩且严格保持原版58级、操作数隔离抑制非vdot无效翻转、以及解决香山乱序核isDependOldVd静默丢失旧vd的坑。")

# SLIDE 6: 45nm PPA + OpenSTA (4-point apples-to-apples perfVec-stripped!)
s6 = prs.slides.add_slide(BLANK)
add_header(s6, "45nm Nangate45 同口径 PPA 与 OpenSTA 时序突破 (finals_v8)", "vdFull(63,0) 直出切断 S2 假关键路径：OpenSTA S2 3.034→2.286 ns (-24.7%, 综合后非签核)，面积 +4.62%，ABC +3.44%", 6)
if (CHARTS / "fig5_ppa_45nm.png").exists():
    s6.shapes.add_picture(str(CHARTS / "fig5_ppa_45nm.png"), Inches(0.38), Inches(1.22), width=Inches(7.35))
b = PPA["baseline"]; c = PPA["contest_min"]; f7 = PPA["finals_v7"]; f8 = PPA["finals_v8"]
d_c_area = (c["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
d_7_area = (f7["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
d_8_area = (f8["n45_area"] - b["n45_area"]) / b["n45_area"] * 100.0
add_table(s6, 7.88, 1.22, 4.92, 3.45,
    ["VIMacU (perfVec 裁剪)", "45nm 面积 (µm²)", "ABC 延迟", "OpenSTA S2"],
    [
        ["Baseline (原版)", f"{b['n45_area']:,.0f} (58级)", f"{b['abc_delay_ps']/1000:.3f}ns", f"{b['opensta_overall_ns']:.3f}ns [63]"],
        ["Contest-Min (19-bit)", f"{c['n45_area']:,.0f} ({d_c_area:+.2f}%)", f"{c['abc_delay_ps']/1000:.3f}ns", f"{c['opensta_overall_ns']:.3f}ns [18]"],
        ["finals_v7 (旧 io.vd)", f"{f7['n45_area']:,.0f} ({d_7_area:+.2f}%)", f"{f7['abc_delay_ps']/1000:.3f}ns", f"{f7['opensta_overall_ns']:.3f}ns [31]"],
        ["finals_v8 (vdFull直出)", f"{f8['n45_area']:,.0f} ({d_8_area:+.2f}%)", f"{f8['abc_delay_ps']/1000:.3f}ns", f"{f8['opensta_overall_ns']:.3f}ns [63]"],
    ],
    col_widths=[1.52, 1.32, 0.90, 1.18], font_size=8.4
)
add_card(s6, 7.88, 4.78, 4.92, 2.08, "OpenSTA 精准定位 + 1 行代码零代价降延迟/降面积", [
    "• 根因：v7 低半区误经 VIMac64b 内部 Adder_chain_rnd/vdFixP，拖长 S2 至 3.034 ns。",
    "• 修复：改为直出 walOut (io.vdFull(63,0))，S2 重回原版 res[63] (2.286 ns, 较 v7 -24.7%, 较基线 +5.97%)；ABC 仅 +3.44%，面积 +4.62% (0 新 DFF)；无 Tcl/netlist Error（2.0ns 未收敛 WNS -0.46ns，仅供相对评估）。"
], accent=TEAL, body_size=9.1)
add_notes(s6, "通过OpenSTA分阶段时序剖析，我们定位到v7的S2延迟飙升至3.034ns是因为低半区误经了VIMac64b内部舍入进位链；改为直接从walOut寄存器io.vdFull(63,0)抽头后，OpenSTA延迟直降至2.286ns、关键路径重回原版res[63]，ABC延迟增量从+11.36%压至+3.44%，面积同步再省1282平方微米，仅增+4.62%且0新增DFF。")

# SLIDE 7: Verification
s7 = prs.slides.add_slide(BLANK)
add_header(s7, "多层次验证闭环：DefaultConfig 全核 + 105 万随机 + Z3 形式化证明", "全部实测自完整 DefaultConfig (含4切片L3) emu-finals-v8，0 失配 / 0 反例", 7)
add_table(s7, 0.55, 1.25, 12.23, 3.85,
    ["测试套件", "验证模式", "自检 / 样本数", "提交指令数", "覆盖要点", "结果"],
    [
        ["test_vdot_family_diff", "DefaultConfig 锁步 difftest", "370 断言", "63,286", "5 指令定向/300 随机 + 0x00014080 CSA 反例 + 0x3FFFF/0x40000 借位 + vd==vs1==vs2 + VIMacU 交错", "PASS (0 失配)"],
        ["test_sew16_diff", "DefaultConfig 锁步 difftest", "110 断言", "24,913", "SEW=16 满载（含 -32768*-32768、vl=0/4、tu/mu、vd==vs1、8 连 RAW、50×2 随机）", "PASS (0 失配)"],
        ["prove_vdot_z3.py", "Z3 QF_BV 形式化等价证明", "12 定理 + 2 故障注入", "算术模型定义域", "算术数据通路模型对 ISA 规格等价：19b 零进位丢失 + -2^18 抵消 + 7 模式（给定 8×int16 乘积值域）", "UNSAT 12/12"],
        ["sim_1m_random_vimacu", "Verilator RTL 单元随机", "1,050,000 向量", "—", "VIMacU-finals-v8 全部 7 种合法 (op, sew) 各 15 万次随机向量逐比特比对 + 翻转率复验", "PASS (0 失配)"],
        ["test_vdot_traps_clean", "DefaultConfig --no-diff", "16 陷阱", "1,002", "vm=0、e16(非vdot16)/e32/e64、m2/m4/mf2、vstart=1/4/16（精确触发 mcause=2）", "PASS (16/16)"],
        ["decode-disjoint-v8", "静态译码穷举 + 草案校验", "471 条 / 110,685 对", "—", "VecDecoder 内部 0 重叠 + Zvdot4a8i 草案 0 重叠（注：与 xtheadvector 互斥）", "PASS (0 冲突)"],
    ],
    col_widths=[2.15, 2.00, 1.45, 1.05, 4.23, 1.35], font_size=8.9
)
add_card(s7, 0.55, 5.25, 12.23, 1.55, "形式化证明 + 完整 DefaultConfig + GNU Binutils 2.42 工具链闭环", [
    "• 核内 2 套程序 lock-step difftest（88,199 指令 0 失配，480 断言）+ 105 万次 VIMacU-v8 单元随机 0 失配 + Z3 12/12 算术数据通路模型形式化证明（故障注入 2/2 检出）。",
    "• 配套标准 git diff -p1 格式 GNU binutils 2.42 补丁（binutils-2.42-vdot.diff），支持 5 条指令原生汇编与反汇编。"
], accent=NAVY, body_size=10.4)
add_notes(s7, "我们在完整DefaultConfig含4切片L3的emu-finals-v8上跑通了88199条锁步difftest指令零失配与16项陷阱自检，VIMacU-v8通过105万次单元随机，并用Z3形式化证明了19位偏置CSA在算术模型定义域无任何反例。")

# SLIDE 8: L1 Waveform & RAW
s8 = prs.slides.add_slide(BLANK)
add_header(s8, "L1 微基准：乱序测量校准、RAW 依赖链与 800 连发波形实证", "fence rw,rw + N=200/400/800 线性拟合 (R²=1.000000) × Verilator 波形交叉验证", 8)
s8.shapes.add_picture(str(CHARTS / "fig4_waveform_burst.png"), Inches(0.97), Inches(1.10), width=Inches(11.40))
add_card(s8, 0.55, 5.10, 6.00, 1.75, "L1 稳态吞吐（N=200/400/800，R²=1.000000）", [
    "• 自建 4 指令朴素参考环（2×vsetvli+vwmul+vwredsum）：886 / 1686 / 3286 拍 → 4.000 拍/轮",
    "• vdot.vv / vdot16.vv 独立吞吐：270 / 470 / 870 拍 → 精确 1.000 拍/轮（4.00× / 16 MACs/拍）"
], accent=BLUE, body_size=11)
add_card(s8, 6.78, 5.10, 6.00, 1.75, "RAW 依赖链实测与软件隐藏", [
    "• 背靠背 vdot*.acc（写同一 vd）：1464 / 2864 / 5664 拍 → 精确 7.000 拍/条（2 拍 FU + 唤醒写回环路）",
    "• 4 路累加器交错（v3..v6）：隐藏至 1.750 拍/条（7/4），为 GEMV 分块提供理论依据。"
], accent=CORAL, body_size=11)
add_notes(s8, "我们用fence加三点拟合克服了乱序核mcycle噪声，并用800连发波形实证了2拍FU延迟与1条每拍稳态吞吐，同时精确测出RAW依赖链为7.000拍。")

# SLIDE 9: L2 & L3 Charts
s9 = prs.slides.add_slide(BLANK)
add_header(s9, "L2 & L3 多层次实测：强 RVV 基线对比与边缘 LLM 算子闭环", "直面“无累加”瓶颈，用 W8A8 Linear GEMV 与 Self-Attention Q·K^T 微基准兑现硬件加速", 9)
s9.shapes.add_picture(str(CHARTS / "fig2_l2_l3_speedup.png"), Inches(0.35), Inches(1.15), width=Inches(12.63))
add_card(s9, 0.55, 5.65, 12.23, 1.22, "完整 DefaultConfig (emu-finals-v8) 实测：GEMV 冷热访存曲线 + 真实 5 层 stories260K Transformer", [
    "• L2 K=1024 同 4 路强 RVV 领先 1.60×；GEMV 从 4KB 热 L1D 到 128KB 超 L1D 冷权重同 4 行加速比从 2.12× 稳步升至 2.66× (5.91 MAC/拍)。",
    "• 真实 5 层 stories260K（含真 FP32 RMSNorm+RoPE+Causal Softmax+SwiGLU，512 词表）：同 4 行 1.77× / 8 行 2.02× vs 4 行强 RVV，生成 \"Once upon\"（最终步 512 维 logits 与 RVV 逐比特一致，两词与 Python Q8 一致）！"
], accent=CORAL, body_size=9.6)
add_notes(s9, "全部基准在完整DefaultConfig整核实测，GEMV冷热跨级实测同4行最高2.66倍，真实5层stories260K大模型含真RMSNorm、RoPE、Softmax和SwiGLU，同4行达1.77倍、8行达2.02倍且512维logits逐比特一致。")

# SLIDE 10: L2 & L3 Table
s10 = prs.slides.add_slide(BLANK)
add_header(s10, "L2 & L3 完整 DefaultConfig 实测明细：含冷热访存拐点与真实 stories260K", "完整 DefaultConfig (含 4 切片 L3) 实测，逐行标明 [v7] / [v8] 版本，全部参考校验通过 (OK)", 10)
add_table(s10, 0.55, 1.22, 12.23, 4.50,
    ["基准算子 (DefaultConfig)", "实现方案", "周期数 (cyc)", "提交指令数", "有效算力/备注", "相对标量", "相对 4 行强 RVV"],
    [
        ["[v7] L2: K=1024 长内积", "4路强RVV → 4路 vdot16.acc", "586 → 366", "456 → 360", "1.75 → 2.80 MAC/拍", "5.70×", "1.60×"],
        ["[v7] L3: GEMV 热 L1D (32×256)", "4行强RVV → 4行 / 8行 vdot16.acc", "3,654 → 1,623 / 1,407", "2,952 → 2,146 / 1,953", "2.24 → 5.05 / 5.82", "9.83× / 11.34×", "2.25× / 2.60×"],
        ["[v8] L3: GEMV 冷权重 64KB (64×1K)", "4行强RVV → 4行 / 8行 vdot16.acc", "29,664 → 11,314 / 11,604", "24,011 → 17,803 / 15,206", "2.21 → 5.79 / 5.65", "—", "2.62× / 2.56×"],
        ["[v8] L3: GEMV 冷权重 128KB (128×1K)", "4行强RVV → 4行 / 8行 vdot16.acc", "59,007 → 22,186 / 22,805", "47,995 → 35,579 / 30,366", "2.22 → 5.91 / 5.75", "—", "2.66× / 2.59×"],
        ["[v7] L3: Attention (32×128)", "4行强RVV → 4行 / 8行 vdot16.acc", "2,065 → 964 / 838", "1,608 → 1,186 / 1,085", "1.98 → 4.25 / 4.89", "8.69× / 10.00×", "2.14× / 2.46×"],
        ["[v8] L3: W8A8 代理微层 (11,776 MAC)", "4行强RVV → 4行 / 8行 vdot16.acc", "11,326 → 6,084 / 6,094", "16,616 → 15,194 / 14,732", "严格同4行 OK", "3.83× / 3.82×", "1.86× / 1.86×"],
        ["[v8] L3: 真实 5 层 stories260K", "4行强RVV (2 tok: Once upon)", "562,401", "539,518", "真RMSNorm/RoPE/Softmax", "—", "1.00×"],
        ["[v8] L3: 真实 5 层 stories260K", "vdot16.acc (同4行 / 8行消融)", "317,060 / 278,279", "482,635 / 457,659", "末步512 logits OK", "—", "1.77× / 2.02×"],
    ],
    col_widths=[2.50, 2.65, 1.85, 1.75, 1.48, 0.95, 1.05], font_size=8.7
)
add_card(s10, 0.55, 5.85, 12.23, 1.00, "关键实测结论：同分块 1.77×–2.66× 稳定领先 + 64KB L1D 预取拐点", [
    "• 从 64KB 冷权重起（64/96/128KB），4 行 vdot16.acc 反超 8 行（可能与 4/8 条跨步流对硬件预取器/MSHR 争用差异一致，待计数器消融），同 4 行加速比达 2.66×（5.91 MAC/拍）。"
], accent=TEAL, body_size=10.0)
add_notes(s10, "表中汇总了完整DefaultConfig emu-finals-v8全量实测明细，包含4KB到128KB冷热GEMV访存拐点以及真实5层stories260K推理，严格同4行即达1.77倍至2.66倍。")

# SLIDE 11: Honest Roofline & Issue-BW Proof
s11 = prs.slides.add_slide(BLANK)
add_header(s11, "微架构性能诊断：Roofline、边际发射带宽实测与冷热访存观察", "bench_issue_bw 边际斜率 (128−64) 实测 1.94–2.09 cyc/对 (≈1.0 向量指令/拍)，支持发射带宽瓶颈判断", 11)
s11.shapes.add_picture(str(CHARTS / "fig3_roofline_raw.png"), Inches(0.45), Inches(1.22), width=Inches(12.43))
add_card(s11, 0.55, 5.82, 12.23, 1.05, "边际发射带宽实测 + 冷热访存反转观察（DefaultConfig emu-finals-v8）", [
    "• bench_issue_bw 边际斜率（128−64 扣固定开销）：纯 vdot16.acc 0.95、纯 vle8 1.02、交替 1.94–2.09 cyc/对（≈1.0 向量指令/拍），支持后端向量发射为主导瓶颈的判断。",
    "• 冷热访存观察：热 L1D (4/16KB) 下 8 行略胜；64/96/128KB 冷权重下 4 行反超 8 行（22,186 vs 22,805 cyc），与流预取器/MSHR 资源争用假说一致（待计数器验证）。"
], accent=NAVY, body_size=9.5)
add_notes(s11, "我们专门编写了vle8与vdot16.acc交替发射带宽微基准，实测每对耗时1.94至2.09拍即约1条向量指令每拍，直接坐实了GEMV主导瓶颈是向量发射节奏而非7拍RAW；同时冷权重实测揭示了64KB L1D后的4行反超8行预取拐点。")

# SLIDE 12: Extensibility
s12 = prs.slides.add_slide(BLANK)
add_header(s12, "扩展应用潜力：更高 SEW、更高 VLEN 实验性综合与提案定位", "直击创新性评审要点：其他向量指令 + 更高 SEW + 更高 VLEN 综合评估", 12)
add_card(s12, 0.55, 1.25, 3.88, 5.55, "1. 更高 SEW 与混合精度 AI 场景", [
    "• AI 场景驱动：LLM 激活离群点敏感层（原生单指令 W16A16，配合 vsext.vf2 支持 W8A16）与端侧语音 ASR（Whisper）/ 音频 DSP 需 16-bit 动态范围（受控定点缩放防 int32 溢出）。",
    "• 硬件零新增乘法器：方案 A 隔离赛题 vdot.vv (SEW=8)，vdot16/vdot16.acc 原生多态支持 SEW=16（8×int16→int32），复用同一套主 CSA 树。",
    "• 实测闭环：110 项 SEW=16 专项 difftest（含 -32768*-32768、vl=0/4、tu/mu、8 连 RAW）0 失配通过。"
], accent=TEAL, body_size=10.6)
add_card(s12, 4.72, 1.25, 3.88, 5.55, "2. 更高 VLEN 实验性综合与边界", [
    "• AI 场景梯度：VLEN=128（16 MAC/拍）端侧 → VLEN=256（32 MAC/拍）车载/AI PC → VLEN=512（64 MAC/拍）服务器。",
    "• VLEN=256 综合评估（patches/vlen256-experimental.diff，仅综合未仿真，归约元素随 VLEN 缩放，NEMU 现固定 128b）：面积 129,994 → 139,819 µm² (+7.56% FU，0 新增 DFF)，ltp 58→60，延迟 1.559→1.704 ns (+9.34%, Fmax -8.5%)。"
], accent=BLUE, body_size=10.1)
add_card(s12, 8.89, 1.25, 3.88, 5.55, "3. 与 RVV Zvdot4a8i / IME 定位分析", [
    "• 对比 IME：IME 2D Tile 面向大 batch Prefill GEMM，边缘 batch=1 Decode (M=1) 下 2D 行维利用率低；1D vdot16.acc 零矩阵状态即可满载。",
    "• 对比 Zvdot4a8i：行主序 .vv 每行尾需 vredsum；.vx 需离线 4B VNNI 重排（不适合动态追加行主序的 KV-Cache）。vdot16.acc 兼得零重排与零尾归约。",
    "• 编码无重叠：全家族 OP-V=0x57 (funct6, funct3) 槽位与 Zvdot4a v0.7 草案 0 重叠（0x2E 靠 funct3=010/110 互斥，已由脚本验证）。"
], accent=AMBER, body_size=10.2)
add_notes(s12, "针对评审表扩展应用潜力，我们从更高SEW（已硬件通过110项SEW=16 difftest）、更高VLEN参数化CSA扩展、以及与Zvdot4a8i草案的架构定位对比三个维度给出完整落地。")

# SLIDE 13: Reproducibility
s13 = prs.slides.add_slide(BLANK)
add_header(s13, "工程化沉淀与可复现开源交付", "非侵入式补丁 + 编译期双开关 + 归档 PPA 顶层与自动化验证脚本", 13)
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
    "• 验证闭环：test_vdot_family_diff (370) + test_sew16_diff (110) + test_vdot_traps_clean (16) + prove_vdot_z3.py (12/12 UNSAT)。",
    "• 基准与工具链：build_all.sh (11 套含 stories260K / memwall / issue_bw) + GNU binutils 2.42 标准 git diff 补丁。",
    "• PPA 与单元测试：run_ppa5_buffered.sh + run_opensta_3pt.sh（4 点归档 top，无 Tcl/netlist Error；2.0ns WNS -0.46ns）+ run_verilator_unit.sh（v8 顶层 105 万随机+翻转率）。",
    "• 开源作品仓：github.com/longneonlight / cie2026-niKeZhiWoLengNuan-xiangshan-vdot"
], accent=TEAL, body_size=11.0)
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
    "1. 三零复用 + OpenSTA 突破（finals_v8）：0 新增乘法器 / 0 新增 DFF / 0 新增流水级；vdFull 直出将 OpenSTA S2 从 3.034→2.286 ns (-24.7%)，ABC 仅 +3.44%，面积仅 +4.62%；隔离降翻转 78.82%。",
    "2. 全维验证闭环：完整 DefaultConfig 锁步 difftest（88,199 指令 0 失配，480 断言）+ 105 万次 VIMacU-v8 单元随机 + Z3 12/12 算术模型形式化证明 + GNU binutils 2.42 原生汇编/反汇编。",
    "3. 真实小模型整网与冷热访存实测：GEMV 4KB→128KB 冷权重同 4 行达 2.66× (5.91 MAC/拍)；真实 5 层 stories260K 预训练小模型（真 RMSNorm/RoPE/Softmax/SwiGLU）同 4 行 1.77× / 8 行 2.02×，生成 \"Once upon\"（末步 512 logits 与 RVV 逐比特一致）。",
    "4. 合规且面向未来：471 条译码 0 冲突，已落地 SEW=16 仿真闭环、VLEN=256 实验性综合（含 Vsetu 4-bit 修复）及 Zvdot4a8i 草案无重叠编码（tag: finals-v8.5-final）。"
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
