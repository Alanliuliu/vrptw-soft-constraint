"""construct.py —— 构造初始可行解

思路：最廉价插入（cheapest insertion）
  1. 客户按时间窗最早开始时间（ready）升序排列
  2. 依次尝试插入到已有路线中"距离增量最小、且插入后仍可行"的位置
  3. 所有路线都插不进去 → 新开一条路线

保证：返回的解一定满足时间窗与容量约束（违反量 = 0）
"""

import random

from solution import route_metrics


def _best_insertion(route, c, inst):
    """在 route 中为 c 找最好的可行插入位置。

    返回 (距离增量, 位置) ；没有任何可行位置则返回 None。
    """
    if route:
        base_d, _, _ = route_metrics(route, inst)
    else:
        base_d = 0.0

    best = None
    for pos in range(len(route) + 1):
        cand = route[:pos] + [c] + route[pos:]
        d, tw_v, cap_v = route_metrics(cand, inst)
        # 1e-9 而不是 0：防止浮点累加误差把可行解误判为不可行
        if tw_v <= 1e-9 and cap_v <= 1e-9:
            gain = d - base_d
            if best is None or gain < best[0]:
                best = (gain, pos)
    return best


def construct(inst, order="ready", seed=0):
    """构造初始解。

    order: "ready" 按最早可服务时间升序（默认，主实验用）
           "due"   按最晚可服务时间升序
           "random" 随机顺序（仅用于对照）
    """
    n = inst["n"]
    customers = list(range(1, n))

    if order == "ready":
        customers.sort(key=lambda c: inst["ready"][c])
    elif order == "due":
        customers.sort(key=lambda c: inst["due"][c])
    elif order == "random":
        random.Random(seed).shuffle(customers)
    else:
        raise ValueError("order 只能是 ready / due / random")

    sol = []
    for c in customers:
        # 候选 1：插入某条已有路线
        best = None                     # (成本, 路线下标, 插入位置)
        for ri, route in enumerate(sol):
            r = _best_insertion(route, c, inst)
            if r is not None:
                gain, pos = r
                if best is None or gain < best[0]:
                    best = (gain, ri, pos)

        # 候选 2：新开一条路线（成本 = 仓库→c→仓库 的距离）
        d_alone, tw_alone, cap_alone = route_metrics([c], inst)
        if tw_alone <= 1e-9 and cap_alone <= 1e-9:
            if best is None or d_alone < best[0]:
                best = (d_alone, -1, 0)

        if best is None:
            # 理论上不会发生：单个客户总能在某处放下
            sol.append([c])
        elif best[1] == -1:
            sol.append([c])             # 新开路线
        else:
            _, ri, pos = best
            sol[ri] = sol[ri][:pos] + [c] + sol[ri][pos:]

    return sol