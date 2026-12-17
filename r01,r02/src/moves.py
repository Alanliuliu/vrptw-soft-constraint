"""moves.py —— 邻域：relocate（把一个客户搬到某条路线的某个位置）

约定
  解       = 路线列表；一条路线 = 客户编号列表；0 是仓库，不写进路线
  一个移动  = (ri, pi, rj, pj)
              把 sol[ri][pi] 取出，插到 sol[rj] 的第 pj 个位置之前
              ri == rj 时表示"同一条路线内换位置"

内存约定（很重要）
  apply_relocate 只替换受影响的那 1~2 条路线，其余路线与原解"共享"同一个列表对象。
  因此任何地方都不要对路线做原地修改（append / pop / insert / sort），
  只能新建列表再赋值；否则旧解会被悄悄改掉，最优解记录和回溯都会出错。
"""
def propose_relocate(sol, rng, intra_prob=0.5):
    """随机提出一个 relocate 移动，返回 (ri, pi, rj, pj)；提不出则返回 None。

    intra_prob: 在同一路线内换位的概率，否则搬到另一条路线。
    """
    nz = [i for i, r in enumerate(sol) if r]      # 非空路线
    if not nz:
        return None

    for _ in range(20):                            # 避免抽到"原地不动"
        ri = rng.choice(nz)
        pi = rng.randrange(len(sol[ri]))

        if len(sol[ri]) >= 2 and (len(nz) < 2 or rng.random() < intra_prob):
            rj = ri
            pj = rng.randrange(len(sol[ri]))
            if pj == pi:                           # 取出再放回原处 = 没动
                continue
        else:
            rj = rng.choice([i for i in nz if i != ri])
            pj = rng.randrange(len(sol[rj]) + 1)

        return (ri, pi, rj, pj)

    return None


def apply_relocate(sol, move):
    """执行移动，返回 (新解, 受影响的路线下标元组)。

    只新建受影响的路线；其余路线与原解共享（见文件开头的内存约定）。
    """
    ri, pi, rj, pj = move
    new = list(sol)                                # 外层浅拷贝：只新建容器

    c = sol[ri][pi]

    if ri == rj:
        rest = sol[ri][:pi] + sol[ri][pi + 1:]
        if pj > len(rest):
            pj = len(rest)
        new[ri] = rest[:pj] + [c] + rest[pj:]
        return new, (ri,)

    new[ri] = sol[ri][:pi] + sol[ri][pi + 1:]
    new[rj] = sol[rj][:pj] + [c] + sol[rj][pj:]
    return new, (ri, rj)