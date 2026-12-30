#!/usr/bin/env python3
"""Zero-dependency offline audit of all archived evidence logs, derived ratios, and repo links.

Usage:
    python3 scripts/verify_evidence.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"

passed = 0
failed = 0


def check(name: str, cond: bool, detail: str) -> None:
    global passed, failed
    if cond:
        passed += 1
        print(f"  [PASS] {name:<36} | {detail}")
    else:
        failed += 1
        print(f"  [FAIL] {name:<36} | {detail}")


def read(rel: str) -> str:
    return (EV / rel).read_text(encoding="utf-8")


def must_match(pattern: str, text: str, label: str) -> re.Match[str]:
    m = re.search(pattern, text, re.M | re.S)
    if not m:
        raise AssertionError(f"pattern not found for {label}: {pattern}")
    return m


def parse_ppa(rel: str) -> dict[str, float]:
    txt = read(rel)
    return {
        "generic_cells": int(must_match(r"^GENERIC_CELLS=(\d+)", txt, rel).group(1)),
        "ltp": int(must_match(r"^GENERIC_LTP_NOFF=(\d+)", txt, rel).group(1)),
        "area": float(must_match(r"^NANGATE45_AREA_UM2=([\d.]+)", txt, rel).group(1)),
        "abc_ps": float(must_match(r"Delay\s*=\s*([\d.]+)\s*ps", txt, rel).group(1)),
    }


def parse_opensta_s2(rel: str, tag: str) -> tuple[float, int]:
    txt = read(rel)
    err = int(must_match(rf"===\s+{re.escape(tag)}\s+\(Error_count=(\d+)\)", txt, f"{rel}:{tag}").group(1))
    sec = must_match(
        rf"===\s+\({re.escape(tag)}\)\s+WORST REG-TO-OUT.*?([\d.]+)\s+data arrival time",
        txt,
        f"{rel}:{tag}:S2",
    )
    return float(sec.group(1)), err


def main() -> int:
    print("=== CIE 2026 XiangShan vdot Offline Evidence Audit ===")

    # 1. Stage 1 + Decode disjointness
    s1 = read("stage1_vadd_verify.txt")
    check(
        "Stage 1 hello & vadd isolation",
        ("hello xiangshan, I am niKeZhiWoLengNuan" in s1)
        and ("LANE_B=220044" in s1)
        and ("FAILS=0" in s1),
        "hello xiangshan + LANE_B=220044 + FAILS=0",
    )
    dec = read("decode_disjoint.txt")
    check(
        "Decode disjointness (471 entries)",
        ("RESULT: PASS" in dec) and ("471" in dec) and ("Zvdot4a8i (funct6+funct3) 重叠数: 0" in dec),
        "471 entries / 110,685 pairs / 0 overlaps + Zvdot4a8i 0 overlap",
    )

    # 2. Full-core DiffTest & Clean-RTL Traps
    df_fam = read("difftest_family_370.summary.txt")
    fam_chk = int(must_match(r"TOTAL_CHECKS=(\d+)\s+FAILS=0", df_fam, "fam_chk").group(1))
    fam_ins = int(must_match(r"Core-0 instrCnt = ([\d,]+)", df_fam, "fam_ins").group(1).replace(",", ""))
    df_s16 = read("difftest_sew16_110.summary.txt")
    s16_chk = int(must_match(r"SEW16_CHECKS=(\d+)\s+FAILS=0", df_s16, "s16_chk").group(1))
    s16_ins = int(must_match(r"Core-0 instrCnt = ([\d,]+)", df_s16, "s16_ins").group(1).replace(",", ""))
    check(
        "Full-core DiffTest (480 checks)",
        fam_chk == 370 and s16_chk == 110 and (fam_ins + s16_ins) == 88143,
        f"370+{s16_chk}={fam_chk+s16_chk} checks, {fam_ins:,}+{s16_ins:,}={fam_ins+s16_ins:,} instrs, 0 fails",
    )
    tr = read("traps_illegal_16.summary.txt")
    check(
        "Illegal-config traps (clean RTL)",
        ("TRAP_CHECKS=16 FAILS=0" in tr) and ("RESULT: PASS" in tr),
        "16/16 illegal traps PASS",
    )

    # 3. Formal Z3 & Verilator 3.15M random + toggle isolation
    z3 = read("formal_z3_equiv.log")
    check(
        "Z3 formal proof (QF_BV)",
        "UNSAT=12/12, FAULT_INJ=2/2_SAT" in z3,
        "12/12 UNSAT + 2/2 fault-injection SAT",
    )
    total_vec = 0
    for vl in (64, 128, 256):
        vlog = read(f"verilator_unit_vlen{vl}.log")
        m = must_match(r"TOTAL_VECTORS=(\d+)\s+TOTAL_FAILS=0\s+RESULT=PASS", vlog, f"vlen{vl}")
        total_vec += int(m.group(1))
    v128 = read("verilator_unit_vlen128.log")
    out_diff_ok = len(re.findall(r"OUT_DIFF=0", v128)) == 4
    check(
        "Verilator RTL random (3 VLENs)",
        total_vec == 3150000 and out_diff_ok and ("ALL_RED=100.00%" in v128) and ("ALL_RED= 78.82%" in v128),
        f"{total_vec:,} vectors 0 fails; isolation 41.07%->0.00%, mixed -78.82%, 4/4 OUT_DIFF=0",
    )

    # 4. L1 / L2 / GEMV / PERF ablation / L3 / stories260K
    l1 = read("bench_l1_peak.summary.txt")
    def slope(key: str) -> float:
        m = must_match(rf"{key}:\s+N200=(\d+)\s+N400=(\d+)\s+N800=(\d+)", l1, key)
        n200, n400, n800 = map(int, m.groups())
        s1_v, s2_v = (n400 - n200) / 200.0, (n800 - n400) / 400.0
        assert abs(s1_v - s2_v) < 1e-9, f"non-linear slope for {key}"
        return s2_v
    l1_base, l1_vd, l1_raw, l1_4w = slope("L1_base_contest"), slope("L1_vdot_indep"), slope("L1_vdot16_acc_raw"), slope("L1_vdot16_acc_4way")
    check(
        "L1 peak slope & RAW (R^2=1.000000)",
        abs(l1_base - 4.0) < 1e-6 and abs(l1_vd - 1.0) < 1e-6 and abs(l1_raw - 7.0) < 1e-6 and abs(l1_4w / 4.0 - 1.75) < 1e-6,
        f"base={l1_base:.3f} vs vdot={l1_vd:.3f} ({l1_base/l1_vd:.2f}x); RAW={l1_raw:.3f}, 4-way={l1_4w/4:.3f}",
    )

    l2 = read("bench_l2_long_dot.summary.txt")
    l2_sc = int(must_match(r"L2_scalar\s+res=\w+\s+cyc=(\d+).*OK", l2, "l2_sc").group(1))
    l2_rvv = int(must_match(r"L2_rvv_4way_vwadd\s+res=\w+\s+cyc=(\d+).*OK", l2, "l2_rvv").group(1))
    l2_v8 = int(must_match(r"L2_vdot8\s+res=\w+\s+cyc=(\d+).*OK", l2, "l2_v8").group(1))
    l2_v16 = int(must_match(r"L2_vdot16_acc\s+res=\w+\s+cyc=(\d+).*OK", l2, "l2_v16").group(1))
    check(
        "L2 K=1024 long dot",
        l2_rvv == 586 and l2_v16 == 366 and l2_v8 == 1020,
        f"586->366 ({l2_rvv/l2_v16:.2f}x vs 4-way RVV, {l2_sc/l2_v16:.2f}x vs scalar; contest vdot8={l2_v8})",
    )

    gm = read("bench_gemv_memwall.summary.txt")
    g4_rvv = int(must_match(r"4KB_HOT_16x256\s+rvv4\s+cyc=(\d+).*OK", gm, "g4_rvv").group(1))
    g4_vd4 = int(must_match(r"4KB_HOT_16x256\s+vd4\s+cyc=(\d+).*OK", gm, "g4_vd4").group(1))
    g4_vd8 = int(must_match(r"4KB_HOT_16x256\s+vd8\s+cyc=(\d+).*OK", gm, "g4_vd8").group(1))
    g128_rvv = int(must_match(r"128KB_COLD_128x1K\s+rvv4\s+cyc=(\d+).*OK", gm, "g128_rvv").group(1))
    g128_vd4 = int(must_match(r"128KB_COLD_128x1K\s+vd4\s+cyc=(\d+).*OK", gm, "g128_vd4").group(1))
    g128_vd8 = int(must_match(r"128KB_COLD_128x1K\s+vd8\s+cyc=(\d+).*OK", gm, "g128_vd8").group(1))
    check(
        "GEMV memory-wall curve (4KB->128KB)",
        g4_vd8 < g4_vd4 and g128_vd4 < g128_vd8 and round(g4_rvv / g4_vd4, 2) == 2.12 and round(g128_rvv / g128_vd4, 2) == 2.66,
        f"4KB: {g4_rvv}/{g4_vd4}={g4_rvv/g4_vd4:.2f}x (vd8={g4_vd8}); 128KB: {g128_rvv}/{g128_vd4}={g128_rvv/g128_vd4:.2f}x (vd4<vd8={g128_vd8})",
    )

    gp = read("bench_gemv_perf_ablation.summary.txt")
    check(
        "GEMV 128KB [PERF] counter ablation",
        ("cksum match=0x84594800" in gp) and ("2.19x" in gp) and ("1.79x" in gp) and ("0.53x" in gp),
        "vd4=22,214 vs vd8=22,882 (cksum=0x84594800); L1 stride -43.7%, merge 0.53x, L2 A->D 2.19x",
    )

    l3 = read("bench_l3_proxy_layer.summary.txt")
    l3_rvv = int(must_match(r"LLM_layer_rvv_4row\s+cyc=(\d+).*OK", l3, "l3_rvv").group(1))
    l3_vd4 = int(must_match(r"LLM_layer_vdot16_4row\s+cyc=(\d+).*OK", l3, "l3_vd4").group(1))
    check(
        "W8A8 proxy micro-layer",
        l3_rvv == 11326 and l3_vd4 == 6084,
        f"11,326->6,084 ({l3_rvv/l3_vd4:.2f}x vs 4-row RVV)",
    )

    s260 = read("bench_stories260k_llm.summary.txt")
    s_rvv = int(must_match(r"S260K_rvv_4row\s+cyc=(\d+).*toks=403,407\s+BIT_EXACT_OK", s260, "s_rvv").group(1))
    s_vd4 = int(must_match(r"S260K_vdot16_4row\s+cyc=(\d+).*toks=403,407\s+BIT_EXACT_OK", s260, "s_vd4").group(1))
    s_vd8 = int(must_match(r"S260K_vdot16_8row\s+cyc=(\d+).*toks=403,407\s+BIT_EXACT_OK", s260, "s_vd8").group(1))
    check(
        "Real 5-layer stories260K LLM",
        s_rvv == 562401 and s_vd4 == 317060 and s_vd8 == 278279,
        f"4-row {s_rvv/s_vd4:.2f}x (317,060), 8-row {s_rvv/s_vd8:.2f}x (278,279), BIT_EXACT_OK",
    )

    # 5. 45nm PPA & OpenSTA across VLEN=64/128/256
    p_base = parse_ppa("ppa_vlen128_baseline.txt")
    p_min = parse_ppa("ppa_vlen128_contest_min.txt")
    p_pre = parse_ppa("ppa_vlen128_pre_bypass.txt")
    p_fin = parse_ppa("ppa_vlen128_final.txt")
    p64_b, p64_f = parse_ppa("ppa_vlen64_baseline.txt"), parse_ppa("ppa_vlen64_final.txt")
    p256_b, p256_f = parse_ppa("ppa_vlen256_baseline.txt"), parse_ppa("ppa_vlen256_final.txt")

    ltp_all_58 = all(d["ltp"] == 58 for d in (p_base, p_min, p_pre, p_fin, p64_b, p64_f, p256_b, p256_f))
    d_min = (p_min["area"] / p_base["area"] - 1) * 100
    d_pre = (p_pre["area"] / p_base["area"] - 1) * 100
    d_fin = (p_fin["area"] / p_base["area"] - 1) * 100
    d_64 = (p64_f["area"] / p64_b["area"] - 1) * 100
    d_256 = (p256_f["area"] / p256_b["area"] - 1) * 100
    check(
        "45nm PPA & VLEN=64/128/256 scaling",
        ltp_all_58
        and round(d_min, 2) == 1.46
        and round(d_pre, 2) == 6.19
        and round(d_fin, 2) == 4.62
        and round(d_64, 2) == 4.01
        and round(d_256, 2) == 4.15,
        f"contest +{d_min:.2f}%, pre +{d_pre:.2f}%, final +{d_fin:.2f}% (VLEN64 +{d_64:.2f}%, VLEN256 +{d_256:.2f}%), ltp=58",
    )

    s2_b, e_b = parse_opensta_s2("opensta_vlen128_4pt.txt", "baseline_clean")
    s2_m, e_m = parse_opensta_s2("opensta_vlen128_4pt.txt", "contest_min_clean")
    s2_p, e_p = parse_opensta_s2("opensta_vlen128_4pt.txt", "pre_bypass")
    s2_f, e_f = parse_opensta_s2("opensta_vlen128_4pt.txt", "final")
    s2_cut = (1.0 - s2_f / s2_p) * 100
    check(
        "OpenSTA 2.0.17 4-point S2 timing",
        (e_b == e_m == e_p == e_f == 0)
        and round(s2_b, 3) == 2.157
        and round(s2_m, 3) == 2.875
        and round(s2_p, 3) == 3.034
        and round(s2_f, 3) == 2.286,
        f"base={s2_b:.3f} -> pre={s2_p:.3f} -> final={s2_f:.3f} ns (-{s2_cut:.1f}%), Error_count=0",
    )

    # 6. Markdown links, BOM, and CRLF hygiene
    broken, bom, crlf = [], [], []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or ".git" in p.parts:
            continue
        if p.suffix in {".md", ".txt", ".log", ".c", ".h", ".cpp", ".sh", ".py", ".ld"}:
            raw = p.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                bom.append(str(p.relative_to(ROOT)))
            if b"\r\n" in raw:
                crlf.append(str(p.relative_to(ROOT)))
            if p.suffix == ".md":
                s = raw.decode("utf-8")
                for m in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", s):
                    tgt = m.group(1).split("#")[0].strip()
                    if not tgt or tgt.startswith(("http://", "https://", "mailto:")):
                        continue
                    if not (p.parent / tgt).resolve().exists():
                        broken.append(f"{p.relative_to(ROOT)} -> {tgt}")
    check(
        "Repo hygiene (links / BOM / CRLF)",
        not broken and not bom and not crlf,
        f"broken_links={len(broken)}, bom={len(bom)}, crlf={len(crlf)}",
    )

    print(f"\nSUMMARY: {passed}/{passed + failed} checks PASSED, {failed} FAILED")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
