#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build 15-slide CIE 2026 Finals PPTX (faithful to original clean large-font style, 微软雅黑 + Consolas)."""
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

NAVY   = RGBColor(0x1F, 0x38, 0x64)
ROYAL  = RGBColor(0x2E, 0x53, 0x95)
GREEN  = RGBColor(0x1E, 0x6B, 0x34)
INK    = RGBColor(0x26, 0x26, 0x26)
BODY   = RGBColor(0x33, 0x33, 0x33)
MUTED  = RGBColor(0x59, 0x59, 0x59)
LINE   = RGBColor(0xD9, 0xE1, 0xEC)
ROW_BG = RGBColor(0xF5, 0xF7, 0xFA)
HL_BG  = RGBColor(0xEC, 0xF6, 0xEE)
CODE_BG = RGBColor(0xF6, 0xF8, 0xFA)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)

FONT_CN   = "微软雅黑"
FONT_CODE = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def run_style(r, size=16, bold=False, color=BODY, name=FONT_CN):
    r.font.name = name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color


def add_footer(slide, page_num):
    ft = slide.shapes.add_textbox(Inches(0.72), Inches(6.98), Inches(9.5), Inches(0.30))
    r = ft.text_frame.paragraphs[0].add_run()
    r.text = "CIE-2026 · 自定义vdot指令设计实现    你可知我冷暖队"
    run_style(r, size=9.5, color=MUTED)

    fp = slide.shapes.add_textbox(Inches(11.51), Inches(6.93), Inches(1.10), Inches(0.34))
    p = fp.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT
    rp = p.add_run(); rp.text = f"{page_num:02d}"
    run_style(rp, size=10.5, bold=True, color=NAVY, name=FONT_CODE)


def add_title(slide, title, page_num):
    tb = slide.shapes.add_textbox(Inches(0.72), Inches(0.62), Inches(11.8), Inches(0.58))
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = title
    run_style(r, size=28, bold=True, color=NAVY)
    add_footer(slide, page_num)


def add_lines(slide, x, y, w, h, items, size=16, gap=10, color=BODY, name=FONT_CN):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if i > 0:
            p.space_before = Pt(gap)
        if isinstance(item, tuple):
            txt, sz, bld, col, fn = item
            r = p.add_run(); r.text = txt
            run_style(r, size=sz, bold=bld, color=col, name=fn)
        else:
            r = p.add_run(); r.text = item
            run_style(r, size=size, color=color, name=name)
    return tb


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_sz=13.5, hl_last=False):
    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h)).table
    if col_widths:
        for i, cw in enumerate(col_widths):
            tbl.columns[i].width = Inches(cw)
    for j, htxt in enumerate(headers):
        c = tbl.cell(0, j)
        c.fill.solid(); c.fill.fore_color.rgb = NAVY
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        r = p.add_run(); r.text = htxt
        run_style(r, size=font_sz, bold=True, color=WHITE)
    for i, row in enumerate(rows):
        is_hl = hl_last and (i == len(rows) - 1)
        for j, val in enumerate(row):
            c = tbl.cell(i + 1, j)
            c.fill.solid(); c.fill.fore_color.rgb = HL_BG if is_hl else (ROW_BG if i % 2 == 1 else WHITE)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.add_run(); r.text = str(val)
            run_style(r, size=font_sz, bold=is_hl or j == 0, color=GREEN if is_hl else BODY)


def add_section(part, title):
    s = prs.slides.add_slide(BLANK)
    add_lines(s, 0.95, 2.05, 11.4, 2.8, [
        (part, 30, False, ROYAL, FONT_CN),
        (title, 52, True, NAVY, FONT_CN),
    ], gap=22)


# ==============================================================================
# P01: Cover (matches original layout & typography)
# ==============================================================================
s1 = prs.slides.add_slide(BLANK)
add_lines(s1, 0.95, 1.05, 10.5, 0.45, [("CIE 2026 RISC-V 高水平创新及应用大赛 · 总决赛答辩", 14, False, ROYAL, FONT_CN)])
add_lines(s1, 0.95, 2.15, 11.4, 1.35, [("自定义 vdot 指令设计实现", 52, True, NAVY, FONT_CN)])
add_lines(s1, 0.95, 3.65, 11.4, 0.55, [("基于“香山”昆明湖 V2 处理器架构", 22, False, MUTED, FONT_CN)])
add_lines(s1, 0.95, 4.95, 11.4, 0.60, [("参赛团队：你可知我冷暖    成员：陈炯、周振杨（武汉大学）", 18, False, BODY, FONT_CN)])

