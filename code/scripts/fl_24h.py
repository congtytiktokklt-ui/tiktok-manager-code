"""FOLLOW TANG QUY VE DUNG 24 GIO (31/12/2026, nguoi dung duyet). Hai lan quet sang co hom cach 20 gio, co hom 28 gio (mat dien, chay bu)
→ cot 28/12 tren web cao gia. Moi cho hien "follow tang trong ngay" goi quy(); den / dong canh bao goi giam_lien()."""
import datetime as dt

NGAY_GIAM = 3   # giam tu chung nay ngay lien thi den Tang truong vang


def quy(x: dict):
    """x = 1 dong chi_so.jsonl → so follow tang quy ve 24 gio. Khong biet cach may gio (dong cu) → giu so goc.
    Dong co 'tang_fl_tho' = cong_ty.tang_24h da quy san tung nick → KHONG quy lan nua."""
    if "tang_fl_tho" in x: return x.get("tang_fl_1n")
    tang, gio = x.get("tang_fl_1n"), x.get("gio_quet_tb")
    return tang if tang is None or not gio else round(tang * 24 / gio)


def giam_lien(ds: list, khoa=lambda x: x.get("tang_fl_tb_nick")) -> int:
    """So ngay giam lien tiep tinh toi dong cuoi. Thieu ngay, thieu so hoac quet do dang → dung dem, khong doan."""
    n = 0
    for truoc, nay in zip(ds[-2::-1], ds[::-1]):
        a, b = khoa(truoc), khoa(nay)
        if a is None or b is None or truoc.get("du_doc") is False or nay.get("du_doc") is False: break
        if (dt.date.fromisoformat(nay["ngay"]) - dt.date.fromisoformat(truoc["ngay"])).days != 1 or b >= a: break
        n += 1
    return n
