"""analyze_results.py —— 按''主张''重排的汇总表（替代 analyze_matrix.py）

输出（写入 results/）：
  final_table1_main.csv       主对照：hard vs soft(α=300)，并附 α=50 作对照
  final_table2_mechanism.csv  机制：trace 上的当前解违约量统计
  final_table3_failures.csv   失败运行清单

配对差定义为 soft − hard：>0 表示 soft 更差，<0 表示 soft 更好。
"""

import csv
import os
import statistics as st
from collections import defaultdict
from itertools import product

from paths import RESULTS

INSTS = ["R101", "R102", "R103", "R201", "R202", "R203"]
SEEDS = [1, 2, 3, 4, 5]
ALPHA_MAIN = 300.0
ALPHA_SMALL = 50.0


def read_matrix():
    with open(os.path.join(RESULTS, "matrix.csv"), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def exact_p(diffs):
    """双侧精确符号翻转检验；n=5 时最小可达 p = 0.0625。"""
    obs = abs(sum(diffs) / len(diffs))
    cnt = tot = 0
    for sgn in product((1, -1), repeat=len(diffs)):
        tot += 1
        if abs(sum(s * d for s, d in zip(sgn, diffs)) / len(diffs)) >= obs - 1e-12:
            cnt += 1
    return cnt / tot


def trace_stats(inst, mode, alpha, seed):
    p = os.path.join(RESULTS, "traces", f"{inst}_{mode}_a{int(alpha)}_s{seed}.csv")
    tv = []
    with open(p, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            tv.append(float(r["cur_twv"]))
    return max(tv), tv[-1], sum(1 for v in tv if v > 1e-9) / len(tv)


def main():
    rows = read_matrix()

    best = defaultdict(dict)
    for r in rows:
        best[(r["inst"], r["mode"], float(r["alpha"]))][int(r["seed"])] = float(r["best_d"])

    # ---------- 表 1：主对照 ----------
    t1 = []
    print("=" * 100)
    print("表 1  主对照：hard vs soft α=300（配对差 = soft − hard；配对均值 >0 表示 soft 更差）")
    print("=" * 100)
    print(f"{'实例':<6}{'hard':>16}{'soft α=300':>16}{'变化':>8}{'配对均值':>9}"
          f"{'配对sd':>8}{'胜出':>6}{'p':>8}")
    print("-" * 100)

    for inst in INSTS:
        h = [best[(inst, "hard", 0.0)][s] for s in SEEDS]
        v = [best[(inst, "soft", ALPHA_MAIN)][s] for s in SEEDS]
        d = [b - a for a, b in zip(h, v)]
        wins = sum(1 for a, b in zip(h, v) if b < a)
        p = exact_p(d)
        delta = 100.0 * (st.mean(v) - st.mean(h)) / st.mean(h)

        print(f"{inst:<6}{st.mean(h):>9.1f}±{st.stdev(h):<6.1f}"
              f"{st.mean(v):>9.1f}±{st.stdev(v):<6.1f}{delta:>+7.2f}%"
              f"{st.mean(d):>9.1f}{st.stdev(d):>8.1f}{wins:>4}/5{p:>8.4f}")

        t1.append({
            "inst": inst,
            "start_d": rows[0]["start_d"] if False else next(
                r["start_d"] for r in rows if r["inst"] == inst),
            "hard_mean": round(st.mean(h), 2), "hard_sd": round(st.stdev(h), 2),
            "soft300_mean": round(st.mean(v), 2), "soft300_sd": round(st.stdev(v), 2),
            "delta_pct": round(delta, 2),
            "paired_mean_soft_minus_hard": round(st.mean(d), 2),
            "paired_sd": round(st.stdev(d), 2),
            "wins": wins, "p_exact": p,
        })

    # ---------- 表 2：机制 ----------
    t2 = []
    print()
    print("=" * 100)
    print("表 2  机制：trace 上''当前解''的时间窗违约量（5 个种子的均值）")
    print("=" * 100)
    print(f"{'实例':<6}{'配置':<12}{'峰值(分)':>10}{'末值(分)':>10}{'不可行时刻占比':>16}")
    print("-" * 100)
    for inst in INSTS:
        for mode, alpha in [("hard", 0.0), ("soft", ALPHA_SMALL), ("soft", ALPHA_MAIN)]:
            st_ = [trace_stats(inst, mode, alpha, s) for s in SEEDS]
            mx = st.mean(x[0] for x in st_)
            last = st.mean(x[1] for x in st_)
            frac = st.mean(x[2] for x in st_)
            label = "hard" if mode == "hard" else f"soft α={int(alpha)}"
            print(f"{inst:<6}{label:<12}{mx:>10.2f}{last:>10.2f}{frac:>15.1%}")
            t2.append({"inst": inst, "config": label,
                       "max_twv": round(mx, 3), "last_twv": round(last, 3),
                       "frac_infeasible": round(frac, 4)})
        print()

    # ---------- 表 3：失败运行 ----------
    t3 = []
    print("=" * 100)
    print("表 3  失败运行（结束时仍在不可行区，或完全没有改进）")
    print("=" * 100)
    for r in rows:
        et, b, sd_ = float(r["end_twv"]), float(r["best_d"]), float(r["start_d"])
        if et > 1e-9 or b >= sd_ - 1e-9:
            t3.append(r)
            print(f"  {r['inst']} {r['mode']:<4} α={int(float(r['alpha'])):<3} seed={r['seed']}: "
                  f"best_d={b:.1f} (起点 {sd_:.1f}) 结束违约={et:.1f}")
    if not t3:
        print("  无")

    def dump(fn, data):
        p = os.path.join(RESULTS, fn)
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(data[0].keys()))
            w.writeheader()
            w.writerows(data)
        print("已写入", p)

    print()
    dump("final_table1_main.csv", t1)
    dump("final_table2_mechanism.csv", t2)
    if t3:
        dump("final_table3_failures.csv", t3)

    print()
    print("注意：n=5 时双侧精确检验最小可达 p = 0.0625，因此只能报''方向一致 + 效应量''。")


if __name__ == "__main__":
    main()