# ==============================================================================
# P02: Part 1 Divider
# ==============================================================================
add_section("第一部分", "理解题意，定语义和编码")

# ==============================================================================
# P03: Understand the Problem (original spec image on left + big crisp points on right)
# ==============================================================================
s3 = prs.slides.add_slide(BLANK)
add_footer(s3, 3)
p3_img = CHARTS / "orig_p03_spec.jpg"
if p3_img.exists():
    s3.shapes.add_picture(str(p3_img), Inches(0.72), Inches(1.95), width=Inches(5.90))

add_lines(s3, 7.05, 1.75, 5.65, 4.6, [
    ("理解题意：", 22, True, NAVY, FONT_CN),
    ("• 固定 8 组原数据，不看 vl", 18, False, BODY, FONT_CN),
    ("• 向量运算，原数据位宽 8 位（有符号 int8）", 18, False, BODY, FONT_CN),
    ("• 8 组乘出 16 位精确积，符号扩展到 32 位累加", 18, False, BODY, FONT_CN),
    ("• 写目标寄存器低 32 位，其余位清零，不饱和", 18, False, BODY, FONT_CN),
    ("• vm=0 / 非 e8 / 非 m1 / vstart≠0 均判非法", 18, False, BODY, FONT_CN),
], gap=14)

# ==============================================================================
# P04: SEW / Element Count / VLEN Trade-off
# ==============================================================================
s4 = prs.slides.add_slide(BLANK)
add_footer(s4, 4)
if p3_img.exists():
    s4.shapes.add_picture(str(p3_img), Inches(0.72), Inches(1.95), width=Inches(5.90))

add_lines(s4, 7.05, 1.55, 5.75, 5.1, [
    ("SEW 与元素数要不要扩展？", 22, True, NAVY, FONT_CN),
    ("初版决定：固定按伪代码（SEW=8、8 组）", 17, True, ROYAL, FONT_CN),
    ("• 先保住对香山已有乘法单元的复用，不额外扩宽阵列。", 15.5, False, BODY, FONT_CN),
    ("总决赛升级：不破坏复用，把算力吃满", 17, True, GREEN, FONT_CN),
    ("• 编译期双开关 hasVdot / hasVdotExt 隔离：", 15.5, False, BODY, FONT_CN),
    ("  – vdot.vv 保持原语义不变；", 15, False, BODY, FONT_CN),
    ("  – 同阵列扩展 vdot.acc / vdot16(e8,e16) / vdot2；", 15, False, BODY, FONT_CN),
    ("  – 归约树参数化，实测覆盖 VLEN = 64 / 128 / 256。", 15, False, BODY, FONT_CN),
], gap=10)

# ==============================================================================
# P05: Part 2 Divider
# ==============================================================================
add_section("第二部分", "第一版实现与排错记录")

# ==============================================================================
# P06: V1 — Separate Unit (faithful to user's actual reasoning!)
# ==============================================================================
s6 = prs.slides.add_slide(BLANK)
add_title(s6, "第一版：不复用主通路，另写一个单元", 6)

add_lines(s6, 0.72, 1.55, 5.85, 4.9, [
    ("当时的判断", 18, True, ROYAL, FONT_CN),
    ("• VIMacU 同时服务 vmacc / vwmul / vmulh，动它要连带动三族指令。", 16, False, BODY, FONT_CN),
    ("• 当时选择不动 VIMacU，单独写 8×8 乘法器 + 7 个加法器。", 16, False, BODY, FONT_CN),
    ("结果", 18, True, NAVY, FONT_CN),
    ("• 8×8 乘法器综合后被综合成了 16×16 乘法器。", 16, False, BODY, FONT_CN),
    ("• 面积新增高（+5,497 门），复用性差。", 16, False, BODY, FONT_CN),
], gap=14)

add_table(s6, 6.95, 1.75, 5.65, 3.60,
          ["维度", "第一版（自写单元）", "第二版（复用 MAC）"],
          [
              ["新增乘法器", "8 颗", "0 颗"],
              ["新增面积", "+5,497 门", "+1,038 门"],
              ["改动面", "新增 107 行单元", "+74 / −7 行"],
              ["VIMacU 主通路", "不修改", "改分组接线复用"],
          ],
          col_widths=[1.75, 1.95, 1.95], font_sz=14, hl_last=False)

# ==============================================================================
# P07: Pitfall 1 — Encoding Conflict (keeps original screenshot!)
# ==============================================================================
s7 = prs.slides.add_slide(BLANK)
add_title(s7, "遇到的问题 1：编码重复", 7)

