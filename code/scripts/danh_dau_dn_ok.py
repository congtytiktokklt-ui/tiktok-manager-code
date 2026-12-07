"""Danh dau nick dang nhap TAY (ngoai nick_moi) la dang_nhap_ok trong data/nick_moi/trang_thai.json de luot nick_moi
sau tu gan kenh. Chi danh dau nick DB xac nhan co @ + cookie + sec_uid. Cho nick_moi khong chay (khoa).
    py -X utf8 scripts/danh_dau_dn_ok.py 562,573,...
"""
import sys, os, json, time, datetime as dt, sqlite3
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(DA, "scripts"))
from db_app import DB
TT = os.path.join(DA, "data/nick_moi/trang_thai.json"); KHOA = os.path.join(DA, "data/nick_moi/dang_chay.lock")
ids = [int(x) for x in sys.argv[1].split(",")]
while os.path.exists(KHOA): time.sleep(30)
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
tt = json.load(open(TT, encoding="utf-8")); ok = []
for p in ids:
    r = c.execute("select tiktok_account is not null and length(cookie)>100 and sec_uid is not null from profiles where id=?", (p,)).fetchone()
    if r and r[0] and str(p) in tt and tt[str(p)]["trang_thai"] not in ("dang_nhap_ok", "xong_bat_lich", "hen_bat"):
        tt[str(p)].update(trang_thai="dang_nhap_ok", dang_nhap_luc=dt.datetime.now().isoformat(timespec="minutes"), ghi_chu="dang nhap tay bang username 07/12"); ok.append(p)
json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("danh dau dang_nhap_ok:", ok)
