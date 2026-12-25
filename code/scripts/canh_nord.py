"""CANH ACC NORD (25/12, nguoi dung dan "de y han tai khoan nord"). canh_app.py goi moi gio, 0 luot AI, chi doc DB.
App KHONG luu ngay het han → nhan ra acc ngung chay: tu lan dang duoc GAN NHAT cua acc, >= NGUONG nick khac nhau
bi Nord tu choi. Dua len web "Can quyet"; acc dang lai duoc → tu go.
Loi that trong post_history la "proxy authorization required", KHONG co so 407.

    py -X utf8 scripts/canh_nord.py            # THU: in tung acc
    py -X utf8 scripts/canh_nord.py --that     # dua len / go khoi web
"""
from __future__ import annotations

import collections
import datetime as dt
import os
import subprocess
import sys
from contextlib import closing

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
NGUONG = 8      # so nick khac nhau bi tu choi lien tiep; 20-25/12 loi thoang qua cao nhat 5 (M1, M2)
GIO_XEM = 24
DAU_HIEU = ("proxy authorization required", "407", "proxy die")


def la_loi_nord(loi) -> bool: return any(d in (loi or "").lower() for d in DAU_HIEU)


def tinh(luot) -> dict:
    """luot = [(acc, profile_id, result, error)] theo thoi gian tang dan → {acc: so nick bi tu choi tu lan dang duoc cuoi}."""
    hong = collections.defaultdict(set)
    for acc, pid, kq, loi in luot:
        if kq == "success": hong[acc].clear()
        elif la_loi_nord(loi): hong[acc].add(pid)
        else: hong[acc]     # acc co mat trong ket qua, loi khac khong tinh
    return {a: len(s) for a, s in hong.items()}


def doc(c) -> dict:
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=GIO_XEM)).strftime("%Y-%m-%dT%H:%M:%S")
    return tinh(c.execute("""select n.label, h.profile_id, h.result, h.error from post_history h
        join profiles p on p.id=h.profile_id join nord_accounts n on n.username=p.proxy_username
        where h.posted_at >= ? and coalesce(p.upload_bypass,0)=0 order by h.posted_at""", (moc,)).fetchall())


def chay(that: bool) -> dict:
    import cho_duyet, cum, db_app
    may = cum.may_nay()["ma_may"]
    with closing(db_app.ket_noi()) as c: kq = doc(c)
    dang_cho = cho_duyet.doc()
    for acc, n in sorted(kq.items()):
        ma = f"nord_ngung_{may}_{acc}".lower().replace(" ", "_")
        if not that: print(f"THỬ — Nord {acc}: {n} nick bị từ chối từ lần đăng được gần nhất" + (" → SẼ BÁO" if n >= NGUONG else "")); continue
        lenh = None
        if n >= NGUONG and ma not in dang_cho:
            lenh = ["them", ma, f"Nord {acc} ({may}) ngừng chạy: {n} nick liên tiếp bị từ chối, chưa bài nào lên lại",
                    "Có thể hết hạn. Xem trang tài khoản Nord, gia hạn thì máy tự đăng lại"]
        elif n == 0 and ma in dang_cho: lenh = ["xong", ma, f"Nord {acc} đăng lại được"]
        if lenh: subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), *lenh], cwd=DA, creationflags=0x08000000, timeout=120)
    return kq


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    chay("--that" in sys.argv)