add_lines(s7, 0.72, 1.48, 6.10, 2.85, [
    ("最早候选 0xC220A1D7：只搜了 VecDecoder.scala 的符号名，没发现它就是 rocket-chip 里的 VWADDU_VV。", 15, False, BODY, FONT_CN),
    ("结果：vd=v3 直接触发加宽指令的偶数对齐检查，报 mcause=2。", 15, True, NAVY, FONT_CN),
    ("def VWADDU_VV = BitPat(\"b110000???????????010?????1010111\")", 12, False, INK, FONT_CODE),
], gap=10)

p7_img = CHARTS / "orig_p07_encode.png"
if p7_img.exists():
    s7.shapes.add_picture(str(p7_img), Inches(0.72), Inches(4.48), width=Inches(6.10))

add_lines(s7, 7.15, 1.48, 5.55, 0.40, [("三条约束 + 自动互斥证明", 17, True, ROYAL, FONT_CN)])
add_table(s7, 7.15, 1.95, 5.50, 3.85,
          ["检查项", "结论"],
          [
              ["① RTL 译码表", "全表 10⁵ 级指令对 0 重叠"],
              ["② 反汇编核验", "0xFA20A1D7 无已有 RVV 助记符"],
              ["③ NEMU vopmvv", "参考侧对应槽位空闲"],
              ["④ Zvdot4a8i 草案", "与 0x28/0x2A/0x2C 0 重叠"],
              ["最终选定", "vdot.vv = 0xFA20A1D7 (funct6=0x3E)"],
          ],
          col_widths=[1.95, 3.55], font_sz=13.5, hl_last=True)

# ==============================================================================
# P08: Pitfall 2 — Co-simulation & OoO Rename
# ==============================================================================
s8 = prs.slides.add_slide(BLANK)
add_title(s8, "遇到的问题 2：协同仿真与乱序重命名", 8)

add_table(s8, 0.72, 1.65, 11.90, 4.75,
          ["障碍", "现象", "根因与修法"],
          [
              ["启动期 Flash 存根", "任何镜像在第 2 条指令 abort", "DUT 传字节，NEMU 缺 v2 接口回退预设 → 补 difftest_load_flash_v2"],
              ["REF 路径加载", "符号找不到也不报错", "REF_OPTIONAL 静默跳过 dlsym → 显式指定参考库路径"],
              ["异常陷入比对", "失配全落在 trap 几行上", "DiffTest 框架在 trap CSR 上存在已知差异 → 正常路径 ~10⁵ 条锁步 0 错，非法陷阱纯净 RTL 自检全过"],
              ["累加指令旧 vd（总决赛）", "vdot.acc 乱序下偶发读错旧值", "仅设 vdRen=T 不够，还须在 DecodeUnit.isDependOldVd 注册 → 双处注册后 8 连 RAW 与三源别名全过"],
          ],
          col_widths=[2.50, 3.30, 6.10], font_sz=14)

# ==============================================================================
# P09: Pitfall 3 — mcycle on OoO CPU (keeps user's exact 4.0 / 5.1 / 17 story!)
# ==============================================================================
s9 = prs.slides.add_slide(BLANK)
add_title(s9, "遇到的问题 3：乱序处理器上的 mcycle 表现", 9)

# 3 clean numbers on top left
for idx, (num, desc) in enumerate([("4.0 拍/次", "执行单条指令"), ("5.1 拍/次", "循环 100 次"), ("17 拍/次", "展开 100 次")]):
    x0 = 0.72 + idx * 2.10
    add_lines(s9, x0, 1.65, 1.95, 1.15, [
        (num, 24, True, NAVY, FONT_CN),
        (desc, 13.5, False, MUTED, FONT_CN),
    ], gap=4)

add_lines(s9, 0.72, 3.15, 6.00, 3.30, [
    ("• 不是噪声：4 个不同 emu 构建，结果逐字一致。", 15.5, False, BODY, FONT_CN),
    ("• 不是冷启动：连测三次仍是 16 / 17 / 17。", 15.5, False, BODY, FONT_CN),
    ("• 根因：乱序核上单次 csrr mcycle 夹不住前序发射与尾部排空。", 15.5, True, ROYAL, FONT_CN),
    ("• 波形交叉印证：800 条连续 vdot 占 800 拍，收发恒差 2 拍。", 15.5, False, BODY, FONT_CN),
], gap=14)

add_lines(s9, 7.15, 1.65, 5.50, 1.35, [
    ("正确测法：fence + 多点斜率法", 18, True, GREEN, FONT_CN),
    ("N 取 200 / 400 / 800 做线性拟合，两侧 R² = 1.000000。", 15, False, BODY, FONT_CN),
], gap=8)

