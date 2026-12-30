# 实测与验证证据索引

本目录按实验与验证类别归档全部最终版实测输出，与 `code/`、`scripts/` 一一对应：

| 证据文件 | 对应源码 / 脚本 | 说明 |
|---|---|---|
| [`stage1_vadd_verify.txt`](stage1_vadd_verify.txt) | `code/tests/stage1_vadd_demo.c` | 阶段一 `hello xiangshan`、`vadd.vv`、4 组跨字节隔离 DiffTest 输出与 VFEX2 波形节拍摘要 |
| [`decode_disjoint.txt`](decode_disjoint.txt) | `scripts/check-decode-disjoint.py` | 香山 `VecDecoder` 全表 471 条（110,685 对）及 `Zvdot4a8i` 槽位 0 重叠验证 |
| [`objdump_vdot_demo.txt`](objdump_vdot_demo.txt) | `patches/binutils-2.42-vdot.diff` | GNU Binutils 2.42 `objdump` 反汇编全部 5 条 `vdot` 指令实测输出 |
| [`difftest_family_370.summary.txt`](difftest_family_370.summary.txt) | `code/tests/test_vdot_family_diff.c` | 主家族 370 断言（63,286 提交指令）全核锁步 DiffTest 0 失配日志 |
| [`difftest_sew16_110.summary.txt`](difftest_sew16_110.summary.txt) | `code/tests/test_sew16_diff.c` | `SEW=16` 多态 110 断言（24,857 提交指令）全核锁步 DiffTest 0 失配日志 |
| [`traps_illegal_16.summary.txt`](traps_illegal_16.summary.txt) | `code/tests/test_vdot_traps_clean.c` | 16 项非法配置（`vm=0` / 越界 `SEW` / `LMUL≠m1` / `vstart≠0`）纯净 RTL 陷阱自检日志 |
| [`formal_z3_equiv.log`](formal_z3_equiv.log) | `code/formal/prove_vdot_z3.py` | Z3 算术归约数据通路模型 12/12 `UNSAT` + 2/2 故障注入 `SAT` 证明日志 |
| [`verilator_unit_vlen128.log`](verilator_unit_vlen128.log) | `code/verif/run_verilator_unit.sh` | `VLEN=128` 单元级 1,050,000 次随机 0 错 + 4 组操作数隔离翻转率实测 |
| [`verilator_unit_vlen64.log`](verilator_unit_vlen64.log) | `code/verif/sim_1m_random_vlen64.cpp` | `VLEN=64`（1×`VIMac64b`）单元级 1,050,000 次随机 0 错日志 |
| [`verilator_unit_vlen256.log`](verilator_unit_vlen256.log) | `code/verif/sim_1m_random_vlen256.cpp` | `VLEN=256`（4×`VIMac64b`）单元级 1,050,000 次随机 0 错日志 |
| [`wave_800_burst.txt`](wave_800_burst.txt) | `code/bench/bench_l1_peak.c` | 800 条连续 `vdot.vv` 全核波形逐拍统计（1 条/拍吞吐、2 拍延迟） |
| [`bench_l1_peak.summary.txt`](bench_l1_peak.summary.txt) | `code/bench/bench_l1_peak.c` | L1 峰值斜率法（`R²=1.000000`）与 7 拍 RAW / 4 路交错实测 |
| [`bench_l2_long_dot.summary.txt`](bench_l2_long_dot.summary.txt) | `code/bench/bench_l2_long_dot.c` | L2 `K=1024` 长内积（标量 / 朴素 RVV / 4 路强 RVV / `vdot` 家族）实测 |
| [`bench_gemv_memwall.summary.txt`](bench_gemv_memwall.summary.txt) | `code/bench/bench_gemv_memwall.c` | GEMV 4KB→128KB 跨 64KB L1D 冷热访存墙曲线实测 |
| [`bench_gemv_perf_ablation.summary.txt`](bench_gemv_perf_ablation.summary.txt) | `code/bench/bench_gemv_perf_ablation.c` | 128KB 冷权重 GEMV 4 行 vs 8 行独立硬件 `[PERF]` 计数器消融（L1 预取 / MissQueue / L2 A→D 延迟 / Bank 冲突） |
| [`bench_issue_bw.summary.txt`](bench_issue_bw.summary.txt) | `code/bench/bench_issue_bw.c` | 向量发射端口带宽诊断（纯 `vdot16.acc` / 纯 `vle8` / 交替配对） |
| [`bench_l3_proxy_layer.summary.txt`](bench_l3_proxy_layer.summary.txt) | `code/bench/bench_l3_proxy_layer.c` | W8A8 整数代理微层（11,776 MACs）全核实测 |
| [`bench_stories260k_llm.summary.txt`](bench_stories260k_llm.summary.txt) | `code/bench/bench_stories260k_llm.c` | 真实 5 层 `stories260K` 整网端到端实测（含完整 FP32 非线性算子） |
| [`ppa_vlen128_baseline.txt`](ppa_vlen128_baseline.txt) · [`ppa_vlen128_contest_min.txt`](ppa_vlen128_contest_min.txt) · [`ppa_vlen128_pre_bypass.txt`](ppa_vlen128_pre_bypass.txt) · [`ppa_vlen128_final.txt`](ppa_vlen128_final.txt) | `code/synth/run_ppa_nangate45.sh` | `VLEN=128` 四点同口径 Nangate 45nm 综合面积与 `ltp` 报告 |
| [`opensta_vlen128_4pt.txt`](opensta_vlen128_4pt.txt) | `code/synth/run_opensta_4pt.sh` | `VLEN=128` 四点 OpenSTA 2.0.17 静态时序分析报告（2.0 ns SDC） |
| [`ppa_vlen64_baseline.txt`](ppa_vlen64_baseline.txt) · [`ppa_vlen64_final.txt`](ppa_vlen64_final.txt) · [`opensta_vlen64.txt`](opensta_vlen64.txt) | `code/synth/run_ppa_nangate45.sh` / `run_opensta_4pt.sh` | `VLEN=64`（1×`VIMac64b`）基线与最终版 45nm PPA 与 OpenSTA 报告 |
| [`ppa_vlen256_baseline.txt`](ppa_vlen256_baseline.txt) · [`ppa_vlen256_final.txt`](ppa_vlen256_final.txt) · [`opensta_vlen256.txt`](opensta_vlen256.txt) | `code/synth/run_ppa_nangate45.sh` / `run_opensta_4pt.sh` | `VLEN=256`（4×`VIMac64b`）基线与最终版 45nm PPA 与 OpenSTA 报告 |
