"""THEO DOI LO PROXY YOUTUBE CO HAN (nguoi dung 13/12 + 16/12: "han 3 ngay ... nhac mua them").

Moi may tu theo doi lo cua minh: data/canh_app/proxy_lo_yt.json (chi host:port, KHONG mat khau):
    {"ngay_mua": "2026-12-16", "het_han": "2026-12-19", "host": ["ip:port", ...], "da_nhac": [], "kem": " + máy 2 100 cái"}
16/12 nguoi dung: "nhac may 1 thoi" → chi M1 chay task; lo may 2 cung han ghi vao "kem" de 1 loi nhac cho ca 2 may.
Moi 6 tieng (task "TiktokManager - theo doi proxy ytb"): thu that tung proxy cua lo (dong dang co trong app) bang yt-dlp,
ghi log; truoc han 1 ngay / ngay het han / >= 30% hong → them muc "Can ban quyet" tren web. Qua han 2 ngay thi tu dung.
    py -X utf8 scripts/theo_doi_proxy_yt.py                     # THU: chi thu va in
    py -X utf8 scripts/theo_doi_proxy_yt.py --that
    py -X utf8 scripts/theo_doi_proxy_yt.py lo-moi 2026-12-19 <tep_sao_luu_cu.txt> --that
        # ghi lo moi = dong trong app KHONG co trong tep sao luu cu (hoac: lo-moi <han> --tep <tep_proxy_mua.txt>)
Log: data/canh_app/theo_doi_proxy_yt.log. Ban lo 13/12: data/sao_luu_code/theo_doi_proxy_yt_1312.py
"""
import datetime as dt
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import hoi_sinh_proxy_yt as h
import doi_kenh_2nick_0512 as m

OUT = os.path.join(DA, "data", "canh_app")
LO = os.path.join(OUT, "proxy_lo_yt.json")
LOG = os.path.join(OUT, "theo_doi_proxy_yt.log")
VIDEO = ("7l2cdjNQ43Y", "okwTV0IyrBU")
MAY = json.load(open(os.path.join(DA, "data", "may.json"), encoding="utf-8"))


def host(dong: str) -> str:
    """ip:port cua 1 dong proxy — dang user:pass@ip:port hoac ip:port:user:pass."""
    return dong.split("@")[-1] if "@" in dong else ":".join(dong.split(":")[:2])


def url(dong: str) -> str:
    if "@" in dong: return "http://" + dong
    ip, port, u, p = dong.split(":", 3)
    return f"http://{u}:{p}@{ip}:{port}"


def thu(dong: str) -> bool:
    for v in VIDEO:   # thu lai 1 video khac truoc khi ket luan hong
        try:
            p = subprocess.run([m.YT, "--proxy", url(dong), "--simulate", "--no-warnings", "-q", "--socket-timeout", "20",
                                "https://www.youtube.com/shorts/" + v], capture_output=True, timeout=90)
            if p.returncode == 0: return True
        except subprocess.TimeoutExpired:
            pass
    return False


def lo_moi(a: list) -> None:
    han = dt.date.fromisoformat(a[0])
    app = [host(x) for x in h._dong(h.doc_cau_hinh()[0])]
    if a[1] == "--tep": ds = {host(l.strip()) for l in open(a[2], encoding="utf-8-sig") if l.strip()}; moi = [x for x in app if x in ds]
    else: cu = {host(l.strip()) for l in open(a[1], encoding="utf-8-sig") if l.strip()}; moi = [x for x in app if x not in cu]
    tt = {"ngay_mua": f"{dt.date.today()}", "het_han": f"{han}", "host": moi, "da_nhac": []}
    print(f"{MAY['ma_may']}: lo moi {len(moi)} proxy (app co {len(app)}), han {han:%d/%m}")
    if "--that" in sys.argv: json.dump(tt, open(LO, "w", encoding="utf-8"), ensure_ascii=False)


def main() -> None:
    if len(sys.argv) > 2 and sys.argv[1] == "lo-moi": return lo_moi(sys.argv[2:])
    that = "--that" in sys.argv
    nay = dt.date.today()
    tt = json.load(open(LO, encoding="utf-8"))
    han = dt.date.fromisoformat(tt["het_han"]); mua = dt.date.fromisoformat(tt["ngay_mua"])
    if nay > han + dt.timedelta(days=2): return
    moi = set(tt["host"])
    ds = [x for x in h._dong(h.doc_cau_hinh()[0]) if host(x) in moi]
    with ThreadPoolExecutor(8) as ex:
        tot = sum(ex.map(thu, ds))
    dong = f"{dt.datetime.now():%d/%m %H:%M} {MAY['ma_may']} lo {mua:%d/%m}: {tot}/{len(ds)} tot (app con {len(ds)}/{len(moi)}), han {han:%d/%m}"
    print(dong)
    with open(LOG, "a", encoding="utf-8") as f: f.write(dong + "\n")
    if not ds: return   # nguoi dung da thay lo khac → khong nhac nua
    ten = f"Proxy YouTube {MAY['ten'].lower()} ({len(moi)} cái{tt.get('kem', '')}, mua {mua:%d/%m})"   # kem: lo may kia cung han, vd " + máy 2 100 cái"
    hong = len(ds) - tot
    if nay >= han: moc, viec = "het_han", f"{ten} HẾT HẠN hôm nay {han:%d/%m} — mua thêm ngay"
    elif nay >= han - dt.timedelta(days=1): moc, viec = "mai_het", f"Mai ({han:%d/%m}) {ten} hết hạn — mua thêm hôm nay"
    elif hong * 100 >= 30 * len(ds): moc, viec = "hong", f"{ten} hỏng {hong}/{len(ds)} cái — báo shop hoặc mua thêm"
    else: return
    if that and moc not in tt["da_nhac"]:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", f"proxy_ytb_{MAY['ma_may'].lower()}", viec,
                        f"Lần thử gần nhất: {tot}/{len(ds)} còn tốt. Mua xong dán vào app, nhắn Claude 'đã thêm proxy'."], cwd=DA)
        tt["da_nhac"].append(moc); json.dump(tt, open(LO, "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
