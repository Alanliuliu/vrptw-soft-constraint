"""sa.py —— 模拟退火主循环（hard / soft 两种可行性策略）

本实验固定车辆数（由构造解决定），目标只含行驶距离。

    hard:  f = 距离                          时间窗与容量都是硬约束，违反即拒绝
    soft:  f = 距离 + alpha × 时间窗违反量   时间窗可以暂时违反，按 alpha 计罚
                                             容量仍然是硬约束

两种模式的唯一差别是主循环里的 blocked 那一行。

为什么容量不软化：
  参考解里容量从来不是紧约束（R101 最大载重 121 / 容量 200；R201 275 / 1000）。
  保持容量硬约束，就能少调一个系数，也让"被放宽的约束只有时间窗"这句话成立。
"""

import math
import random

from moves import apply_relocate, propose_relocate
from solution import route_metrics


def sa(inst, sol0, mode="hard", alpha=5.0, budget=200_000, seed=0,
       T0=20.0, Tend=0.05, log_every=1000):
    assert mode in ("hard", "soft")
    rng = random.Random(seed)

    cur = list(sol0)                  # 浅拷贝；apply_relocate 不会改动原路线

    # 每条路线缓存 (距离, 时间窗违反)，避免每步重算整条解
    rd, rtw = [], []
    for r in cur:
        if r:
            dd, tt, _ = route_metrics(r, inst)
        else:
            dd, tt = 0.0, 0.0
        rd.append(dd)
        rtw.append(tt)

    dist = sum(rd)
    twv = sum(rtw)
    if twv > 1e-9:
        raise ValueError("初始解时间窗不可行，无法开始（construct 应保证可行）")

    def objective(d, t):
        return d if mode == "hard" else d + alpha * t

    f = objective(dist, twv)
    best_sol, best_d = cur, dist

    T = T0
    cool = (Tend / T0) ** (1.0 / budget)      # 几何降温，每步乘一次

    trace = []  # [(迭代, best_d, 窗口可行率, 当前解的时间窗违约量)]
    flags = []          # 最近 log_every 次提议是否可行
    n_feas = 0

    for it in range(budget):
        mv = propose_relocate(cur, rng)
        if mv is None:
            T *= cool
            continue

        cand, aff = apply_relocate(cur, mv)

        # 只重算受影响的 1~2 条路线
        d_new, t_new, cap_bad = dist, twv, False
        vals = []
        for i in aff:
            r = cand[i]
            if r:
                dd, tt, cc = route_metrics(r, inst)
            else:
                dd, tt, cc = 0.0, 0.0, 0.0
            if cc > 1e-9:
                cap_bad = True
            d_new += dd - rd[i]
            t_new += tt - rtw[i]
            vals.append((i, dd, tt))

        feasible = (not cap_bad) and (t_new <= 1e-9)
        n_feas += 1 if feasible else 0
        flags.append(1 if feasible else 0)

        # ↓↓↓ hard / soft 唯一的差别 ↓↓↓
        blocked = cap_bad or (mode == "hard" and t_new > 1e-9)

        if not blocked:
            f_new = objective(d_new, t_new)
            delta = f_new - f
            if delta <= 0.0 or rng.random() < math.exp(-min(50.0, delta / T)):
                cur = cand
                dist, twv, f = d_new, t_new, f_new
                for i, dd, tt in vals:
                    rd[i] = dd
                    rtw[i] = tt
                if feasible and dist < best_d - 1e-9:
                    best_sol, best_d = cur, dist

        T *= cool
        if len(flags) >= log_every:
            trace.append((it, best_d, sum(flags) / len(flags), twv))
            flags.clear()

    return {
        "best_sol": best_sol,
        "best_d": best_d,
        "feas_rate": n_feas / budget,
        "end_dist": dist,      # 搜索结束时"当前解"的距离
        "end_twv": twv,        # 搜索结束时"当前解"的时间窗违约量 —— 诊断用
        "trace": trace,
    }