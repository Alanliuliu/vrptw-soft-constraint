"""run_matrix.py —— 主实验矩阵

  6 个实例（R101-103 紧窗 / R201-203 松窗）
  × {hard, soft(alpha=50), soft(alpha=300)}
  × 5 个种子
  预算 1,000,000 次移动评价

输出：
  results/matrix.csv          每次运行一行
  results/traces/*.csv        每次运行的收敛轨迹
"""

import csv
import os
import statistics as st
import time

from construct import construct
from data import parse_instance
from paths import RESULTS, instance_path
from sa import sa
from solution import eval_sol

INSTANCES = ["R101", "R102", "R103", "R201", "R202", "R203"]
SEEDS = [1, 2, 3, 4, 5]
ALPHAS = [50.0, 300.0]
BUDGET = 1_000_000
T0, TEND = 20.0, 0.05

FIELDS = ["inst", "mode", "alpha", "seed", "budget", "start_d", "best_d",
          "routes", "feas_rate", "end_twv", "elapsed_s"]


def main():
    os.makedirs(RESULTS, exist_ok=True)
    tdir = os.path.join(RESULTS, "traces")
    os.makedirs(tdir, exist_ok=True)

    rows = []
    agg = {}

    for name in INSTANCES:
        inst = parse_instance(instance_path(name))
        sol0 = construct(inst)
        start_d = eval_sol(sol0, inst)[0]

        configs = [("hard", 0.0)] + [("soft", a) for a in ALPHAS]
        for mode, alpha in configs:
            for seed in SEEDS:
                t0 = time.time()
                r = sa(inst, sol0, mode=mode, alpha=alpha, budget=BUDGET,
                       seed=seed, T0=T0, Tend=TEND)
                el = time.time() - t0

                row = {
                    "inst": name, "mode": mode, "alpha": alpha, "seed": seed,
                    "budget": BUDGET, "start_d": round(start_d, 2),
                    "best_d": round(r["best_d"], 2),
                    "routes": len([x for x in r["best_sol"] if x]),
                    "feas_rate": round(r["feas_rate"], 5),
                    "end_twv": round(r["end_twv"], 2),
                    "elapsed_s": round(el, 2),
                }
                rows.append(row)
                agg.setdefault((name, mode, alpha), []).append(r["best_d"])

                tag = f"{name}_{mode}_a{int(alpha)}_s{seed}"
                with open(os.path.join(tdir, tag + ".csv"), "w",
                          newline="", encoding="utf-8") as fh:
                    w = csv.writer(fh)
                    w.writerow(["iter", "best_d", "window_feas_rate", "cur_twv"])
                    for it, bd, fr, tv in r["trace"]:
                        w.writerow([it, round(bd, 2), round(fr, 4), round(tv, 2)])

                print(f"  {name} {mode:<4} a={int(alpha):<3} seed={seed} "
                      f"best={r['best_d']:.2f} 违约={r['end_twv']:.1f} {el:.1f}s",
                      flush=True)

    with open(os.path.join(RESULTS, "matrix.csv"), "w",
              newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    # ---------- 汇总 ----------
    print()
    print(f"{'实例':<6}{'策略':<14}{'均值':>10}{'标准差':>9}"
          f"{'相对 hard':>11}{'es 违约':>9}")
    print("-" * 62)
    for name in INSTANCES:
        base = st.mean(agg[(name, "hard", 0.0)])
        for mode, alpha in [("hard", 0.0)] + [("soft", a) for a in ALPHAS]:
            vs = agg[(name, mode, alpha)]
            m, s = st.mean(vs), st.pstdev(vs)
            label = mode if mode == "hard" else f"soft a={int(alpha)}"
            diff = "" if mode == "hard" else f"{100 * (m - base) / base:+.1f}%"
            print(f"{name:<6}{label:<14}{m:>10.1f}{s:>9.1f}{diff:>11}")
        print()

    print("已写入", os.path.join(RESULTS, "matrix.csv"))


if __name__ == "__main__":
    main()