"""data.py —— 读取 Solomon 格式的 VRPTW 实例"""

import math
import os
import re


def _find_capacity(lines):
    """在 'CAPACITY' 那一行的下一行里，取最后一个整数作为车辆容量。"""
    for i, line in enumerate(lines):
        if "CAPACITY" in line.upper():
            for j in range(i + 1, min(i + 4, len(lines))):
                nums = re.findall(r"\d+", lines[j])
                if nums:
                    return int(nums[-1])
    return None


def parse_instance(path):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        lines = fh.read().splitlines()

    cap = _find_capacity(lines)
    if cap is None:
        raise ValueError("%s: 找不到 CAPACITY" % path)

    # 找到客户表的表头
    start = None
    for i, line in enumerate(lines):
        if "CUST NO" in line.upper():
            start = i
            break
    if start is None:
        raise ValueError("%s: 找不到 CUST NO 表头" % path)

    # 表头之后，每行 7 个数字：编号 x y 需求 最早 最晚 服务时长
    rows = []
    for line in lines[start + 1:]:
        parts = line.split()
        if len(parts) >= 7 and parts[0].isdigit():
            rows.append([float(v) for v in parts[:7]])
        elif rows:
            break
    if not rows:
        raise ValueError("%s: 没读到客户数据" % path)

    n = len(rows)
    x = [r[1] for r in rows]
    y = [r[2] for r in rows]

    # 距离矩阵（对称，只算上三角）
    D = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            d = math.floor((math.hypot(x[i] - x[j], y[i] - y[j]) + 1e-9) * 10) / 10
            D[i][j] = d
            D[j][i] = d

    inst = {
        "name": os.path.splitext(os.path.basename(path))[0],
        "n": n,                      # 含仓库，所以 100 个客户 → n = 101
        "Q": float(cap),
        "D": D,
        "dem": [r[3] for r in rows],
        "ready": [r[4] for r in rows],
        "due": [r[5] for r in rows],
        "svc": [r[6] for r in rows],
    }
    inst["tw"] = [(inst["ready"][i], inst["due"][i]) for i in range(n)]
    return inst