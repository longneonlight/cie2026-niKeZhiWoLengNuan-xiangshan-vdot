#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check-decode-disjoint.py —— 译码表"两两互斥"的穷举核对

背景：本作品往香山的 `VecDecoder.decode_table` 里加入了 5 条自定义 `vdot` 指令族
（新增 5 条：`VDOT_VV` / `VDOT_ACC_VV` / `VDOT16_VV` / `VDOT16_ACC_VV` / `VDOT2_VV`，合计 471 条表项）。
"加新指令不会改变任何既有指令的行为"这一结论，依赖两件事：
  (1) 5 条新 BitPat 与表里原有 466 条**没有任何重叠**（否则谁先匹配谁赢，行为会变）；
  (2) 表里 471 条表项两两互斥（110,685 对，0 重叠），且与 RVV 1.0 及 Zvdot4a8i 草案编码槽位无冲突。
  注：本扩展面向标准 RVV 1.0 编码空间，与厂商扩展 `xtheadvector`（如 `th.vwmaccsu.vv`）互斥使用。

用法：
  python3 scripts/check-decode-disjoint.py                 # 自动找 $XIANGSHAN_DIR / $NOOP_HOME / $XS_PROJECT_ROOT
  python3 scripts/check-decode-disjoint.py --xs /path/to/XiangShan

退出码：0 = 全部互斥；1 = 发现重叠（会打印前若干对）；2 = 找不到源码/解析失败

运行记录（可复核的计数）：`evidence/decode_disjoint.txt`
  源码树 = XiangShan @ 16ae9ddcd + patches/xiangshan-vdot.diff
  结果 = 471 条表项、110,685 对、0 处重叠；5 条自定义指令与 Zvdot4a8i 草案无重叠