# Clean code block
code_shp = s9.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.15), Inches(3.20), Inches(5.45), Inches(2.55))
code_shp.fill.solid(); code_shp.fill.fore_color.rgb = CODE_BG
code_shp.line.color.rgb = LINE; code_shp.line.width = Pt(1)
add_lines(s9, 7.35, 3.38, 5.10, 2.20, [
    "csrr %0, mcycle     # m0",
    "fence rw, rw        # 屏障在读数后、块前",
    "<被测块，展开 N 轮>",
    "fence rw, rw        # 屏障在块后、读数前",
    "csrr %1, mcycle     # m1",
], size=13.5, gap=8, color=INK, name=FONT_CODE)

# ==============================================================================
# P10: Part 3 Divider
# ==============================================================================
add_section("第三部分", "复用架构与总决赛最终优化")

# ==============================================================================
# P11: 5-Instruction Family Overview (Baseline 1 + Extension 4, dual switches)
# ==============================================================================
s11_fam = prs.slides.add_slide(BLANK)
add_title(s11_fam, "最终指令家族一览：赛题底线 + 零新乘法器扩展", 11)

add_lines(s11_fam, 0.72, 1.38, 11.90, 0.65, [
    ("通过编译期双开关 hasVdot / hasVdotExt 严格隔离：底线 vdot.vv 保持原语义，打开扩展后同阵列长出其余 4 条指令。", 15.5, False, BODY, FONT_CN),
])

add_table(s11_fam, 0.72, 2.15, 11.90, 4.15,
          ["定位", "指令", "funct6", "支持 SEW", "单拍吞吐 (VLEN=128)", "核心作用"],
          [
              ["赛题底线", "vdot.vv", "0x3E", "严格 e8", "8×int8 → vd[31:0]", "赛题标准点积，高位清零"],
              ["扩展 1", "vdot.acc.vv", "0x39", "e8", "8×int8 + oldVd", "省掉长内积外部加法指令"],
              ["扩展 2", "vdot16.vv", "0x2E", "e8 / e16", "16×int8 或 8×int16", "吃满 2 颗 VIMac64b 全部算力"],
              ["扩展 3", "vdot16.acc.vv", "0x16", "e8 / e16", "16×int8 / 8×int16 + oldVd", "GEMV / Attention 主力累加指令"],
              ["扩展 4", "vdot2.vv", "0x15", "e8", "双路 2×8×int8 → vd[63:0]", "一拍并行出两组独立点积"],
          ],
          col_widths=[1.35, 1.85, 0.95, 1.25, 2.85, 3.65], font_sz=13.5, hl_last=False)

add_lines(s11_fam, 0.72, 6.42, 11.90, 0.40, [
    ("下一页先给出每条指令的逐级位宽数据流，随后先讲底线 vdot.vv 的复用与优化，再讲其余 4 条扩展。", 13.5, True, ROYAL, FONT_CN),
])

# ==============================================================================
# P12: Per-Instruction Bit-Width Dataflow Diagram (VLEN=128)
# ==============================================================================
s12_df = prs.slides.add_slide(BLANK)
add_title(s12_df, "五条指令逐条数据流与位宽标注（VLEN=128）", 12)

def draw_df_box(slide, x, y, w, h, text, fill_rgb, border_rgb, txt_rgb, sz=10.5, bold=False, font_name=FONT_CN):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill_rgb
    sh.line.color.rgb = border_rgb; sh.line.width = Pt(1.2)
    tf = sh.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.06); tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.03); tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    run_style(r, size=sz, bold=bold, color=txt_rgb, name=font_name)

# Column headers
col_hdrs = [
    (0.65, 1.55, "指令 / 模式"),
    (2.30, 2.35, "输入源位宽"),
    (4.92, 2.10, "2×VIMac64b 乘积"),
    (7.30, 2.85, "S2 归约树（位宽）"),
    (10.42, 2.25, "写回 vd[127:0]"),
]
for cx, cw, ctxt in col_hdrs:
    add_lines(s12_df, cx, 1.32, cw, 0.32, [(ctxt, 12, True, ROYAL, FONT_CN)])

TINT_BL = RGBColor(0xEE, 0xF3, 0xFA)
TINT_AM = RGBColor(0xFF, 0xF7, 0xED)
AMBER_C = RGBColor(0xB4, 0x53, 0x09)
TEAL_BG = RGBColor(0xE0, 0xF2, 0xFE)
TEAL_C  = RGBColor(0x03, 0x69, 0xA1)

