"""23/12: ty le proxy YouTube qua duoc theo DAI IP, tinh tu nhat ky that cua app (~2 ngay). Chi doc.
    py -X utf8 scripts/ti_le_proxy_yt.py"""
import collections, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")


def tinh():
    C = collections.defaultdict(lambda: [0, 0, 0])
    for f in ("app.2.log", "app.1.log", "app.log"):
        try: ds = open(os.path.expandvars(rf"%APPDATA%\tiktokmanager\logs\{f}"), encoding="utf-8", errors="replace")
        except OSError: continue
        with ds:
            for l in ds:
                m = re.search(r"proxy (\d+\.\d+\.\d+)\.\d+:\d+", l)
                if not m: continue
                r = C[m.group(1)]
                if "Trích qua" in l: r[0] += 1
                elif "chặn IP" in l: r[1] += 1
                elif re.search(r"HTTP 40[07]|timed out", l): r[2] += 1
    return {k: {"luot": a, "chan": b, "ket_noi_hong": c, "qua": round(max(0, 1 - (b + c) / a), 2)} for k, (a, b, c) in C.items() if a}


if __name__ == "__main__":
    for k, v in sorted(tinh().items(), key=lambda x: x[1]["qua"]): print(k, v)
