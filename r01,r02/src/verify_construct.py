"""verify_construct.py —— 验证初始解构造是否可用"""

import os
import time

from construct import construct
from data import parse_instance
from solution import eval_sol

from paths import DATA_RAW as RAW
NAMES = ["R101", "R102", "R103", "R201", "R202", "R203"]

# 参考：.sol 文件里的标称值（路线数, 总距离）
REF = {
    "R101": (20, 1637.7), "R102": (18, 1466.6), "R103": (14, 1208.7),
    "R201": (8, 1143.2),  "R202": (8, 1029.6),  "R203": (6, 870.8),
}


def main():
    print(f"{'实例':<6}{'车辆':>5}{'总距离':>11}{'违反':>8}{'覆盖':>6}"
          f"{'vs参考':>9}{'耗时':>8}  判定")
    print("-" * 70)

    all_ok = True
    for name in NAMES:
        inst = parse_instance(os.path.join(RAW, name + ".txt"))

        t0 = time.time()
        sol = construct(inst)
        elapsed = time.time() - t0

        dist, tw_v, cap_v, _ = eval_sol(sol, inst)
        served = sorted(c for r in sol for c in r)
        coverage = (served == list(range(1, inst["n"])))

        ref_routes, ref_dist = REF[name]
        ratio = dist / ref_dist

        problems = []
        if tw_v > 1e-9:
            problems.append(f"时间窗违反={tw_v:.2f}")
        if cap_v > 1e-9:
            problems.append(f"超载={cap_v:.2f}")
        if not coverage:
            problems.append("客户覆盖不完整")
        if ratio > 1.5:
            problems.append(f"距离是参考值的 {ratio:.2f} 倍，偏大")

        ok = not problems
        all_ok = all_ok and ok
        mark = "OK" if ok else "✗ " + "; ".join(problems)

        print(f"{name:<6}{len(sol):>5}{dist:>11.2f}{tw_v:>8.2f}"
              f"{'✓' if coverage else '✗':>6}{ratio:>8.2f}x{elapsed:>7.1f}s  {mark}")

    print("-" * 70)
    print("全部通过" if all_ok else "有未通过项，先看上面的判定列")
    print()
    print("说明：本步只要求『可行 + 覆盖完整 + 距离不超过参考值 1.5 倍』。")
    print("      车辆数比参考值多 1~2 条是正常的，后面 SA 会在此基础上优化。")


if __name__ == "__main__":
    main()