df_rows = [
    ("vdot.vv\n(底线 · e8)", NAVY, WHITE,
     "vs1[63:0], vs2[63:0]\n各 8×int8 (64b)",
     "8×int16\n(128b → walOut低)",
     "主 32b CSA (8→2)\n+ 32b CPA", HL_BG, GREEN,
     "vd[31:0] = int32\n[127:32] = 0 (96b)"),
    ("vdot.acc.vv\n(扩展 · e8)", ROYAL, WHITE,
     "vs1/2[63:0] (8×int8)\n+ oldVd[31:0] (32b)",
     "8×int16 (128b)\n+ oldVd (32b)",
     "主 32b CSA (9→6→2)\n+ 32b CPA", HL_BG, GREEN,
     "vd[31:0] = int32\n[127:32] = 0 (96b)"),
    ("vdot16 / .acc\n(扩展 · e8)", ROYAL, WHITE,
     "vs1/2[127:0] (16×int8)\n[+ oldVd[31:0] 32b]",
     "低 8×16b + 高 8×16b\n(共 256b 全取)",
     "主32b + 高19b偏置CSA\n4:2 + 32b CPA (扣2¹⁸)", TEAL_BG, TEAL_C,
     "vd[31:0] = int32\n[127:32] = 0 (96b)"),
    ("vdot16 / .acc\n(扩展 · e16)", ROYAL, WHITE,
     "vs1/2[127:0] (8×int16)\n[+ oldVd[31:0] 32b]",
     "8×int32\n(共 256b 全取)",
     "复用主 32b CSA\n+ 32b CPA (高树关)", TINT_AM, AMBER_C,
     "vd[31:0] = int32\n[127:32] = 0 (96b)"),
    ("vdot2.vv\n(扩展 · e8)", ROYAL, WHITE,
     "vs1/2[127:0]\n低8 + 高8×int8",
     "低 8×16b (128b)\n高 8×16b (128b)",
     "低:主32b CSA+CPA\n高:19b偏置+反相器", TEAL_BG, TEAL_C,
     "vd[63:0] = 2×int32\n[127:64] = 0 (64b)"),
]

for idx, (lbl, lbg, lfg, src, mul, red, rbg, rbd, dst) in enumerate(df_rows):
    y0 = 1.72 + idx * 1.00
    h0 = 0.84
    draw_df_box(s12_df, 0.65, y0, 1.55, h0, lbl, lbg, lbg, lfg, sz=11, bold=True)
    draw_df_box(s12_df, 2.30, y0, 2.35, h0, src, TINT_BL, LINE, INK, sz=10.2)
    add_lines(s12_df, 4.66, y0 + 0.22, 0.26, 0.36, [("→", 14, True, ROYAL, FONT_CN)])
    draw_df_box(s12_df, 4.92, y0, 2.10, h0, mul, ROW_BG, ROYAL, NAVY, sz=10.2, bold=True)
    add_lines(s12_df, 7.03, y0 + 0.22, 0.26, 0.36, [("→", 14, True, ROYAL, FONT_CN)])
    draw_df_box(s12_df, 7.30, y0, 2.85, h0, red, rbg, rbd, rbd, sz=10.2, bold=True)
    add_lines(s12_df, 10.16, y0 + 0.22, 0.26, 0.36, [("→", 14, True, ROYAL, FONT_CN)])
    draw_df_box(s12_df, 10.42, y0, 2.25, h0, dst, TINT_BL, NAVY, NAVY, sz=10.2, bold=True)

# ==============================================================================
# P13: Baseline vdot.vv (8xint8) Reuse & Optimizations + fig1
# ==============================================================================
s11 = prs.slides.add_slide(BLANK)
add_title(s11, "先看赛题底线 vdot.vv（8×int8）：复用与基础优化", 13)

add_lines(s11, 0.72, 1.50, 5.85, 5.25, [
    ("1. 两棵树各司其职（0 新增乘法器 / 0 新增 DFF）", 17.5, True, NAVY, FONT_CN),
    ("• 乘法器内部（香山原有）：2 颗 VIMac64b 靠 Booth + Wallace 树把部分积压出 8 个独立 int16 乘积，存入 S2 寄存器 walOut。", 14.8, False, BODY, FONT_CN),
    ("• 乘法器外部（我们新增）：接 3:2 CSA 归约树把 8 个乘积压成 2 个（本级不横向传进位，留给下一级），末尾唯一 1 次 32b CPA 输出 vd[31:0]。", 14.8, False, BODY, FONT_CN),
    ("2. 在底线 vdot.vv 上直接落地的两项优化", 17.5, True, GREEN, FONT_CN),
    ("• 优化 A — vdFull(63,0) 直出旁路：绕开 io.vd 后给 vsmul 用的舍入/饱和链，避免 S2 最长路径拉长（下页细讲）。", 14.8, False, BODY, FONT_CN),
    ("• 优化 B — 操作数隔离：非 vdot 时 CSA 树入口锁 0，常规 RVV 下归约树翻转从 41.07% 降到 0%。", 14.8, False, BODY, FONT_CN),
], gap=11)

