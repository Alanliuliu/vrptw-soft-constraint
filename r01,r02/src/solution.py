"""solution.py —— 解的评价

约定：
  解  = 若干条路线的列表，例如 [[2, 21, 73], [5, 83]]
  路线 = 客户编号列表；编号 0 是仓库，不写在路线里
"""


def route_metrics(route, inst):
    """返回 (距离, 时间窗违反量, 超载量)，三个数分开给。"""
    D = inst["D"]
    ready = inst["ready"]
    due = inst["due"]
    svc = inst["svc"]
    dem = inst["dem"]

    load = 0.0
    for c in route:
        load += dem[c]
    cap_v = load - inst["Q"]
    if cap_v < 0.0:
        cap_v = 0.0

    t = 0.0
    prev = 0
    dist = 0.0
    tw_v = 0.0

    for c in route:
        leg = D[prev][c]
        dist += leg
        t += leg
        # 早到要等到开门；所以取 max
        start = t if t > ready[c] else ready[c]
        late = start - due[c]
        if late > 0.0:
            tw_v += late
        t = start + svc[c]
        prev = c

    # 回仓库这一段
    leg = D[prev][0]
    dist += leg
    t += leg
    late = t - due[0]
    if late > 0.0:
        tw_v += late

    return dist, tw_v, cap_v


def eval_sol(sol, inst, alpha=0.0, beta=0.0):
    """整条解的评价。返回 (总距离, 时间窗总违反, 总超载, 罚函数值)。

    alpha、beta 是罚系数：alpha=0 且 beta=0 时，第 4 个返回值就等于总距离。
    """
    dist = 0.0
    tw_v = 0.0
    cap_v = 0.0
    for route in sol:
        if not route:
            continue
        d, t, c = route_metrics(route, inst)
        dist += d
        tw_v += t
        cap_v += c
    f = dist + alpha * tw_v + beta * cap_v
    return dist, tw_v, cap_v, f


def read_solution(path):
    """读 .sol 文件，返回路线列表（用来做验证）。"""
    routes = []
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            s = line.strip()
            if s.lower().startswith("route"):
                part = s.split(":", 1)[1]
                routes.append([int(x) for x in part.split()])
    return routes