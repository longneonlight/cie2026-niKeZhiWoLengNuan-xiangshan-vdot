# evidence/a8/ —— 预选期 GEMV 探索（历史记录）

本目录是预选阶段"用 vdot 加速 GEMV"的探索产物（K=32/64 的分块与调度对比、公平性实验）。

其中引用的源码 `tests/baseline/gemv_kernel*.c` 与日志 `evidence/final7/perf.log`
**已不在本仓库内**，因此这些结论不进入交付版的性能口径。

交付版性能口径见 `docs/03` §5 与 `evidence/reuse/minsweep.txt`：baseline **4.000 拍/轮**、
vdot **1.000 拍/轮** = **4.00×**（N=200/400/800 三点拟合，两侧 R²=1.000000）。

保留原因：说明我们探索过哪些方向、以及最终为什么没有走 GEMV 这条线。
