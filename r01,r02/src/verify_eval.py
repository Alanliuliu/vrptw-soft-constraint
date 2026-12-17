"""verify_eval.py —— 在写搜索算法之前，先验证评价函数是对的"""

import os
import re
import sys

from data import parse_instance
from solution import eval_sol, read_solution

from paths import DATA_RAW as RAW
NAMES = [f"R1{i:02d}" for i in range(1, 13)] + [f"R2{i:02d}" for i in range(1, 12)]

# 核心 6 个（R1 紧窗 3 个 + R2 松窗 3 个），它们是必过的
CORE = {"R101", "R102", "R103", "R201", "R202", "R203"}

# 我之前实测过的参考值（只用于对照，不作为硬性通过条件）
REF = {"R101": (20, 1642.88), "R201": (8, 1147.82)}


# ---------------- 1) 玩具测试 ----------------
def toy_instance():
    D = [
        [0.0, 1.0, 10.0],
        [1.0, 0.0, 2.0],
        [10.0, 2.0, 0.0],
    ]
    return {
        "name": "TOY", "n": 3, "Q": 10.0, "D": D,
        "dem": [0.0, 5.0, 20.0],
        "ready": [0.0, 50.0, 0.0],
        "due": [1000.0, 60.0, 5.0],
        "svc": [0.0, 0.0, 0.0],
        "tw": [(0.0, 1000.0), (50.0, 60.0), (0.0, 5.0)],
    }


def toy_tests():
    from solution import route_metrics
    inst = toy_instance()
    ok = True

    # 测试 A：客户 1 在 t=1 到达，但 ready=50 → 要等到 50，且 50<=due=60，不算违反
    d, t, c = route_metrics([1], inst)
    cond = abs(d - 2.0) < 1e-9 and abs(t - 0.0) < 1e-9 and abs(c - 0.0) < 1e-9
    print("  [A] 早到不算违约       ", "PASS" if cond else f"FAIL 得到 {(d, t, c)}")
    ok = ok and cond

    # 测试 B：客户 2 在 t=10 到达，due=5 → 迟到 5；需求 20 > 容量 10 → 超载 10
    d, t, c = route_metrics([2], inst)
    cond = abs(d - 20.0) < 1e-9 and abs(t - 5.0) < 1e-9 and abs(c - 10.0) < 1e-9
    print("  [B] 迟到与超载能抓到   ", "PASS" if cond else f"FAIL 得到 {(d, t, c)}")
    ok = ok and cond

    # 测试 C：把仓库关门时间改成 40，客户 1 回程到 t=51 → 迟 11
    inst2 = dict(inst)
    inst2["due"] = [40.0, 60.0, 5.0]
    inst2["tw"] = [(0.0, 40.0), (50.0, 60.0), (0.0, 5.0)]
    d, t, c = route_metrics([1], inst2)
    cond = abs(t - 11.0) < 1e-9
    print("  [C] 回仓库时间窗会检查 ", "PASS" if cond else f"FAIL 得到 {(d, t, c)}")
    ok = ok and cond

    return ok


# ---------------- 2) 真实文件测试 ----------------
def claimed_cost(path):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.strip().lower().startswith("cost"):
                nums = re.findall(r"[\d.]+", line)
                if nums:
                    return float(nums[0])
    return None


def check_one(name):
    tp = os.path.join(RAW, name + ".txt")
    sp = os.path.join(RAW, name + ".sol")
    if not (os.path.exists(tp) and os.path.exists(sp)):
        return {"name": name, "bad": "缺文件", "core": name in CORE}

    inst = parse_instance(tp)
    routes = read_solution(sp)
    dist, tw_v, cap_v, _ = eval_sol(routes, inst)

    served = sorted(c for r in routes for c in r)
    coverage = (served == list(range(1, inst["n"])))

    problems = []
    if inst["n"] != 101:
        problems.append("客户数=%d" % inst["n"])
    if tw_v > 1e-9:
        problems.append("时间窗违反=%.2f" % tw_v)
    if cap_v > 1e-9:
        problems.append("超载=%.2f" % cap_v)
    if not coverage:
        problems.append("客户覆盖不完整")

    return {
        "name": name, "routes": len(routes), "dist": dist,
        "tw_v": tw_v, "cap_v": cap_v, "coverage": coverage,
        "Q": inst["Q"], "bad": "; ".join(problems),
        "claimed": claimed_cost(sp), "core": name in CORE,
    }


def main():
    print("=" * 62)
    print("第 1 部分：玩具测试（不依赖任何文件）")
    print("=" * 62)
    toy_ok = toy_tests()

    print()
    print("=" * 62)
    print("第 2 部分：用 .sol 验证（这些是已知的正确解）")
    print("=" * 62)
    print(f"{'实例':<6}{'路线':>5}{'总距离':>12}{'时间窗违反':>12}{'超载':>8}{'覆盖':>6}  判定")
    print("-" * 62)

    results = []
    for name in NAMES:
        r = check_one(name)
        results.append(r)
        if "routes" not in r:
            print(f"{name:<6}{'':>5}{'':>12}{'':>12}{'':>8}{'':>6}  ✗ {r['bad']}")
            continue
        mark = "OK" if not r["bad"] else "✗ " + r["bad"]
        print(f"{r['name']:<6}{r['routes']:>5}{r['dist']:>12.2f}"
              f"{r['tw_v']:>12.2f}{r['cap_v']:>8.2f}"
              f"{'✓' if r['coverage'] else '✗':>6}  {mark}")

    core_bad = [r for r in results if r["core"] and r["bad"]]
    all_bad = [r for r in results if r["bad"]]

    print("-" * 62)
    print(f"核心 6 个实例：{'全部通过' if not core_bad else '有 %d 个未通过' % len(core_bad)}")
    print(f"全部 23 个实例：{'全部通过' if not all_bad else '有 %d 个未通过' % len(all_bad)}")
    print(f"玩具测试：{'通过' if toy_ok else '未通过'}")

    # 参考值对照
    print()
    print("参考值对照（这个仓库的 .sol 是“距离最小”的解，与官方基准的车数不同）：")
    for name, (ref_routes, ref_dist) in REF.items():
        for r in results:
            if r["name"] == name and "routes" in r:
                print(f"  {name}: 路线数={r['routes']}(参考{ref_routes})  "
                      f"距离={r['dist']:.2f}(参考{ref_dist:.2f})  "
                      f"文件里写的 Cost={r['claimed']}")

    ok = toy_ok and not core_bad
    print()
    print("结论：" + ("通过，可以进入下一步" if ok else "有未通过项，先修再往下走"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())