fig1 = CHARTS / "fig1_vimacu_arch.png"
if fig1.exists():
    s11.shapes.add_picture(str(fig1), Inches(6.80), Inches(1.62), width=Inches(5.85))

# ==============================================================================
# P14: Baseline Timing Optimization Deep-Dive (vdFull(63,0) Register-Direct Bypass)
# ==============================================================================
s13_opt = prs.slides.add_slide(BLANK)
add_title(s13_opt, "底线时序关键一刀：vdFull 寄存器直出旁路", 14)

add_lines(s13_opt, 0.72, 1.38, 11.90, 0.90, [
    ("问题：OpenSTA 定位到 S2 关键路径高达 3.034 ns —— 原因是从标准口 io.vd 抽头，信号被迫物理上先爬完给 vsmul 用的定点舍入/饱和/选择电路，再进我们的 CSA 树。", 15, False, BODY, FONT_CN),
])

def draw_flow_box(slide, x, y, w, h, text, fill_rgb, border_rgb, txt_rgb, sz=13, bold=True):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill_rgb
    sh.line.color.rgb = border_rgb; sh.line.width = Pt(1.5)
    tf = sh.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    run_style(r, size=sz, bold=bold, color=txt_rgb)

RED = RGBColor(0xB9, 0x1C, 0x1C)
RED_BG = RGBColor(0xFD, 0xF2, 0xF2)
add_lines(s13_opt, 0.72, 2.38, 11.90, 0.35, [("改前（走标准 io.vd）—— 两条长路径串联：", 15, True, RED, FONT_CN)])
draw_flow_box(s13_opt, 0.72, 2.82, 2.30, 0.88, "S2 寄存器 walOut\n(乘积已算好)", NAVY, NAVY, WHITE, sz=13)
add_lines(s13_opt, 3.06, 3.05, 0.40, 0.40, [("→", 20, True, RED, FONT_CN)])
draw_flow_box(s13_opt, 3.45, 2.82, 3.30, 0.88, "定点舍入/饱和/选择电路 → io.vd\n(vdot 用不到，物理上白爬一遍)", RED_BG, RED, RED, sz=12.5)
add_lines(s13_opt, 6.79, 3.05, 0.40, 0.40, [("→", 20, True, RED, FONT_CN)])
draw_flow_box(s13_opt, 7.18, 2.82, 3.05, 0.88, "vdot CSA 树 + 32b CPA\n(串联叠加)", RED_BG, RED, RED, sz=12.5)
add_lines(s13_opt, 10.27, 3.05, 0.40, 0.40, [("→", 20, True, RED, FONT_CN)])
draw_flow_box(s13_opt, 10.66, 2.82, 1.95, 0.88, "3.034 ns\n(res[31])", RED, RED, WHITE, sz=15)

add_lines(s13_opt, 0.72, 4.02, 11.90, 0.35, [("改后（YunSuan 仅 +4 行 io.vdFull := walOut）—— 彻底绕开舍入链，两路并联：", 15, True, GREEN, FONT_CN)])
draw_flow_box(s13_opt, 0.72, 4.52, 2.30, 1.38, "S2 寄存器 walOut\n(Q 端直接分叉)", NAVY, NAVY, WHITE, sz=13)
add_lines(s13_opt, 3.06, 4.62, 0.40, 0.40, [("→", 18, True, MUTED, FONT_CN)])
draw_flow_box(s13_opt, 3.45, 4.46, 6.78, 0.62, "定点舍入/饱和链 → io.vd → Mgu（原版 RVV 照旧走这里，零改动）", ROW_BG, LINE, MUTED, sz=12.5, bold=False)
add_lines(s13_opt, 3.06, 5.38, 0.40, 0.40, [("→", 20, True, GREEN, FONT_CN)])
draw_flow_box(s13_opt, 3.45, 5.22, 6.78, 0.76, "io.vdFull(63,0) 直出 → vdot CSA 树 + 32b CPA（彻底绕开舍入链！）", HL_BG, GREEN, GREEN, sz=13.5)
add_lines(s13_opt, 10.27, 5.38, 0.40, 0.40, [("→", 20, True, GREEN, FONT_CN)])
draw_flow_box(s13_opt, 10.66, 5.22, 1.95, 0.76, "2.286 ns\n(−24.7%)", GREEN, GREEN, WHITE, sz=15)

