"""CHI DOC danh sach proxy YouTube trong DB cua app. 29/12: tach tu hoi_sinh_proxy_yt.py khi nguoi dung bao xoa han phan tu cuu proxy
(khong bam nut, khong mo cua so app). Dung boi canh_app (canh bao loi tai), xoay_proxy_yt, bo_dai_proxy_yt."""
import json
import db_app

NGUONG_PT = 10      # >= 10% bi app ghi chet = dang de y


def doc_cau_hinh():
    """→ (danh sach dang chu, tap ip:cong bi app ghi chet, dang bat?)"""
    c = db_app.ket_noi()
    try: cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
    finally: c.close()
    try: chet = {str(x) for x in json.loads(cf.get("ytextract_proxy_dead") or "[]")}
    except ValueError: chet = set()
    return cf.get("ytextract_proxy_list") or "", chet, cf.get("ytextract_proxy_enabled") == "1"


def _dong(ds_chu): return [x for x in ds_chu.splitlines() if x.strip()]
def _la_chet(dong, chet): return dong.split("@")[-1].strip() in chet


def dem_chet():
    ds_chu, chet, bat = doc_cau_hinh()
    ds = _dong(ds_chu)
    return len(ds), sum(_la_chet(x, chet) for x in ds), bat


def _url(dong):
    dong = dong.strip()
    if "://" in dong: return dong
    if "@" in dong: return "http://" + dong
    p = dong.split(":", 3)
    return f"http://{p[2]}:{p[3]}@{p[0]}:{p[1]}" if len(p) == 4 else "http://" + dong
