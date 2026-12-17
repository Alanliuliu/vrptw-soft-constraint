"""run_sweep.py —— 罚系数 alpha 敏感性扫描

hard 不依赖 alpha，只跑 soft；同时跑 hard 作为参照线。
输出 results/sweep_alpha.csv，并打印每个 alpha 的平均最好可行解。
"""

import csv
import os

from construct import construct
from data import parse_instance
from paths import RESULTS, instance_path
from sa import sa
from solution import eval_sol

INSTANCES = ["R101", "R201"]
ALPHAS = [5, 20, 50, 100, 300]
SEEDS = [1, 2, 3]
BUDGET = 200000
T0, TEND = 20.0, 0.05


def main():
    os.makedirs(RESULTS, exist_ok=True)
    out_path = os.path.join(RESULTS, "sweep_alpha.csv")
    rows = []

    print(f"{'实例':<6}{'策略':<16}{'最好可行解(3种子均值)':>22}{'可行比例':>10}"
          f"{'结束时违约':>11}")
    print("-" * 70)

    for name in INSTANCES:
        inst = parse_instance(instance_path(name))
        sol0 = construct(inst)
        start = eval_sol(sol0, inst)[0]
        print(f"{name:<6}{'起点':<16}{start:>22.1f}")

        # hard 参照
        hd, hf, he = [], [], []
        for s in SEEDS:
            r = sa(inst, sol0, mode="hard", budget=BUDGET, seed=s, T0=T0, Tend=TEND)
            hd.append(r["best_d"]); hf.append(r["feas_rate"]); he.append(r["end_twv"])
            rows.append([name, "hard", 0, s, round(start, 2), round(r["best_d"], 2),
                         round(r["feas_rate"], 4), round(r["end_twv"], 1)])
        print(f"{'':<6}{'hard':<16}{sum(hd)/len(hd):>22.1f}"
              f"{sum(hf)/len(hf):>10.2%}{sum(he)/len(he):>11.1f}")

        # soft 扫描
        for a in ALPHAS:
            bd, bf, be = [], [], []
            for s in SEEDS:
                r = sa(inst, sol0, mode="soft", alpha=a, budget=BUDGET,
                       seed=s, T0=T0, Tend=TEND)
                bd.append(r["best_d"]); bf.append(r["feas_rate"]); be.append(r["end_twv"])
                rows.append([name, "soft", a, s, round(start, 2), round(r["best_d"], 2),
                             round(r["feas_rate"], 4), round(r["end_twv"], 1)])
            print(f"{'':<6}{'soft a=' + str(a):<16}{sum(bd)/len(bd):>22.1f}"
                  f"{sum(bf)/len(bf):>10.2%}{sum(be)/len(be):>11.1f}")
        print()

    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["inst", "mode", "alpha", "seed", "start_d", "best_d",
                    "feas_rate", "end_twv"])
        w.writerows(rows)
    print("已写入", out_path)


if __name__ == "__main__":
    main()