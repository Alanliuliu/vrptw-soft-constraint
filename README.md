# VRPTW 软约束 vs 硬约束：一个单变量对照实验

在带时间窗的车辆路径问题（VRPTW）中，检验「允许时间窗暂时被违反（罚函数法）」
是否比「违反即拒绝（硬约束）」更能帮助搜索找到更好的可行解。

**结论（先给答案）**：在固定罚系数、单点 relocate 邻域、固定车辆数、
10^6 次移动评价预算的设定下，未观察到稳定收益；机制诊断表明罚金比温度高
两个数量级，搜索被冻结在可行边界附近——不是「软约束无效」，而是
「在这组参数下软约束从未真正被启用」。

---

## 1. 环境与依赖

    Python >= 3.8
    pip install numpy matplotlib

- 其余全部为标准库（csv / statistics / random / os / math / argparse）。
- 数据为纯文本，已随仓库放在 data/raw/，无需联网。
- 无 GPU、无付费 API。CPU 单核即可。
- 运行环境：Windows 10，Python 3.x；全部命令在**项目根目录**执行。

---

## 2. 目录结构

    r01,r02/
    ├── data/
    │   ├── raw/                46 个文件：23 个实例 × (.txt, .sol)
    │   ├── README.md           数据来源与约定（本文件第 4 节同内容）
    │   └── bks.csv             参考值（可选）
    ├── src/                    16 个脚本（见第 6 节）
    ├── results/
    │   ├── matrix.csv          主实验 90 次运行（每行一次）
    │   ├── traces/             90 个 csv：每 1000 次评价一条记录
    │   ├── sweep_alpha.csv     α 扫描 36 次
    │   ├── scale.csv           违约量尺度参照（5000 次抽样）
    │   ├── summary.csv         run_sa.py 冒烟测试记录
    │   └── final_table*.csv    analyze_results.py 的输出
    └── figures/
        └── figA_convergence_grid.png

---

## 3. 快速开始（5 条命令）

    cd /d "<项目根目录>"
    python src\verify_eval.py        # 评价函数 vs 23 个 .sol（约 10-20 秒）
    python src\verify_construct.py   # 构造解 6 实例（约 2 秒）
    python src\verify_moves.py       # 邻域不变量/增量一致性（约 1 分钟）
    python src\run_matrix.py         # 主实验 90 次（约 6 分钟）
    python src\analyze_results.py    # 打印并写出结果表

任何一步失败就先修，不要往下跑（顺序不能反：尺子 → 起点 → 一步 → 实验）。

---

## 4. 数据：来源与约定

- 实例：Solomon (1987) VRPTW benchmark，100 客户版本。
  使用 R1（紧时间窗）12 个：R101–R112；R2（松时间窗）11 个：R201–R211。
  每个实例两个文件：.txt（问题数据）+ .sol（一组参考路线）。
- 获取方式：从 PyVRP/VRPLIB 仓库的 tests/data/cvrplib/Vrp-Set-Solomon/ 目录
  下载（浏览器下载整个仓库 ZIP 后复制），或运行 src/download_instances.py
  （需能访问 jsDelivr / raw.githubusercontent.com；失败请改用手动下载）。
- 数据校验：.txt 必须恰好 101 行客户数据（100 客户 + 仓库 0）；R101 容量 200，
  R201 容量 1000；.sol 必须含 Route 与 Cost 行。
- **距离约定（重要）**：d = floor(欧氏距离 * 10) / 10，即**截断到 1 位小数**。
  依据：参考 .sol 在此约定下代价与文件标注 Cost 逐位一致、时间窗违反为 0；
  全精度下会出现 0.07–0.40 分钟的微小违反（详见报告第 4 节）。
  该约定使本文数值比文献基准低 0.3%–0.6%，故本文**不与文献最优值做绝对比较**。
- .sol 是「距离最小解」（R101：20 车 / 1637.7），不是 SINTEF 官方字典序最优
  （19 车 / ≈1650.8）；因此它只用于校验评价函数，**不用于计算 gap**。

---

## 5. 运行顺序、参数与预期耗时

