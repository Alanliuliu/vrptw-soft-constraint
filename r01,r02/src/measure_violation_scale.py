"""measure_violation_scale.py —— 参照尺度：随机 relocate 一旦造成违约，违约量有多大

对 6 个实例：从构造解出发，随机提 N 个 relocate 移动，
统计造成时间窗违约的移动占比、违约量中位数，并换算成 α=50 / 300 的罚金中位数。
输出 results/scale.csv，并给 make_figures_final.py 的 figC 画参照线用。
"""

import csv
import os
import random
import statistics as st

from construct import construct
from data import parse_instance
from moves import apply_relocate, propose_relocate
from paths import RESULTS, instance_path
from solution import route_metrics

INSTS = ["R101", "R102", "R103", "R201", "R202", "R203"]
N = 5000
SEED = 12345
T0 = 20.0


def quantile(sorted_vals, q):
    if not sorted_vals:
        return 0.0
    i = int(q * (len(sorted_vals) - 1))
    return sorted_vals[i]


def main():
    rows = []
    print(f"{'实例':<6}{'抽样':>6}{'违约占比':>9}{'违约量中位':>11}"
          f"{'P25':>8}{'P75':>8}{'罚金中位α=50':>14}{'α=300':>10}")
    print("-" * 74)

    for name in INSTS:
        inst = parse_instance(instance_path(name))
        sol0 = construct(inst)
        rng = random.Random(SEED)

        viol = []
        n_sampled = 0
        n_cap = 0

        while n_sampled < N:
            mv = propose_relocate(sol0, rng)
            if mv is None:
                break
            n_sampled += 1
            cand, aff = apply_relocate(sol0, mv)

            tw = 0.0
            cap_bad = False
            for i in aff:
                r = cand[i]
                if r:
                    _, tt, cc = route_metrics(r, inst)
                    tw += tt
                    if cc > 1e-9:
                        cap_bad = True
            if cap_bad:
                n_cap += 1
                continue
            if tw > 1e-9:
                viol.append(tw)

        viol.sort()
        med = quantile(viol, 0.5)
        row = {
            "inst": name,
            "n_sampled": n_sampled,
            "n_twv_violating": len(viol),
            "frac_violating": round(len(viol) / max(1, n_sampled), 4),
            "twv_p25": round(quantile(viol, 0.25), 2),
            "twv_median": round(med, 2),
            "twv_p75": round(quantile(viol, 0.75), 2),
            "pen50_median": round(50.0 * med, 1),
            "pen300_median": round(300.0 * med, 1),
            "T0": T0,
        }
        rows.append(row)
        print(f"{name:<6}{n_sampled:>6}{row['frac_violating']:>9.2%}"
              f"{row['twv_median']:>11.1f}{row['twv_p25']:>8.1f}{row['twv_p75']:>8.1f}"
              f"{row['pen50_median']:>14.0f}{row['pen300_median']:>10.0f}")

    path = os.path.join(RESULTS, "scale.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print()
    print("已写入", path)
    print("说明：这份表只作''尺度参照''，不进入主结论；它告诉你罚金是温度的多少倍。")


if __name__ == "__main__":
    main()