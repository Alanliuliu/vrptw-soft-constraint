"""paths.py —— 全项目统一的路径定义

所有脚本都用这里的常量，不要自己写相对路径字符串。
这样无论从哪个目录运行 python，都能找对文件。
"""

import os

# __file__ 是 src/paths.py 的绝对路径
# dirname 一次 → src/ ；两次 → 项目根目录
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_RAW = os.path.join(ROOT, "data", "raw")
RESULTS = os.path.join(ROOT, "results")
FIGURES = os.path.join(ROOT, "figures")


def instance_path(name):
    """返回实例 .txt 的完整路径，例如 instance_path('R101')"""
    return os.path.join(DATA_RAW, name + ".txt")


def solution_path(name):
    """返回参考解 .sol 的完整路径"""
    return os.path.join(DATA_RAW, name + ".sol")