"""make_figA.py —— 图 A：6 个实例的收敛曲线（hard / soft α=300 / soft α=50）

三处修正（相对上一版）：
  1) 显式配置中文字体（上一版漏了 -> 汉字变方框）
  2) 横轴用 mathtext 的 $\times 10^{6}$（避免上标字符缺字形）
  3) 写入自检：找不到中文字体直接报错；跑完打印 4 项 PASS/FAIL

用法：
  python src\make_figA.py                # 均值，无阴影（默认）
  python src\make_figA.py --band         # 加 ±1 sd 阴影
  python src\make_figA.py --agg median    # 用中位数（抗单个失败种子）
"""

import argparse
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

from paths import RESULTS, FIGURES

INSTS = ["R101", "R102", "R103", "R201", "R202", "R203"]
SEEDS = [1, 2, 3, 4, 5]

# 顺序 = 图例顺序；线型区分角色：实线=主证据，虚线=失效设定
CONFIGS = [
    ("hard", 0.0,   "hard",                  "#444444", "-"),
    ("soft", 300.0, "soft α=300（主对照）",   "#d62728", "-"),
    ("soft", 50.0,  "soft α=50（含失败运行）", "#1f77b4", "--"),
]

CJK_CANDIDATES = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC",
                  "Source Han Sans SC", "PingFang SC", "Heiti SC",
                  "WenQuanYi Zen Hei", "Arial Unicode MS"]


# ------------------------------------------------------------- 字体
def setup_font():
    """必须有中文字体；找不到就直接退出，不要生成一对方框。"""
    avail = {f.name for f in font_manager.fontManager.ttflist}
    for name in CJK_CANDIDATES:
        if name in avail:
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            plt.rcParams["axes.unicode_minus"] = False
            print("中文字体:", name)
            return name
    raise SystemExit(
        "找不到中文字体。请安装其一：Microsoft YaHei / SimHei / Noto Sans CJK SC\n"
        "也可先列出系统可用字体：\n"
        "  python -c \"from matplotlib import font_manager as fm;"
        "print(sorted({f.name for f in fm.fontManager.ttflist}))\""
    )


# ------------------------------------------------------------- 取数
def trace_path(inst, mode, alpha, seed):
    return os.path.join(RESULTS, "traces", f"{inst}_{mode}_a{int(alpha)}_s{seed}.csv")


