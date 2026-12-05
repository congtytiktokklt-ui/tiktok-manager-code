"""NUOI profile TRUOC khi dang nhap acc (cookie tu nhien, khach TikTok). Chi duyet web, KHONG dang nhap gi.
Dung: py -X utf8 -u scripts/nuoi_profile.py 104,105,106,107 [--phut-tiktok 6] [--that]
Mac dinh chay THU (chi in ke hoach). Moi profile 1 luong; moi acc Nord chi 1 profile mo mot luc -> chi truyen id KHAC acc Nord.
Gap 407 / Proxy die: dung luong do (luat vang: cho 15 phut roi moi thu lai)."""
import re, sys, os, time, random, threading, json, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import call
now = lambda: dt.datetime.now().strftime("%H:%M:%S")
CHAN = ("407", "Proxy die", "aborted")
GOOGLE = ["weather today", "best pizza near me", "NFL scores", "amazon prime day deals", "how to cook steak", "iphone 16 price", "NBA standings", "gas prices", "best movies on netflix", "thanksgiving recipes"]
BAO = ["https://www.cnn.com/", "https://www.foxnews.com/", "https://www.nytimes.com/", "https://www.usatoday.com/", "https://www.nbcnews.com/", "https://www.espn.com/", "https://www.weather.com/"]
SHOP = ["https://www.amazon.com/", "https://www.walmart.com/", "https://www.ebay.com/", "https://www.target.com/", "https://www.bestbuy.com/", "https://www.homedepot.com/"]
YT = ["https://www.youtube.com/", "https://www.youtube.com/results?search_query=us+army+documentary", "https://www.youtube.com/results?search_query=easy+dinner+recipes", "https://www.youtube.com/feed/trending"]

def txt(r):
    try: return r["result"]["content"][0]["text"]
    except Exception: return json.dumps(r, ensure_ascii=False)[:300]

class Chan(Exception): pass

def goi(ten, args):
    t = txt(call(ten, args, timeout=180))
    if re.search(r"407|Proxy die|aborted", t): raise Chan(t[:200])   # 407: tranh nham so pid kieu 40728
    return t

def nghi(a, b): time.sleep(random.uniform(a, b))

def doc_trang(pid, url, cuon=3, lo=(6, 14)):
    t = goi("browser_goto", {"profile": pid, "url": url, "waitUntil": "domcontentloaded"})
    for _ in range(cuon):
        nghi(*lo); goi("browser_scroll", {"profile": pid, "y": random.randint(400, 1100)})
    nghi(3, 8); return t

def nuoi(pid, phut_tt, that):
    ten = f"#{pid}"
    try:
        print(now(), ten, "mo trinh duyet"); goi("browser_open", {"profiles": [pid]})
        buoc = [("google", f"https://www.google.com/search?q={q.replace(' ', '+')}") for q in random.sample(GOOGLE, 2)]
        buoc += [("yt", random.choice(YT))] + [("bao", u) for u in random.sample(BAO, 2)] + [("shop", u) for u in random.sample(SHOP, 2)]
        random.shuffle(buoc)
        for loai, url in buoc:
            print(now(), ten, loai, url); doc_trang(pid, url, cuon=random.randint(2, 4))
            if loai == "yt": nghi(20, 45)
        print(now(), ten, "TikTok khach", phut_tt, "phut"); goi("browser_goto", {"profile": pid, "url": "https://www.tiktok.com/", "waitUntil": "domcontentloaded"})
        het = time.time() + phut_tt * 60; n = 0
        while time.time() < het:
            nghi(9, 24); goi("browser_scroll", {"profile": pid, "y": random.randint(600, 900)}); n += 1
            if n == 4: goi("browser_goto", {"profile": pid, "url": "https://www.tiktok.com/search?q=" + random.choice(["recipes", "military", "funny", "usa", "cooking"]), "waitUntil": "domcontentloaded"})
        print(now(), ten, "XONG nuoi,", n, "lan cuon TikTok"); return "OK"
    except Chan as e:
        print(now(), ten, "DUNG - proxy bi chan:", e); return "CHAN"
    except Exception as e:
        print(now(), ten, "LOI:", repr(e)[:200]); return "LOI"
    finally:
        try: call("browser_close", {"profiles": [pid]})
        except Exception: pass
        print(now(), ten, "da dong")

def nhom_theo_nord(ids):
    """Chia id theo tai khoan Nord (proxy_username): moi nhom 1 luong, chay lan luot -> moi Nord chi 1 profile mo mot luc."""
    import db_app
    c = db_app.ket_noi(); g = {}
    for pid in ids:
        u = c.execute("select proxy_username from profiles where id=?", (pid,)).fetchone()[0]; g.setdefault(u, []).append(pid)
    return list(g.values())

def dang_mo_cung_nord(pid):
    """So profile KHAC cung Nord dang mo (ke ca app dang dang bai) - de nhuong, khong mo chong."""
    import db_app
    c = db_app.ket_noi()
    return c.execute("select count(*) from profiles where is_running=1 and id<>? and proxy_username=(select proxy_username from profiles where id=?)", (pid, pid)).fetchone()[0]

def luong(ds, phut, kq, tre):
    time.sleep(tre)
    for pid in ds:
        for lan in range(3):
            while dang_mo_cung_nord(pid): print(now(), f"#{pid} cho: Nord nay dang co profile khac mo"); time.sleep(60)
            r = nuoi(pid, phut, True)
            if r != "CHAN": break
            print(now(), f"#{pid} cho 15 phut (luat 407) roi thu lai, lan", lan + 1); time.sleep(15 * 60)
        kq[pid] = r
        if r == "CHAN": print(now(), "DUNG luong nay: proxy van bi chan, con lai:", [x for x in ds if x not in kq]); return
        nghi(20, 60)

if __name__ == "__main__":
    ids = [int(x) for x in [a for a in sys.argv[1:] if not a.startswith("--")][0].split(",")]
    phut = int(sys.argv[sys.argv.index("--phut-tiktok") + 1]) if "--phut-tiktok" in sys.argv else 6
    gr = nhom_theo_nord(ids)
    print(now(), "ke hoach:", len(ids), "profile,", len(gr), "luong Nord", [len(x) for x in gr], "TikTok khach", phut, "phut", "(THAT)" if "--that" in sys.argv else "(THU, khong chay)")
    if "--that" not in sys.argv: sys.exit(0)
    kq = {}
    ts = [threading.Thread(target=luong, args=(ds, phut, kq, i * 15)) for i, ds in enumerate(gr)]
    [t.start() for t in ts]; [t.join() for t in ts]
    print(now(), "KET QUA", {v: list(kq.values()).count(v) for v in set(kq.values())}, {k: v for k, v in kq.items() if v != "OK"})
    if "--ghi" in sys.argv:   # buoi_sang.py doc file nay de biet profile nao da nuoi OK
        json.dump({str(k): v for k, v in kq.items()}, open(sys.argv[sys.argv.index("--ghi") + 1], "w", encoding="utf-8"))
