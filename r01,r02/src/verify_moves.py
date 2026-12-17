"""verify_moves.py —— 验证 relocate 邻域

查三件事：
  1) 不变量：反复移动后，客户集合仍是 1..n-1（不丢、不重）
  2) 增量一致：只重算受影响路线得到的增量 == 全解重算得到的增量
  3) 可行率 / 改进率 / 单次耗时：判断 20 万次评价能否按时跑完
"""

import random
import time

from construct import construct
from data import parse_instance
from moves import apply_relocate, propose_relocate
from solution import eval_sol, route_metrics
from paths import instance_path

NAMES = ["R101", "R102", "R103", "R201", "R202", "R203"]
N_STAT = 20000


def coverage_ok(sol, n):
    served = sorted(c for r in sol for c in r)
    return served == list(range(1, n))


def local_delta(sol_a, sol_b, affected, inst):
    """只重算受影响路线，得到 (距离, 时间窗, 超载) 三个增量。"""
    d = tw = cap = 0.0
    for i in affected:
        for sign, s in ((-1.0, sol_a), (1.0, sol_b)):
            r = s[i]
            if not r:
                continue
            dd, tt, cc = route_metrics(r, inst)
            d += sign * dd
            tw += sign * tt
            cap += sign * cc
    return d, tw, cap


def main():
    rng = random.Random(0)

    # ---------- 1) 不变量 ----------
    print("=" * 78)
    print("1) 不变量：连续随机移动 2000 次后，客户集合是否完整")
    print("=" * 78)
    inv_ok = True
    for name in NAMES:
        inst = parse_instance(instance_path(name))
        sol = construct(inst)
        moved = 0
        bad = False
        for _ in range(2000):
            mv = propose_relocate(sol, rng)
            if mv is None:
                continue
            sol, _ = apply_relocate(sol, mv)
            moved += 1
            if not coverage_ok(sol, inst["n"]):
                bad = True
                break
        print(f"  {name}: 移动 {moved} 次后客户集合"
              f"{'完整 ✓' if not bad else '被破坏 ✗'}   车辆数={len(sol)}")
        inv_ok = inv_ok and not bad

    # ---------- 2) 增量一致性 ----------
    print()
    print("=" * 78)
    print("2) 增量一致性：只重算受影响路线 vs 全解重算（500 个随机移动）")
    print("=" * 78)
    for name in ["R101", "R201"]:
        inst = parse_instance(instance_path(name))
        sol = construct(inst)
        max_err = 0.0
        for _ in range(500):
            mv = propose_relocate(sol, rng)
            if mv is None:
                continue
            new, aff = apply_relocate(sol, mv)
            ld, ltw, lcap = local_delta(sol, new, aff, inst)

            bd, btw, bcap, _ = eval_sol(sol, inst)
            fd, ftw, fcap, _ = eval_sol(new, inst)
            err = max(abs(ld - (fd - bd)),
                      abs(ltw - (ftw - btw)),
                      abs(lcap - (fcap - bcap)))
            max_err = max(max_err, err)
            sol = new
        print(f"  {name}: 最大误差 = {max_err:.2e}   {'✓' if max_err < 1e-6 else '✗'}")

    # ---------- 3) 可行率 / 改进率 / 耗时 ----------
    print()
    print("=" * 78)
    print("3) 可行率 / 改进率 / 单次耗时（起点=构造解，抽样 2 万个移动）")
    print("=" * 78)
    print(f"{'实例':<6}{'车辆':>5}{'起点距离':>11}{'可行率':>9}{'改进率':>9}"
          f"{'单次':>9}{'20万次':>9}")
    print("-" * 78)
    for name in NAMES:
        inst = parse_instance(instance_path(name))
        sol = construct(inst)                       # 注意：只在最初状态上抽样
        d0 = eval_sol(sol, inst)[0]

        feas = imp = 0
        t0 = time.time()
        for _ in range(N_STAT):
            mv = propose_relocate(sol, rng)
            if mv is None:
                continue
            new, aff = apply_relocate(sol, mv)
            d, tw, cap = local_delta(sol, new, aff, inst)
            if tw <= 1e-9 and cap <= 1e-9:          # 移动后仍然可行
                feas += 1
                if d < -1e-9:                       # 而且距离变短
                    imp += 1
        el = time.time() - t0
        us = el / N_STAT * 1e6
        print(f"{name:<6}{len(sol):>5}{d0:>11.2f}{feas / N_STAT:>8.1%}"
              f"{imp / N_STAT:>8.2%}{us:>8.0f}µs{us * 200000 / 1e6:>8.1f}s")

    print()
    print("判读：")
    print("  可行率低（约 10%~20%）→ hard 模式下大部分随机移动会被拒绝，这是实验的机制基础")
    print("  改进率低（约 0.1%~1%） → 纯爬山很快停住，所以需要 SA 接受变差解")
    print("  '20万次' 列 = 单次耗时 × 200000，用来判断预算能否在几分钟内跑完")


if __name__ == "__main__":
    main()