add_lines(s13_opt, 0.72, 6.26, 11.90, 0.45, [
    ("这一刀同时惠及底线与扩展指令：OpenSTA S2 直降 24.7% 回到原版 res[63]，面积反而省 1,282 µm²。", 14, True, NAVY, FONT_CN)
])

# ==============================================================================
# P15: Extending to the Other 4 Instructions (19b Biased Tree + Isolation Data)
# ==============================================================================
s12_opt = prs.slides.add_slide(BLANK)
add_title(s12_opt, "再扩其余 4 条指令：19b 偏置树吃满 16 路与 SEW=16", 15)

add_lines(s12_opt, 0.72, 1.48, 6.25, 5.30, [
    ("为什么能零新增乘法器？", 17.5, True, NAVY, FONT_CN),
    ("• walOut(127:64) 里本来就躺着另外 8 个高半区乘积（原版 vwmul 丢弃不用），引出后 1 拍拿齐 16 路。", 14.5, False, BODY, FONT_CN),
    ("逐条扩展的硬件巧法：", 17.5, True, ROYAL, FONT_CN),
    ("1. vdot.acc：oldVd 直接并入主树首轮（9→6，+0 级）。", 14.5, False, BODY, FONT_CN),
    ("2. vdot16 / .acc（SEW=16）：与 SEW=8 互斥，直接复用同一棵主 32b CSA 树。", 14.5, False, BODY, FONT_CN),
    ("3. vdot16 / .acc（SEW=8 高半区）：符号位 bit15 取反等价每项 +2¹⁵（全变正数），8 项最大和 393,216 < 2¹⁹ 零溢出，用 19b 无符号 CSA 省掉高 13 位全加器；+2¹⁸ 由 oldVd[31:18]−1 并行零延迟抵消。", 14.5, False, BODY, FONT_CN),
    ("4. vdot2：复用高半区 19b 树，仅 1 个反相器（!hiSumU[18]）还原符号位独立输出。", 14.5, False, BODY, FONT_CN),
], gap=9)

add_lines(s12_opt, 7.20, 1.48, 5.45, 2.05, [
    ("配合操作数隔离：按需开关两棵树", 17.5, True, GREEN, FONT_CN),
    ("• 常规 RVV → 两棵树全锁 0；", 15, False, BODY, FONT_CN),
    ("• 8 路 vdot / vdot.acc → 高半区 19b 树锁 0；", 15, False, BODY, FONT_CN),
    ("• 16 路 / vdot2 → 两棵树全开。", 15, False, BODY, FONT_CN),
], gap=8)

add_table(s12_opt, 7.20, 3.85, 5.42, 2.55,
          ["测试负载（OUT_DIFF = 0）", "归约树内部翻转降幅"],
          [
              ["100% 常规 RVV", "41.07% → 0.00% (−100%)"],
              ["100% 8 路 vdot.acc", "高半区 −100%（整体 −24.38%）"],
              ["10% vdot16.acc + 90% RVV", "净降 78.82%"],
          ],
          col_widths=[2.72, 2.70], font_sz=13, hl_last=True)

# ==============================================================================
# P16: Cost Accounting (clean ①②③ contest milestones: Baseline -> 选拔赛 -> 决赛最终版)
# ==============================================================================
s12 = prs.slides.add_slide(BLANK)
add_title(s12, "代价核算：最终版单 VIMacU 面积仅 +4.62%", 16)

rows_12 = [
    ("①", "原始 VIMacU（不含 vdot）", "Nangate 45nm 同口径（perfVec 裁剪，1,840 seq），通用深度 58 级，OpenSTA S2 2.157 ns", "81,328 µm²", NAVY),
    ("②", "选拔赛版本（最小复用，仅 vdot.vv）", "复用 2×VIMac64b + 19b 归约树，0 新乘法器 / 0 新 DFF，深度 58 级不变", "+1.46%", ROYAL),
    ("③", "决赛最终版（五指令家族 + vdFull 直出）", "共享 32b/19b 偏置 CSA + 操作数隔离 + 4 行 walOut 直出绕开舍入链，OpenSTA S2 2.286 ns", "+4.62%", GREEN),
]