| 步骤 | 命令 | 关键参数 | 预期耗时 | 产出 |
|---|---|---|---|---|
| 1 | python src\verify_eval.py | — | 10–20 s | 打印 3 个玩具测试 + 23 个 .sol 结果 |
| 2 | python src\verify_construct.py | — | ~2 s | 6 实例可行性与距离倍数 |
| 3 | python src\verify_moves.py | — | ~1 min | 不变量、增量误差、可行率、耗时 |
| 4 | python src\run_sa.py --inst R101 --mode hard --budget 200000 --seed 1 | budget 20 万 | ~1 s | 追加 results/summary.csv + 1 个 trace |
| 5 | python src\run_sweep.py | α∈{5,20,50,100,300}、3 种子、20 万 | ~1 min | results/sweep_alpha.csv（36 行） |
| 6 | python src\run_matrix.py | 6 实例×3 配置×5 种子、100 万 | ~6 min | results/matrix.csv（90 行）+ traces/ |
| 7 | python src\measure_violation_scale.py | 每实例 5000 个随机移动 | ~20 s | results/scale.csv |
| 8 | python src\analyze_results.py | — | <5 s | 打印表 1–3，写 final_table*.csv |
| 9 | python src\make_figA.py | mean / 无阴影；--band、--agg median 可选 | ~10 s | figures/figA_convergence_grid.png |

参数（写死在脚本顶部；改常量即可）：

    SEEDS        = [1, 2, 3, 4, 5]
    BUDGET       = 1_000_000        # 主实验；α 扫描为 200_000
    T0, TEND     = 20.0, 0.05
    ALPHAS(主)   = [50.0, 300.0]
    ALPHAS(扫描) = [5, 20, 50, 100, 300]
    log_every    = 1000             # trace 每 1000 次评价记一行

注意：run_matrix.py 以写模式覆盖 results/matrix.csv 与 traces/；
同种子同参数下结果确定可复现，重跑前建议先备份 results/。

---

## 6. 脚本清单（src/）

| 文件 | 作用 | 主要接口 / 产出 |
|---|---|---|
| paths.py | 全项目统一路径（ROOT / DATA_RAW / RESULTS / FIGURES） | 供其他脚本 import |
| data.py | 解析 Solomon .txt → n、Q、D（截断 1 位小数）、dem、ready、due、svc | parse_instance(path) |
| solution.py | **评价函数（尺子）**：返回 (总距离, 时间窗违反, 超载) | route_metrics、eval_sol、read_solution |
| verify_eval.py | 校验评价函数：3 玩具测试 + 23 个 .sol（判据：违反=0） | 终端打印 PASS/FAIL |
| construct.py | 初始解：时窗升序 + 最便宜可行插入，兜底单开路线 | construct(inst) |
| verify_construct.py | 校验初始解：可行、覆盖、倍数、耗时 | 终端打印表 |
| moves.py | relocate 邻域：propose（不改解）/ apply（只复制受影响 1–2 条） | propose_relocate、apply_relocate |
| verify_moves.py | 校验邻域：不变量、增量=全量、可行率、耗时 | 终端打印表 |
| sa.py | **模拟退火主循环**：hard / soft 唯一差别在 blocked 一行 | sa(inst, sol0, mode, alpha, budget, seed, T0, Tend) |
| run_sa.py | 跑一次 SA，命令行参数，写 summary.csv + trace | --inst --mode --alpha --budget --seed |
| run_sweep.py | α 敏感性扫描（R101/R201，3 种子，20 万） | results/sweep_alpha.csv |
| run_matrix.py | 主实验 90 次（6 实例×3 配置×5 种子，100 万） | results/matrix.csv + traces/ |
| measure_violation_scale.py | 参照尺度：5000 个随机 relocate 的违约量中位数 | results/scale.csv |
| analyze_results.py | 汇总：均值±sd、配对比较、失败运行；写 final_table*.csv | 终端打印表 1–3 |
| make_figA.py | 图 A：6 实例收敛曲线（hard / α=300 / α=50） | figures/figA_convergence_grid.png |
| download_instances.py | 重新下载 46 个实例（可选，需联网） | data/raw/ |

---

## 7. 输出文件说明

