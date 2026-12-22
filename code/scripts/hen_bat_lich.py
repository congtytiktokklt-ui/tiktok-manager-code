"""HEN BAT LICH (04/12/2026): lich da luu TAT, toi han thi tu BAT.
Nguoi dung 04/12: "dat lich 2 ngay da chua dang voi" -> nick moi gan kenh + nap video xong de TAT, 2 ngay sau moi bat.

    py -X utf8 -u scripts/hen_bat_lich.py            # THU: in hen nao toi han, KHONG bat
    py -X utf8 -u scripts/hen_bat_lich.py --that     # lam that (task 'dang bu bai loi' goi moi gio 08-22)

Hen ghi o data/hen_bat_lich.json (gan_kenh_moi.py --hen-bat-ngay N tu them). Toi han: bat bang chuoi_89.bat() voi dung
ke hoach cua lan gan kenh do -> ne +-15' quanh gio dang, khong bat neu trung kenh / kenh trong app khac ke hoach.
Truoc khi bat loai: profile khong con o folder chinh, acc da ban, mat dang nhap (nick chet / bi chuyen folder).
Nick chua bat duoc thi thu lai moi gio; qua han 24 gio van chua bat -> ghi "can_xem", thoi thu. Log: data/hen_bat_lich_log.txt.
"""
import json, os, sys, datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
TEP = os.path.join(DA, "data", "hen_bat_lich.json")
LOG = os.path.join(DA, "data", "hen_bat_lich_log.txt")
QUA_HAN_GIO = 24


def doc():
    try: return json.load(open(TEP, encoding="utf-8"))
    except (OSError, ValueError): return []


def luu(ds):
    json.dump(ds, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def ghi(m):
    m = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(m)
    with open(LOG, "a", encoding="utf-8") as f: f.write(m + "\n")


def them(thu_muc, pids, ngay):
    """Them 1 hen: bat cac pid (ke hoach o thu_muc) sau `ngay` ngay. -> gio bat (iso)."""
    luc = (dt.datetime.now() + dt.timedelta(days=ngay)).isoformat(timespec="minutes")
    ds = doc()
    ds.append({"thu_muc": os.path.relpath(thu_muc, DA), "pids": sorted(int(p) for p in pids), "bat_tu": luc,
               "tao_luc": dt.datetime.now().isoformat(timespec="minutes"), "da_bat": [], "can_xem": {}, "xong": False})
    luu(ds); ghi(f"HẸN bật {len(pids)} profile lúc {luc} (kế hoạch {os.path.relpath(thu_muc, DA)}): {sorted(pids)}")
    return luc


def con_hop_le(pids):
    """Profile van o folder chinh, da dang nhap, khong phai acc da ban -> {pid: ly do} cua nick bi loai."""
    import db_app
    from cau_hinh import doc as doc_cau_hinh
    c = db_app.ket_noi(); fid = c.execute("select id from folders where name=?", (doc_cau_hinh()["folder_chinh"],)).fetchone()[0]
    try: da_ban = {int(x) for x in json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8"))}
    except Exception: da_ban = set()
    loai = {}
    for p in pids:
        r = c.execute("select folder_id, coalesce(cookie,''), deleted_at from profiles where id=?", (p,)).fetchone()
        if not r or r[2]: loai[p] = "profile không còn"
        elif p in da_ban: loai[p] = "acc đã bán"
        elif r[0] != fid: loai[p] = "không còn ở folder chính"
        elif not r[1]: loai[p] = "mất đăng nhập"
    return loai


def danh_dau_so(pids):
    """kenh_youtube.json: phan_cong cua cac pid vua bat -> bat='ok'."""
    tep = os.path.join(DA, "data", "kenh_youtube.json")
    k = json.load(open(tep, encoding="utf-8")); n = 0
    for e in k.get("phan_cong", []):
        if e.get("profile_id") in pids and e.get("bat") != "ok": e["bat"] = "ok"; e["bat_luc"] = dt.datetime.now().isoformat(timespec="minutes"); n += 1
    if n: json.dump(k, open(tep, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def main():
    that = "--that" in sys.argv
    ds = doc(); bay = dt.datetime.now()
    toi = [h for h in ds if not h["xong"] and bay >= dt.datetime.fromisoformat(h["bat_tu"])]
    cho = [h for h in ds if not h["xong"] and h not in toi]
    for h in cho: print(f"Chưa tới hạn: {len(h['pids'])} profile, bật từ {h['bat_tu']}")
    if not toi: print("Không có hẹn nào tới hạn."); return
    import chuoi_89 as c
    for h in toi:
        con = [p for p in h["pids"] if p not in h["da_bat"] and str(p) not in h["can_xem"]]
        loai = con_hop_le(con)
        for p, ly in loai.items(): h["can_xem"][str(p)] = ly; ghi(f"#{p}: KHÔNG bật — {ly}")
        con = [p for p in con if p not in loai]
        print(f"Tới hạn ({h['bat_tu']}): cần bật {con}")
        if not that or not con: continue
        thu_muc = os.path.join(DA, h["thu_muc"])
        c.KE_HOACH = os.path.join(thu_muc, "ke_hoach.json"); c.TRANG_THAI = os.path.join(thu_muc, "trang_thai.json")
        kh_goc = json.load(open(c.KE_HOACH, encoding="utf-8"))
        # chi bat cac pid cua hen nay: ke hoach tam chi gom cac pid con lai
        tam = os.path.join(thu_muc, "ke_hoach_hen_bat.json")
        json.dump({**kh_goc, "gan": [x for x in kh_goc["gan"] if x["pid"] in con]}, open(tam, "w", encoding="utf-8"), ensure_ascii=False)
        c.KE_HOACH = tam
        try:
            c.bat()
        except Exception as e:
            ghi(f"LỖI khi bật: {e!r}"[:300])
        tt = c.doc_tt()
        moi = [p for p in con if tt.get(str(p), {}).get("bat") == "ok"]
        h["da_bat"] = sorted(set(h["da_bat"]) | set(moi))
        if moi: danh_dau_so(moi); ghi(f"BẬT lịch {len(moi)} profile: {moi}")
        chua = [p for p in con if p not in moi]
        if chua and bay >= dt.datetime.fromisoformat(h["bat_tu"]) + dt.timedelta(hours=QUA_HAN_GIO):
            for p in chua:
                r = tt.get(str(p), {}); h["can_xem"][str(p)] = f"quá hạn {QUA_HAN_GIO}h chưa bật được (bat={r.get('bat')}, loi={r.get('loi')}, canh={r.get('canh')})"
            ghi(f"CẦN XEM: {chua} quá hạn {QUA_HAN_GIO}h vẫn chưa bật được")
        elif chua:
            ghi(f"Chưa bật được {chua} → thử lại lượt sau")
    for h in toi:
        if set(h["da_bat"]) | {int(p) for p in h["can_xem"]} >= set(h["pids"]): h["xong"] = True
    if that:   # 22/12: doc lai roi moi ghi — luot nhap nick co the them hen moi trong luc dang bat
        xong = {(h["thu_muc"], h["tao_luc"]): h for h in toi}
        luu([xong.get((h["thu_muc"], h["tao_luc"]), h) for h in doc()])


if __name__ == "__main__":
    main()
