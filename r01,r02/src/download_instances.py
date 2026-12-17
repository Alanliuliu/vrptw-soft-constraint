import os, time, urllib.request

NAMES = [f"R1{i:02d}" for i in range(1, 13)] + [f"R2{i:02d}" for i in range(1, 12)]
MIRRORS = [
    "https://cdn.jsdelivr.net/gh/PyVRP/VRPLIB@main/tests/data/cvrplib/Vrp-Set-Solomon/",
    "https://raw.githubusercontent.com/PyVRP/VRPLIB/main/tests/data/cvrplib/Vrp-Set-Solomon/",
]
OUT = os.path.join("data", "raw")
MIN_BYTES = 500      # 真实实例文件至少几百字节，小于此值视为下载失败
TIMEOUT = 10         # 秒；超时要短，否则失败文件会拖很久

def fetch_one(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()

def download(name, ext):
    path = os.path.join(OUT, f"{name}.{ext}")
    if os.path.exists(path) and os.path.getsize(path) >= MIN_BYTES:
        return "skip(已存在)"
    err = "unknown"
    for m in MIRRORS:
        try:
            data = fetch_one(m + f"{name}.{ext}")
            if len(data) >= MIN_BYTES:
                with open(path, "wb") as f:
                    f.write(data)
                return f"ok {len(data)}B"
            err = f"太小({len(data)}B)"
        except Exception as e:
            err = type(e).__name__
    return f"FAIL {err}"

def main():
    os.makedirs(OUT, exist_ok=True)
    ok = skip = fail = 0
    print(f"开始：{len(NAMES)} 个实例 × 2 = {len(NAMES)*2} 个文件 → {OUT}", flush=True)
    for i, n in enumerate(NAMES, 1):
        for ext in ("txt", "sol"):
            s = download(n, ext)
            if s.startswith("ok"):      ok += 1
            elif s.startswith("skip"):  skip += 1
            else:                       fail += 1
            print(f"[{i:2d}/{len(NAMES)}] {n}.{ext:<3} {s}", flush=True)
            time.sleep(0.1)
    print(f"\n新下载 {ok} | 已存在 {skip} | 失败 {fail} | 合计 {ok+skip}/{len(NAMES)*2}", flush=True)
    if fail:
        print("有失败文件 → 把上面的 FAIL 行发给我，我按你的报错换镜像", flush=True)

main()