| 文件 | 一行是什么 | 关键列 |
|---|---|---|
| results/matrix.csv | 一次运行（90 行） | inst, mode, alpha, seed, budget, start_d, best_d, routes, feas_rate, end_twv, elapsed_s |
| results/traces/*.csv | 一次运行的一条轨迹（每 1000 次评价） | iter, best_d, window_feas_rate, cur_twv |
| results/sweep_alpha.csv | α 扫描一次运行（36 行） | inst, mode, alpha, seed, start_d, best_d, feas_rate, end_twv |
| results/scale.csv | 一个实例的尺度参照（6 行） | inst, n_sampled, frac_violating, twv_median, pen50_median, pen300_median, T0 |
| results/summary.csv | run_sa.py 冒烟记录 | 同 matrix 的关键列 |

trace 文件名：{inst}_{mode}_a{alpha}_s{seed}.csv，例如 R101_hard_a0_s1.csv。

---

## 8. 结果验收（跑完应看到这些数）

评价函数自检：23 个实例 违反=0.00、客户覆盖完整、代价与标注一致；
R101 记为 20 条路线 / 1637.70，R201 记为 8 条路线 / 1143.20。

构造解（verify_construct）：6 实例全可行，距离为参考解的 1.22–1.89 倍。

邻域（verify_moves）：不变量 6/6 通过；增量与全量最大误差 5e-12；
随机移动可行率 1.7%–12.7%；单次评价 4–7 微秒。

主实验（matrix.csv，5 种子均值；α=300 为主对照）：

| 实例 | hard | soft α=300 | 变化 | 胜出种子 |
|---|---|---|---|---|
| R101 | 1705.6 ± 16.8 | 1736.6 ± 26.6 | +1.82% | 0/5 |
| R102 | 1526.3 ± 15.5 | 1527.9 ± 12.4 | +0.10% | 3/5 |
| R103 | 1263.8 ± 17.8 | 1267.0 ± 14.2 | +0.25% | 2/5 |
| R201 | 1263.0 ± 18.4 | 1234.8 ± 22.4 | -2.23% | 5/5 |
| R202 | 1093.3 ± 12.7 | 1107.0 ± 38.2 | +1.25% | 2/5 |
| R203 | 931.3 ± 42.7 | 929.1 ± 26.3 | -0.23% | 2/5 |

机制（scale.csv / analyze_results）：
随机 relocate 违约量中位 112–376 分钟；α=50 罚金中位 5625–18815；T0=20；
被接受违约峰值 α=50 为 0.92–1.96 分钟，α=300 为 0.00–0.20 分钟；
比值 57–409 倍。失败运行 5 个（全部 α=50：R101 s1/s2、R102 s2/s3/s4，
其中 R102 s4 的 best_d 等于起点 2044.6）。

---

## 9. 自检清单

- [ ] data/raw/ 有 46 个文件，R101 与 R201 各 101 行客户数据
- [ ] verify_eval.py：23/23 通过，R101 = 1637.70，R201 = 1143.20
- [ ] verify_construct.py：6/6 可行且通过
- [ ] verify_moves.py：增量误差 < 1e-6，可行率 1.7%–12.7%
- [ ] matrix.csv 有 90 行，budget 全为 1000000，每实例 3 配置 × 5 种子
- [ ] analyze_results.py 表 1 的胜出数：R101 为 0/5、R201 为 5/5
- [ ] figures/figA_convergence_grid.png：三线（hard 灰 / α=300 红 / α=50 蓝虚线），无方框字

---

## 10. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| ModuleNotFoundError: paths/data | 不在项目根目录运行 | cd 到根目录，命令写 src\xxx.py |
| .sol 校验出现 0.07–0.40 分钟违反 | 距离口径不是截断 1 位小数 | 检查 data.py 的 D 矩阵公式与 +1e-9 |
| 图中汉字显示为方框 | 缺中文字体配置 | make_figA.py 已做字体检测，按提示安装字体 |
| run_matrix 跑完数字与第 8 节不同 | 参数/种子被改动，或 matrix.csv 是旧文件 | 核对 BUDGET、SEEDS、ALPHAS；重跑 |
| download_instances 全部 FAIL | 网络不通 | 浏览器下载仓库 ZIP，手动复制到 data/raw/ |
| 运行极慢（单次 >60 s） | 某处做了全量重算 | 检查是否只重算受影响的 1–2 条路线 |

---

## 11. 已知局限

固定罚系数（未测动态/自适应）；邻域仅 relocate；车辆数由构造解固定，
不与文献最优值比较；n=5 个种子（精确检验最小可达 p=0.0625，不作显著性断言）；
α 扫描仅 R101/R201 两个实例；未使用预留测试实例；距离口径与文献差 0.3%–0.6%。

---

## 12. 数据与代码来源 / 引用

- 数据：Solomon (1987) VRPTW benchmark，取自 PyVRP/VRPLIB 仓库
  tests/data/cvrplib/Vrp-Set-Solomon/。
- 参考思想：Ohlmann & Thomas, *A Compressed-Annealing Heuristic for the
  Traveling Salesman Problem with Time Windows*, INFORMS J. Computing (2007)
  （变量罚 vs 静态罚）；Vidal 等 HGS 系列（自适应罚 + 可行/不可行双种群）。
- 全部搜索与验证代码为本文自写（AI 助手辅助编写，逐项用 23 个 .sol、
  玩具测试与增量一致性检验验证）；未直接调用现成 VRP 求解器。