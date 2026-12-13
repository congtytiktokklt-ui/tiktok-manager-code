"""THEO DOI lo 70 (may 1) + 30 (may 2) proxy YouTube mua 13/12/2026, han 3 ngay (nguoi dung: "de y proxy moi... nho nhac de mua them").

Moi 6 tieng (task "TiktokManager - theo doi proxy ytb"): thu that tung proxy moi bang yt-dlp, ghi log; tu 15/12
(truoc han 1 ngay) hoac khi >= 30% hong → cap nhat muc "Can ban quyet" tren web. Qua han 2 ngay thi tu dung.
    py -X utf8 scripts/theo_doi_proxy_yt.py            # THU: chi thu va in, khong ghi cho_duyet
    py -X utf8 scripts/theo_doi_proxy_yt.py --that
Log: data/canh_app/theo_doi_proxy_yt.log. Go: schtasks /delete /tn "TiktokManager - theo doi proxy ytb" /f
"""
import datetime as dt
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import hoi_sinh_proxy_yt as h
import doi_kenh_2nick_0512 as m

OUT = os.path.join(DA, "data", "canh_app")
LO = os.path.join(OUT, "proxy_moi_1312.json")      # chi host:port cua lo moi (khong co mat khau) + trang thai da nhac
LOG = os.path.join(OUT, "theo_doi_proxy_yt.log")
HET_HAN = dt.date(2026, 12, 16)
VIDEO = ("7l2cdjNQ43Y", "okwTV0IyrBU", "2eC9BcFnTvg")
MA = "proxy_ytb_1312"


def thu(x: str) -> bool:
    for v in VIDEO[:2]:   # thu lai 1 video khac truoc khi ket luan hong
        try:
            p = subprocess.run([m.YT, "--proxy", "http://" + x, "--simulate", "--no-warnings", "-q", "--socket-timeout", "20",
                                "https://www.youtube.com/shorts/" + v], capture_output=True, timeout=90)
            if p.returncode == 0: return True
        except subprocess.TimeoutExpired:
            pass
    return False


def main() -> None:
    that = "--that" in sys.argv
    nay = dt.date.today()
    if nay > HET_HAN + dt.timedelta(days=2): return
    tt = json.load(open(LO, encoding="utf-8"))
    moi = set(tt["host"])
    ds = [x for x in h._dong(h.doc_cau_hinh()[0]) if x.split("@")[-1] in moi]
    with ThreadPoolExecutor(8) as ex:
        tot = sum(ex.map(thu, ds))
    dong = f"{dt.datetime.now():%d/%m %H:%M} proxy moi: {tot}/{len(ds)} tot (app con {len(ds)}/{len(moi)}), han {HET_HAN:%d/%m}"
    print(dong)
    with open(LOG, "a", encoding="utf-8") as f: f.write(dong + "\n")
    if not ds: return   # nguoi dung da thay lo khac → khong nhac nua
    hong = len(ds) - tot
    # lo 30 cai cua may 2 (cung shop, cung ngay mua): thu tu file goc, khong can ket noi may 2
    try: m2 = [f"{u}:{p}@{ip}:{port}" for ip, port, u, p in (l.strip().split(":") for l in open(tt["tep_m2"], encoding="utf-8-sig") if l.strip())]
    except (KeyError, OSError, ValueError): m2 = []
    if m2:
        with ThreadPoolExecutor(8) as ex: tot_m2 = sum(ex.map(thu, m2))
        dong2 = f"{dt.datetime.now():%d/%m %H:%M} proxy may 2 (30 cai): {tot_m2}/{len(m2)} tot"
        print(dong2)
        with open(LOG, "a", encoding="utf-8") as f: f.write(dong2 + "\n")
        ds, tot, hong = ds + m2, tot + tot_m2, hong + len(m2) - tot_m2
    if nay >= HET_HAN: moc, viec = "het_han", f"Proxy YouTube (70 cái máy 1 + 30 cái máy 2, mua 13/12) HẾT HẠN {HET_HAN:%d/%m} — mua thêm ngay"
    elif nay >= HET_HAN - dt.timedelta(days=1): moc, viec = "mai_het", f"Mai ({HET_HAN:%d/%m}) proxy YouTube (máy 1 + máy 2) hết hạn — mua thêm hôm nay"
    elif hong * 100 >= 30 * len(ds): moc, viec = "hong", f"Proxy YouTube mới hỏng {hong}/{len(ds)} cái — báo shop hoặc mua thêm"
    else: return
    if that and moc not in tt["da_nhac"]:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", MA, viec,
                        f"Lần thử gần nhất: {tot}/{len(ds)} còn tốt. Mua xong gửi file cho Claude."], cwd=DA)
        tt["da_nhac"].append(moc); json.dump(tt, open(LO, "w", encoding="utf-8"))


if __name__ == "__main__":
    main()
