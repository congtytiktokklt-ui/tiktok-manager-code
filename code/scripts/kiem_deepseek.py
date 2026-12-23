"""23/12: dem tieu de AI hong / OK theo nhat ky app + ban bam proxy YouTube (khong lo tai khoan). Chi doc.
    py -X utf8 scripts/kiem_deepseek.py"""
import collections, hashlib, json, os, re, sys
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S); sys.stdout.reconfigure(encoding="utf-8")
P = os.path.expandvars(r"%APPDATA%\tiktokmanager\logs") + "\\"
if __name__ == "__main__":
    for f in ("app.2.log", "app.1.log", "app.log"):
        try: L = open(P + f, encoding="utf-8", errors="replace").read().splitlines()
        except OSError: continue
        C = collections.Counter(); dau = None; slot = ""
        for l in L:
            m = re.search(r"slot (\d\d:\d\d) matched", l)
            if m: slot = m.group(1)
            if "Content AI:" in l: C["ok"] += 1
            elif "Insufficient Balance" in l or "lỗi 402" in l:
                C["het tien"] += 1; dau = dau or slot
            elif "DeepSeek content lỗi" in l: C["loi khac"] += 1
        print(f, dict(C), "het tien tu slot", dau, "| cuoi tep", slot)
    import do_proxy_yt_that as t
    ds, _ = t.tat_ca()
    print("BAM", json.dumps([[t.dai(x), hashlib.sha256(re.search(r"\d+\.\d+\.\d+\.\d+:\d+", x.split("@")[-1] if "@" in x else x).group(0).encode()).hexdigest()[:8]] for x in ds]))
