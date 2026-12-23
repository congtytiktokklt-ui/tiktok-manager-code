"""VIEW GOC CUA VIDEO NGUON (23/12): tu 10/12 app nap Shorts voi view_count = 0 → lich 'popular' thuc ra dang theo thu tu moi nhat.
Script doc tab Shorts bang yt-dlp (view lay tu accessibilityText, dung lai ban va cua tim_link_yt), qua proxy YouTube cua app, ghi vao
data/view_nguon/<kenh>.json = {"luc", "url", "video": {id: view}}. CHI DOC YouTube + DB, khong ghi vao app.

    py -X utf8 scripts/view_nguon.py [--so 200] [--sau 300] [--cu 7]     # kenh cua nick dang bat lich, bo qua kenh da doc <--cu ngay
"""
import concurrent.futures as cf, json, os, random, re, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tim_link_yt as tl   # noqa: E402  (va yt-dlp doc view Shorts)
import yt_dlp   # noqa: E402
from db_app import ket_noi   # noqa: E402
KHO = os.path.join(DA, "data", "view_nguon")


def khoa(url):
    m = re.search(r"youtube\.com/(@[^/?]+|channel/[^/?]+|c/[^/?]+|user/[^/?]+)", url or "")
    return re.sub(r"[^\w.@-]+", "_", m[1]) if m else None


def doc(url):
    """→ {id: view} da doc, None neu chua co."""
    k = khoa(url); p = os.path.join(KHO, f"{k}.json")
    if not k or not os.path.exists(p): return None
    with open(p, encoding="utf-8") as f: return json.load(f)["video"]


def proxy():
    c = ket_noi(); r = c.execute("select value from config where key='ytextract_proxy_list'").fetchone(); c.close()
    return [x.strip() for x in (r[0] if r else "").splitlines() if x.strip()]


def mot_kenh(url, sau, px):
    goc = re.sub(r"/(shorts|videos|featured)/?$", "", url.split("?")[0].rstrip("/")); loi = ""
    for p in random.sample(px, min(4, len(px))):
        opt = {"extract_flat": True, "playlistend": sau, "quiet": True, "no_warnings": True, "skip_download": True, "ignoreconfig": True,
               "logger": tl._Im(), "proxy": p, "socket_timeout": 20}
        try:
            with yt_dlp.YoutubeDL(opt) as y: d = y.extract_info(goc + "/shorts", download=False)
            v = {e["id"]: e.get("view_count") for e in (d.get("entries") or []) if e.get("id")}
            if v and any(x is not None for x in v.values()):
                os.makedirs(KHO, exist_ok=True)
                with open(os.path.join(KHO, khoa(url) + ".json"), "w", encoding="utf-8") as f:
                    json.dump({"luc": time.strftime("%Y-%m-%dT%H:%M"), "url": goc, "video": v}, f)
                return len(v), ""
            loi = "khong co view"
        except Exception as e:
            loi = str(e)[:90]
            if "does not have" in loi or "404" in loi: break
    return 0, loi


def main():
    a = sys.argv[1:]; lay = lambda k, m: int(a[a.index(k) + 1]) if k in a else m
    so, sau, cu = lay("--so", 200), lay("--sau", 300), lay("--cu", 7)
    c = ket_noi(); ds = {}
    # nick dang duoc nhieu bai nhat truoc: co so de so view goc ↔ view TikTok
    for (u,) in c.execute("select s.youtube_url from profile_schedules s where s.enabled=1 order by (select count(*) from post_history h where h.profile_id=s.profile_id and h.result='success') desc, s.profile_id"):
        k = khoa(u)
        if k: ds.setdefault(k, u)
    c.close()
    moi = lambda k: os.path.exists(os.path.join(KHO, k + ".json")) and time.time() - os.path.getmtime(os.path.join(KHO, k + ".json")) < cu * 86400
    viec = [u for k, u in ds.items() if not moi(k)]; viec = viec[:so]; px = proxy()
    print(f"{len(ds)} kenh, doc {len(viec)}, {len(px)} proxy"); ok = 0; t0 = time.time()
    with cf.ThreadPoolExecutor(8) as ex:
        for i, (u, (n, loi)) in enumerate(zip(viec, ex.map(lambda u: mot_kenh(u, sau, px), viec)), 1):
            ok += n > 0
            if loi: print("  hong", khoa(u), loi)
            if i % 25 == 0: print(f"{i}/{len(viec)} ok {ok} ({time.time() - t0:.0f}s)")
    print(f"XONG {ok}/{len(viec)} kenh, {time.time() - t0:.0f}s")


if __name__ == "__main__": main()