依赖：只读源码文本，不需要 mill、不需要编译。
"""
import argparse
import os
import re
import sys

# VecDecoder.scala 的 import 顺序决定同名符号的优先级（后面覆盖前面）
SOURCES = [
    ("rocket", "rocket-chip/src/main/scala/rocket/Instructions.scala"),
    ("Zvbb",   "src/main/scala/xiangshan/backend/decode/Instructions.scala"),
    ("VecDecoderLocal", "src/main/scala/xiangshan/backend/decode/VecDecoder.scala"),
]

DEF_RE = re.compile(r'def\s+([A-Za-z0-9_]+)\s*=\s*BitPat\("([bB][01?]+)"\)')
KEY_RE = re.compile(r'^\s*([A-Z][A-Z0-9_]*)\s*->')


def load_patterns(xs):
    """返回 {name: (pattern, source)}，按 SOURCES 顺序后者覆盖前者。"""
    table = {}
    seen_in = {}
    for tag, rel in SOURCES:
        path = os.path.join(xs, rel)
        if not os.path.isfile(path):
            print(f"  [warn] 缺少 {path}（跳过 {tag}）")
            continue
        n = 0
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = DEF_RE.search(line)
                if not m:
                    continue
                name, pat = m.group(1), m.group(2)[1:].lower()
                if len(pat) != 32:
                    print(f"  [warn] {tag}:{name} 位宽 {len(pat)} != 32，忽略")
                    continue
                seen_in.setdefault(name, []).append(tag)
                table[name] = (pat, tag)
                n += 1
        print(f"  {tag:16s} {n:4d} 条  ({rel})")
    dup = {k: v for k, v in seen_in.items() if len(v) > 1}
    if dup:
        print(f"  [info] 同名符号 {len(dup)} 个（按 import 顺序取后者）："
              + ", ".join(sorted(dup)[:8]) + (" ..." if len(dup) > 8 else ""))
    return table


def load_keys(xs):
    path = os.path.join(xs, "src/main/scala/xiangshan/backend/decode/VecDecoder.scala")
    keys = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = KEY_RE.match(line)
            if m:
                keys.append(m.group(1))
    return keys


def overlap(p, q):
    for a, b in zip(p, q):
        if (a == '0' and b == '1') or (a == '1' and b == '0'):
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    env = os.environ
    guess = (env.get("XIANGSHAN_DIR") or env.get("NOOP_HOME")
             or (os.path.join(env["XS_PROJECT_ROOT"], "XiangShan") if env.get("XS_PROJECT_ROOT") else None)
             or os.path.expanduser("~/XiangShan"))
    ap.add_argument("--xs", default=guess)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--max-report", type=int, default=15)
    args = ap.parse_args()

    xs = args.xs
    if not os.path.isdir(xs):
        print(f"找不到 XiangShan 源码树：{xs}")
        return 2
    print(f"=== check-decode-disjoint  xs={os.path.basename(os.path.abspath(xs))} ===")

    print("\n[1] 收集 BitPat 定义")
    pats = load_patterns(xs)
    print(f"  合计可用模式: {len(pats)}")

    print("\n[2] 读取 VecDecoder.decode_table 的表项")
    keys = load_keys(xs)
    print(f"  表项数: {len(keys)}  去重后: {len(set(keys))}")

    print("\n[3] 解析表项 → 位模式")
    unresolved, resolved = [], []
    for k in keys:
        if k in pats:
            resolved.append((k, pats[k][0], pats[k][1]))
        else:
            unresolved.append(k)
    print(f"  可解析: {len(resolved)}   未解析: {len(unresolved)}")
    if unresolved:
        print("  未解析样例: " + ", ".join(unresolved[:12]))
        print("  （未解析通常是表项用了别处定义的复合模式，需要人工补）")
    if not resolved:
        return 2

    print("\n[4] 两两互斥穷举")
    n = len(resolved)
    pairs = n * (n - 1) // 2
    print(f"  检查 {n} 条、{pairs} 对、每条 32 位")
    conflicts = []
    for i in range(n):
        ki, pi, si = resolved[i]
        for j in range(i + 1, n):
            kj, pj, sj = resolved[j]
            if overlap(pi, pj):
                conflicts.append((ki, kj, pi, pj, si, sj))
    print(f"  重叠对数: {len(conflicts)}")

    # VDOT_VV 单列（本作品新增的那条）
    vdot = [(k, p) for k, p, s in resolved if k == "VDOT_VV"]
    if vdot:
        k0, p0 = vdot[0]
        bad = [c for c in conflicts if k0 in (c[0], c[1])]
        print(f"\n[5] {k0} 专项：与 {n - 1} 条比对，重叠 {len(bad)} 处")
        print(f"  模式 = {p0}")

    if conflicts:
        print("\n[!] 发现重叠（前 %d 对）：" % min(len(conflicts), args.max_report))
        for c in conflicts[: args.max_report]:
            print(f"  {c[0]:20s} <-> {c[1]:20s}")
            print(f"     {c[2]}  [{c[4]}]")
            print(f"     {c[3]}  [{c[5]}]")
        print("\nRESULT: FAIL")
        return 1


    # [6] Cross-check all 5 custom vdot instructions against Zvdot4a8i draft OP-V=0x57 (funct6, funct3) slots (Zvdot4a v0.7 draft)
    ours = [
        ("vdot.vv",       0x3E, 0b010),
        ("vdot.acc.vv",   0x39, 0b010),
        ("vdot16.vv",     0x2E, 0b010),
        ("vdot16.acc.vv", 0x16, 0b010),
        ("vdot2.vv",      0x15, 0b010),
    ]
    zvdot4a8i = [
        ("vdot4a.vv",      0b101100, 0b010),
        ("vdot4au.vv",     0b101000, 0b010),
        ("vdot4asu.vv",    0b101010, 0b010),
        ("vdot4a.vx",      0b101100, 0b110),
        ("vdot4au.vx",     0b101000, 0b110),
        ("vdot4asu.vx",    0b101010, 0b110),
        ("vdot4aus.vx",    0b101110, 0b110),
    ]
    print("\n[6] Zvdot4a8i 草案编码槽位交叉检查（OP-V=0x57 下对比 funct6 + funct3）")
    z_overlaps = 0
    for n1, f1, t1 in ours:
        for n2, f2, t2 in zvdot4a8i:
            if f1 == f2 and t1 == t2:
                print(f"  OVERLAP: {n1} vs {n2}")
                z_overlaps += 1
            elif f1 == f2:
                print(f"  NOTE (同 funct6=0x{f1:02x}，funct3 互斥): {n1} (OPMVV=010) vs {n2} (OPMVX=110)")
    print(f"  Zvdot4a8i (funct6+funct3) 重叠数: {z_overlaps}")
    print("  NOTE: 本自定义指令族面向标准 RVV 1.0，与厂商扩展 xtheadvector（如 th.vwmaccsu.vv）互斥。")
    if z_overlaps:
        return 1

    req_vdot = {"VDOT_VV", "VDOT_ACC_VV", "VDOT16_VV", "VDOT16_ACC_VV", "VDOT2_VV"}
    resolved_names = {name for name, _, _ in resolved}
    missing_vdot = sorted(req_vdot - resolved_names)
    if unresolved:
        print(f"\nRESULT: FAIL（存在 {len(unresolved)} 条未解析表项，禁止假通过）", file=sys.stderr)
        return 2
    if n != 471 or missing_vdot:
        print(f"\nRESULT: FAIL（期望 471 条含 5 条 VDOT，实得 {n} 条，缺失 {missing_vdot}）", file=sys.stderr)
        return 2
    print("\nRESULT: PASS（%d 条两两互斥，含 5 条 VDOT，0 处重叠）" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
