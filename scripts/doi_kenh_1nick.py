# -*- coding: utf-8 -*-
"""DOI KENH NGUON cho 1 nick (04/12): tu chon kenh Shorts sach trong kho da duyet roi dung doi_kenh_5nick_0212.mot_nick
(sao luu lich, xoa hang cho cu, nap Shorts, thu tai, BAT lai). Dung cho nick trong data/xu_ly_ngay/can_doi_kenh.json.

    py -X utf8 scripts/doi_kenh_1nick.py 92            # THU: in kenh se chon
    py -X utf8 scripts/doi_kenh_1nick.py 92 --that [--kenh @handle]
Chon: kho duyet OK (chua dung), chia_phan=False (Shorts), tieng Anh >= 0.9, hindi 0, trung vi view cao nhat, KHAC chu de kenh cu neu biet.
Ghi so: data/xu_ly_ngay/da_doi_kenh.json. Chi nick KHONG phai da ban, lich dang BAT.
"""
import sys, os, json
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import kho_kenh as k
import doi_kenh_5nick_0212 as m
import db_app

def chon(chu_de_cu=None, handle=None):
    ok = set(k.doc_duyet()["ok"])
    ds = [x for x in k.kho() if x["cid"] in ok and not x["chia_phan"] and x.get("en", 0) >= 0.9 and x.get("hindi", 0) == 0
          and x.get("so_shorts_mau", 0) >= 30 and (not handle or x["handle"].lower() == handle.lower())]
    if chu_de_cu: ds = [x for x in ds if x["chu_de"] != chu_de_cu] or ds
    ds.sort(key=lambda x: -(x.get("trung_vi") or 0))
    return ds[0] if ds else None

def main():
    pid = int(sys.argv[1]); that = "--that" in sys.argv
    h = sys.argv[sys.argv.index("--kenh") + 1] if "--kenh" in sys.argv else None
    c = db_app.ket_noi()
    r = c.execute("select p.tiktok_account, s.youtube_url, s.enabled from profiles p join profile_schedules s on s.profile_id=p.id where p.id=?", (pid,)).fetchone()
    if not r or not r[2]: print("nick khong co lich BAT → bo qua"); return
    if pid in {int(x) for x in json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8"))}: print("acc da ban → bo qua"); return
    try: nick = json.loads(r[0])["user"]["uniqueId"]
    except Exception: nick = str(r[0])[:30]
    x = chon(handle=h)
    if not x: print("khong co kenh phu hop trong kho"); return
    print(f"#{pid} {nick}: {r[1]} -> {x['handle']} ({x['chu_de']}, {x['sub']} sub, trung vi {x.get('trung_vi')})")
    if not that: print("THU — them --that"); return
    from mcp import may
    ds = dict(pid=pid, tiktok=nick, handle=x["handle"], kenh=f"https://www.youtube.com/{x['handle']}/shorts", chia=False,
              channel_id=x["cid"], ten_kenh=x["ten"], sub=x["sub"], quoc_gia=x.get("quoc_gia") or "", muc="kho", kenh_cu=r[1])
    tt = {}
    m.mot_nick(ds, tt, may)
    f = os.path.join(DA, "data", "xu_ly_ngay", "da_doi_kenh.json"); os.makedirs(os.path.dirname(f), exist_ok=True)
    so = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    so[str(pid)] = {"tu": r[1], "sang": ds["kenh"], "ket_qua": tt.get(str(pid), {})}
    json.dump(so, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__": main()