for idx, (num, head, sub, val, col) in enumerate(rows_12):
    y0 = 1.75 + idx * 1.48
    add_lines(s12, 0.78, y0, 0.65, 0.90, [(num, 28, True, col, FONT_CN)])
    add_lines(s12, 1.50, y0 + 0.02, 7.60, 1.00, [
        (head, 18, True, col if idx == 2 else INK, FONT_CN),
        (sub, 14, False, MUTED, FONT_CN),
    ], gap=6)
    tbv = s12.shapes.add_textbox(Inches(9.35), Inches(y0 + 0.10), Inches(3.25), Inches(0.75))
    pv = tbv.text_frame.paragraphs[0]; pv.alignment = PP_ALIGN.RIGHT
    rv = pv.add_run(); rv.text = val
    run_style(rv, size=26, bold=True, color=col, name=FONT_CODE)

add_lines(s12, 0.78, 6.28, 11.85, 0.42, [
    ("注：以上为 Nangate 45nm 单 VIMacU 综合后估算（非后端签核），0 新增乘法器、0 新增 DFF，通用组合深度保持 58 级不变。", 13, False, MUTED, FONT_CN)
])

# ==============================================================================
# P17: Version Comparison (初赛 / 选拔赛 / 决赛最终版) + fig5
# ==============================================================================
s13 = prs.slides.add_slide(BLANK)
add_title(s13, "版本演进对比：初赛 → 选拔赛 → 决赛", 17)

add_table(s13, 0.72, 1.65, 6.15, 4.70,
          ["维度", "初赛（独立）", "选拔赛（复用）", "决赛（最终版）"],
          [
              ["指令支持", "仅 vdot.vv", "仅 vdot.vv", "5 指令家族 (e8/e16)"],
              ["新增乘法器", "8 颗", "0 颗", "0 颗"],
              ["新增 DFF", "有", "0 个", "0 个"],
              ["通用深度 ltp", "—", "58 级", "58 级 (+0)"],
              ["45nm 面积", "+5,497 门", "+1.46%", "+4.62%"],
              ["OpenSTA S2", "—", "2.875 ns", "2.286 ns"],
          ],
          col_widths=[1.45, 1.45, 1.45, 1.80], font_sz=13)

fig5 = CHARTS / "fig5_ppa_45nm.png"
if fig5.exists():
    s13.shapes.add_picture(str(fig5), Inches(7.10), Inches(1.65), width=Inches(5.55))

# ==============================================================================
# P18: Experimental Data (clean big table, zero clutter)
# ==============================================================================
s14 = prs.slides.add_slide(BLANK)
add_title(s14, "实验与验证数据", 18)

add_table(s14, 0.72, 1.55, 11.90, 5.05,
          ["测试项（完整 DefaultConfig / Nangate 45nm）", "基线", "最终版", "结论"],
          [
              ["L1 峰值吞吐（斜率法 R²=1.000000）", "4.000 拍/轮", "1.000 拍/轮", "4.00×（流水延迟 2 拍）"],
              ["L2 长内积 K=1024（对称 4 路强 RVV）", "586 拍", "366 拍", "1.60×（vs 标量 5.70×）"],
              ["GEMV 访存墙（4KB → 128KB，同 4 行）", "1,993 → 59,007 拍", "941 → 22,186 拍", "2.12× → 2.66×"],
              ["真实 5 层 stories260K 整网（W8A8）", "562,401 拍", "317,060 / 278,342 拍", "1.77× (4行) / 2.02× (8行)"],
              ["全核 DiffTest + Z3 形式化 + 陷阱自检", "—", "~10⁵ 条锁步 + Z3 全定理 UNSAT", "0 失配，非法陷阱全通过"],
              ["VLEN = 64 / 128 / 256 双向实测缩放", "三档同口径基线", "10⁶ 级随机向量 0 错", "+4.01% / +4.62% / +4.15%，恒 58 级"],
          ],
          col_widths=[4.30, 2.25, 2.55, 2.80], font_sz=13.5, hl_last=False)

# ==============================================================================
# P15: Thank You (matches original 54pt minimal style)
# ==============================================================================
s15 = prs.slides.add_slide(BLANK)
add_lines(s15, 0.95, 2.45, 11.2, 1.2, [("谢谢", 54, True, NAVY, FONT_CN)])
add_lines(s15, 0.95, 3.85, 11.2, 0.6, [("你可知我冷暖队（陈炯、周振杨 · 武汉大学）", 18, False, MUTED, FONT_CN)])

prs.save(str(OUT_PPTX))
print(f"Saved clean 15-slide PPTX -> {OUT_PPTX} ({OUT_PPTX.stat().st_size} bytes)")