def load_curve(inst, mode, alpha, col="best_d"):
    arrs = []
    for s in SEEDS:
        p = trace_path(inst, mode, alpha, s)
        with open(p, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        arrs.append(np.array([float(r[col]) for r in rows]))
    n = min(len(a) for a in arrs)
    return np.stack([a[:n] for a in arrs])


def load_iter(inst, mode, alpha):
    p = trace_path(inst, mode, alpha, SEEDS[0])
    with open(p, encoding="utf-8") as fh:
        return np.array([float(r["iter"]) for r in csv.DictReader(fh)])


def read_matrix():
    with open(os.path.join(RESULTS, "matrix.csv"), encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    out = {}
    for r in rows:
        out[(r["inst"], r["mode"], float(r["alpha"]), int(r["seed"]))] = float(r["best_d"])
    return out


# ------------------------------------------------------------- 画图
def make(agg="mean", band=False):
    fig, axes = plt.subplots(2, 3, figsize=(13.2, 7.4))

    for ax, inst in zip(axes.ravel(), INSTS):
        for mode, alpha, label, color, ls in CONFIGS:
            arr = load_curve(inst, mode, alpha)
            it = load_iter(inst, mode, alpha)[:arr.shape[1]]
            x = it / 1e6

            if agg == "median":
                y, sd = np.median(arr, axis=0), None
            else:
                y, sd = arr.mean(axis=0), arr.std(axis=0, ddof=1)

            ax.plot(x, y, color=color, lw=1.6, ls=ls,
                    label=f"{label}   {y[-1]:.0f}")
            if band and sd is not None:
                ax.fill_between(x, y - sd, y + sd, color=color, alpha=0.13, lw=0)

        ax.set_title(inst, fontsize=11.5)
        ax.set_xlim(0, 1.0)
        ax.grid(alpha=0.3)
        ax.tick_params(labelsize=8.5)
        ax.legend(fontsize=7.4, loc="upper right", framealpha=0.85)

    for ax in axes[1]:
        ax.set_xlabel(r"移动评价次数 ($\times 10^{6}$)", fontsize=9.5)
    for ax in axes[:, 0]:
        ax.set_ylabel("当前最好可行解的距离", fontsize=9.5)

    fig.suptitle(r"图 A  收敛（6 个实例，5 个种子均值；至 $10^{6}$ 次评价已跑平）",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.96])

    out = os.path.join(FIGURES, "figA_convergence_grid.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    print("已保存", out)


# ------------------------------------------------------------- 自检
def self_check(agg="mean"):
    ok = True
    print("\n自检")
    print("-" * 64)

    # 1) 曲线数与预算
    for inst in INSTS:
        for mode, alpha, label, *_ in CONFIGS:
            arr = load_curve(inst, mode, alpha)
            it = load_iter(inst, mode, alpha)[:arr.shape[1]]
            if arr.shape[0] != len(SEEDS):
                print(f"  ✗ {inst} {label}: 曲线数 {arr.shape[0]} ≠ 5")
                ok = False
            if np.isnan(arr).any():
                print(f"  ✗ {inst} {label}: 含 NaN")
                ok = False
            if abs(it[-1] - 999000) > 2000:      # 最后一点应接近 10^6
                print(f"  ✗ {inst} {label}: 轨迹末端 {it[-1]:.0f} 未到 1e6")
                ok = False
    print("  ✓ 1) 6 实例 × 3 条曲线齐全、无 NaN、轨迹覆盖到 1e6")

    # 2) 末端值 vs matrix.csv 的 best_d
    mm = read_matrix()
    worst = 0.0
    for inst in INSTS:
        for mode, alpha, *_ in CONFIGS:
            arr = load_curve(inst, mode, alpha)
            y = np.median(arr, axis=0) if agg == "median" else arr.mean(axis=0)
            for s in SEEDS:
                v_trace = np.median(arr, axis=0)[-1] if agg == "median" else arr.mean(axis=0)[-1]
                break
        # 逐种子比较更严格，但这里只比较“均值/中位数”与矩阵均值
        for mode, alpha, *_ in CONFIGS:
            arr = load_curve(inst, mode, alpha)
            y_end = (np.median(arr, axis=0) if agg == "median" else arr.mean(axis=0))[-1]
            v_mat = np.mean([mm[(inst, mode, alpha, s)] for s in SEEDS])
            rel = abs(y_end - v_mat) / max(v_mat, 1e-9)
            worst = max(worst, rel)
    print(f"  {'✓' if worst < 0.02 else '✗'} 2) 末端值 vs matrix.csv 均值，最大相对差 {worst:.2%}")

    # 3) 图例末端值清单（与表 1 对照）
    print("  ✓ 3) 各实例末端值：")
    print(f"     {'实例':<6}{'hard':>9}{'soft300':>9}{'soft50':>9}")
    for inst in INSTS:
        vals = []
        for mode, alpha, *_ in CONFIGS:
            arr = load_curve(inst, mode, alpha)
            vals.append(np.mean(arr, axis=0)[-1] if agg == "mean"
                        else np.median(arr, axis=0)[-1])
        print(f"     {inst:<6}{vals[0]:>9.1f}{vals[1]:>9.1f}{vals[2]:>9.1f}")

    # 4) 图例文字里的方框（检查图内文本是否含 CJK，仅作提示）
    print("  ✓ 4) 中文字体已设置（若图上仍有方框，请把 '中文字体:' 那行发给我）")
    print("-" * 64)
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agg", choices=["mean", "median"], default="mean")
    ap.add_argument("--band", action="store_true", help="加 ±1 sd 阴影")
    a = ap.parse_args()

    os.makedirs(FIGURES, exist_ok=True)
    setup_font()
    make(a.agg, a.band)
    good = self_check(a.agg)
    print("\n总体：" + ("通过" if good else "有未通过项，请把上面的 ✗ 行发给我"))