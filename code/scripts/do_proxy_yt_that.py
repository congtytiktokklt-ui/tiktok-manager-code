"""23/12: do proxy YouTube bang DOC VIDEO THAT (yt-dlp -g), khac nut 'Kiem tra' cua app (chi thu ket noi). Chi doc, khong ghi app.
    py -X utf8 scripts/do_proxy_yt_that.py [--luu]     --luu: ghi data/bi_mat/proxy_yt_doc_duoc.json (gemini_youtube dung de tai video)
Khong in tai khoan/mat khau proxy, chi in dai IP."""
import collections, concurrent.futures as cf, datetime as dt, json, os, re, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8")
import db_app
TEP = os.path.join(DA, "data", "bi_mat", "proxy_yt_doc_duoc.json")
VID = ["dQw4w9WgXcQ", "GFRNzDxePKQ", "nKY0klO9Kuk"]


def thu(a):
    i, px = a
    lenh = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--js-runtimes", "node", "-q", "--no-warnings", "--socket-timeout", "15",
            "-f", "bv[height<=480]/b", "-g", "https://www.youtube.com/watch?v=" + VID[1 + i % 2]]
    if px: lenh[4:4] = ["--proxy", px]
    try: r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=70, creationflags=0x08000000)
    except subprocess.TimeoutExpired: return px, "het gio"
    if r.stdout.strip().startswith("http"): return px, "OK"
    e = r.stderr
    return px, "bi chan bot" if "not a bot" in e else "407" if "407" in e else "403" if "403" in e else "loi khac: " + re.sub(r"\S+@\S+", "***", e.strip()[-70:])


def dai(px):
    m = re.search(r"(\d+\.\d+\.\d+)\.\d+", px or ""); return m.group(1) if m else ("mang may" if not px else "ten mien")


def tat_ca():
    """→ (moi proxy trong app, tap dang bi app ghi 'chet')."""
    c = db_app.ket_noi()
    try: d = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
    finally: c.close()
    ds = [x.strip() for x in (d.get("ytextract_proxy_list") or "").splitlines() if x.strip()]
    return ds, set(json.loads(d.get("ytextract_proxy_dead") or "[]"))


if __name__ == "__main__":
    ds, chet = tat_ca(); ds = [None, None] + ds
    with cf.ThreadPoolExecutor(6) as ex: kq = list(ex.map(thu, enumerate(ds)))
    tong = collections.defaultdict(collections.Counter)
    for px, k in kq: tong[dai(px)][k + (" (app ghi chet)" if px and px.split("@")[-1] in chet else "")] += 1
    print("mang may:", [k for px, k in kq if not px])
    for d, c in sorted(tong.items(), key=lambda x: -sum(x[1].values())): print(" ", d, dict(c))
    tot = [px for px, k in kq if px and k == "OK"]
    print(f"proxy doc duoc {len(tot)}/{len(ds) - 2}")
    if "--luu" in sys.argv:
        json.dump({"luc": dt.datetime.now().isoformat(timespec="seconds"), "mang_may": any(k == "OK" for px, k in kq if not px), "tot": tot, "tong": len(ds) - 2}, open(TEP, "w", encoding="utf-8"))
