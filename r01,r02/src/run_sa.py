"""run_sa.py —— 跑一次模拟退火，把结果写进 results/

例子：
  python src\\run_sa.py --inst R101 --mode hard --budget 200000 --seed 1
  python src\\run_sa.py --inst R101 --mode soft --alpha 5 --budget 200000 --seed 1
"""

import argparse
import csv
import os
import time

from construct import construct
from data import parse_instance
from paths import RESULTS, instance_path
from sa import sa
from solution import eval_sol

SUMMARY = os.path.join(RESULTS, "summary.csv")
TRACES = os.path.join(RESULTS, "traces")

FIELDS = ["inst", "mode", "alpha", "budget", "seed", "T0", "Tend",
          "start_d", "best_d", "routes", "feas_rate", "elapsed_s"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--inst", default="R101")
    p.add_argument("--mode", default="hard", choices=["hard", "soft"])
    p.add_argument("--alpha", type=float, default=5.0)
    p.add_argument("--budget", type=int, default=200000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--T0", type=float, default=20.0)
    p.add_argument("--Tend", type=float, default=0.05)
    p.add_argument("--no-trace", action="store_true")
    a = p.parse_args()

    inst = parse_instance(instance_path(a.inst))
    sol0 = construct(inst)
    start_d = eval_sol(sol0, inst)[0]

    t0 = time.time()
    res = sa(inst, sol0, mode=a.mode, alpha=a.alpha, budget=a.budget,
             seed=a.seed, T0=a.T0, Tend=a.Tend)
    el = time.time() - t0

    row = {
        "inst": a.inst, "mode": a.mode, "alpha": a.alpha, "budget": a.budget,
        "seed": a.seed, "T0": a.T0, "Tend": a.Tend,
        "start_d": round(start_d, 2), "best_d": round(res["best_d"], 2),
        "routes": len([r for r in res["best_sol"] if r]),
        "feas_rate": round(res["feas_rate"], 4), "elapsed_s": round(el, 2),
    }

    os.makedirs(RESULTS, exist_ok=True)
    new = not os.path.exists(SUMMARY)
    with open(SUMMARY, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)

    if not a.no_trace:
        os.makedirs(TRACES, exist_ok=True)
        path = os.path.join(TRACES,
                            f"{a.inst}_{a.mode}_a{a.alpha}_s{a.seed}.csv")
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["iter", "best_d", "window_feas_rate", "cur_twv"])
            for it, bd, fr, tv in res["trace"]:
                w.writerow([it, round(bd, 2), round(fr, 4), round(tv, 2)])

    print(f"{a.inst}  {a.mode}  alpha={a.alpha}  seed={a.seed}  budget={a.budget}")
    print(f"  起点 {start_d:.2f} → 最好可行解 {res['best_d']:.2f}"
          f"（改进 {100.0 * (start_d - res['best_d']) / start_d:.1f}%）")
    print(f"  路线数 {row['routes']}   提议可行比例 {res['feas_rate']:.2%}"
          f"   耗时 {el:.2f}s")
    print(f"  结束时当前解：距离 {res['end_dist']:.2f}，时间窗违约 {res['end_twv']:.1f} 分钟"
          f"  ← >0 说明搜索停在不可行区")


if __name__ == "__main__":
    main()