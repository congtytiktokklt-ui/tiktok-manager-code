# -*- coding: utf-8 -*-
"""THU KENH MOI HANG A/B (30/12/2026, nguoi dung "duyet het" qua chat web):
  1) 40 nick lich BAT, >=15 bai, 7 ngay khong them follow, chua bai nao >=1.000 view: 20 DOI sang kenh hang A/B (cham_kenh.py), 20 GIU. So 06/01/2027.
  2) 20 trong 127 nick M1 tam tat 23/12: kenh moi hang A/B, 1 bai/ngay, bat lai. 7 ngay van khong len → de xuat bo han (nguoi dung quyet).
Khong mo luat tu doi kenh (TAM_DUNG.txt van giu). Doi kenh = doi_kenh_1nick.py --kenh (sao luu lich cu, nap >=30 Shorts, thu tai, dat moi bat).

    py -X utf8 scripts/thu_kenh_moi_3012.py ung-vien          # in JSON ung vien may nay (chi doc)
    py -X utf8 scripts/thu_kenh_moi_3012.py lap               # M1: chia nhom 2 may + kenh, ghi data/thu_kenh_moi_3012.json (chua dong app)
    py -X utf8 scripts/thu_kenh_moi_3012.py chay [--that]     # lam phan cua may nay; chay lai duoc, bo qua nick da xong / da thu
Ket qua: data/thu_kenh_moi_3012_kq.json, nhat ky data/thu_kenh_moi_3012.log"""
import collections, datetime as dt, json, os, random, re, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import so_an_toan
KH = os.path.join(DA, "data", "thu_kenh_moi_3012.json"); KQ = os.path.join(DA, "data", "thu_kenh_moi_3012_kq.json")
TN = os.path.join(DA, "data", "thi_nghiem_kenh_moi_3012.json"); PHIEN = "thu-kenh-moi-3012"
TRANH = re.compile(r"girl|fart|news|sexy|gta|football", re.I)   # kenh de vi pham / khong hop


def may_nay(): return json.load(open(os.path.join(DA, "data", "may.json"), encoding="utf-8"))["ma_may"]


def ung_vien():
    import cho_song, db_app, dieu_tiet_bai as dtb, nick_buff, soi_studio as ss, web_do as w, web_nay as n
    from tang_bai import tn_dang_chay
    c = db_app.ket_noi(); nick = nick_buff.bo(n._nick()); fl = w.fl_theo_ngay(); bat, sb, can = n._dang_bai(); vw = cho_song.view_nick()
    cu = max(fl); b = fl[cu]; a = fl.get((dt.date.fromisoformat(cu) - dt.timedelta(days=7)).isoformat()) or {}
    bv = {int(p) for p in (so_an_toan.doc(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", [])}
    loai = set(ss.acc_da_ban(c)) | set(ss.acc_beta(c)) | set(tn_dang_chay()) | bv | {int(p) for p in so_an_toan.doc(dtb.TT, {})}
    nc = so_an_toan.doc(os.path.join(DA, "data", "nick_chet", "trang_thai.json"), {}) or {}
    phan = {e.get("profile_id"): e for e in json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))["phan_cong"]}
    ra = {"may": may_nay(), "chay": [], "tat": []}
    for p, t, on, ck in c.execute("select p.id, s.time_slots, s.enabled, coalesce(p.cookie,'')<>'' from profiles p join profile_schedules s on s.profile_id=p.id "
                                  "join folders f on f.id=p.folder_id where p.deleted_at is null and f.name='Acc đang nuôi'"):
        cao = vw.get(p, (0, 0))[1]; khung = json.loads(t or "[]")
        if p not in nick or p in loai or not ck or not khung or not 10 <= cao < 1000: continue
        x = {"pid": p, "khung": len(khung), "cao": cao, "fl": b.get(p), "chu_de": (phan.get(p) or {}).get("chu_de")}
        if on and p not in can and p in a and p in b and b[p] <= a[p] and sb.get(p, 0) >= 15: ra["chay"].append(x)
        if not on and "tạm tắt 23/12" in (nc.get(str(p)) or {}).get("ly_do", ""): ra["tat"].append(x)
    return ra


def kho():
    import kho_kenh
    ds = [k for k in kho_kenh.da_duyet() if (k.get("cham") or {}).get("hang") in ("A", "B") and not k.get("chia_phan") and (k.get("en") or 0) >= .9
          and not k.get("hindi") and (k.get("so_shorts_mau") or 0) >= 30 and (k.get("sub") or 0) < 300_000 and not TRANH.search(k["handle"])]
    return sorted(ds, key=lambda k: -k["cham"]["diem"])


def lap():
    if may_nay() != "M1": sys.exit("Chỉ lập ở M1")
    if os.path.exists(KH): sys.exit("Đã có kế hoạch " + KH)
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "may_kia.py"), "M2", "py -X utf8 scripts/thu_kenh_moi_3012.py ung-vien; py -X utf8 scripts/thu_kenh_moi_3012.py kho"],
                       capture_output=True, text=True, encoding="utf-8")
    dong = [l for l in r.stdout.splitlines() if l.startswith(("{", "["))]; uv2, kho2 = json.loads(dong[0]), set(json.loads(dong[1])); uv1 = ung_vien()
    rd = random.Random(3012); kq = {"M1": [], "M2": []}
    for uv in (uv1, uv2):   # cap doi: cung may, cung so khung, view cao nhat gan nhau; tung dong xu trong cap
        ds = sorted(uv["chay"], key=lambda x: (x["khung"], x["cao"])); cap = [(a, b) for a, b in zip(ds[::2], ds[1::2]) if a["khung"] == b["khung"]]
        for i, c in enumerate(rd.sample(cap, min(10, len(cap)))):
            t, k = rd.sample(c, 2); kq[uv["may"]] += [{**t, "nhom": "T", "cap": i}, {**k, "nhom": "C", "cap": i}]
    kq["M1"] += [{**x, "nhom": "TAT"} for x in rd.sample(uv1["tat"], min(20, len(uv1["tat"])))]
    can = [(m, x) for m, l in kq.items() for x in l if x["nhom"] != "C"]; con = [k for k in kho() if k["handle"] in kho2]
    dem = collections.Counter(); chon = []
    for k in con:   # toi da 5 kenh cung ngach nho; lay du 2 kenh/nick (kenh dau hong thi dung kenh sau)
        if dem[k["cham"]["nho"]] < 8 and len(chon) < 2 * len(can): dem[k["cham"]["nho"]] += 1; chon.append(k)
    if len(chon) < 2 * len(can): sys.exit(f"Thiếu kênh: {len(chon)} / {2 * len(can)}")
    rd.shuffle(can)
    for i, (m, x) in enumerate(can): x["kenh"] = [{"handle": k["handle"], "hang": k["cham"]["hang"], "diem": k["cham"]["diem"], "nho": k["cham"]["nho"]} for k in (chon[i], chon[len(can) + i])]
    so_an_toan.ghi(KH, {"lap": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "ung_vien": {u["may"]: [len(u["chay"]), len(u["tat"])] for u in (uv1, uv2)}, **kq})
    print({m: collections.Counter(x["nhom"] for x in l) for m, l in kq.items()}, "ứng viên", {u["may"]: [len(u["chay"]), len(u["tat"])] for u in (uv1, uv2)})


def log(m): print(f"{dt.datetime.now():%d/%m %H:%M} {m}", flush=True)


def trang(p):
    import db_app
    c = db_app.ket_noi()
    try: r = c.execute("select enabled, youtube_url, time_slots from profile_schedules where profile_id=?", (p,)).fetchone()
    finally: c.close()
    return bool(r[0]), r[1] or "", json.loads(r[2] or "[]")


def chay(that):
    import dieu_tiet_bai as dtb, khoa_viec, soi_studio as ss, xep_gio
    ds = so_an_toan.doc(KH, {})[may_nay()]; kq = so_an_toan.doc(KQ, {}) or {}
    if not that:
        for x in ds: print(x["pid"], x["nhom"], x["khung"], "khung, cao nhất", x["cao"], [k["handle"] for k in x.get("kenh", [])])
        return
    hs = xep_gio.he_so_gio()[0]
    if not os.path.exists(TN):   # giu cho ca 2 nhom truoc khi doi: tang_bai / dieu_tiet / doi_kenh khong dung vao
        so_an_toan.ghi(TN, {"ten": "Nick im chưa từng có bài ≥1.000 view: đổi sang kênh hạng A/B (T) so với giữ kênh cũ (C)", "bat_dau": f"{dt.date.today()}",
                            "so_ket_qua": "2027-01-06", "trang_thai": "dang_chay", "may": may_nay(), "chinh": "pt_1k", "cach_so": "Tỷ lệ bài đạt 1.000 xem và follow mỗi ngày, bài sau ngày đổi",
                            "nguoi_dung": "30/12 'duyệt hết'", "nick": [{"pid": x["pid"], "nhom": x["nhom"], "cap": x["cap"], "vao": f"{dt.date.today()}"} for x in ds if x["nhom"] in "TC"]})
    for x in [x for x in ds if x["nhom"] != "C"]:
        p = x["pid"]
        if str(p) in kq: continue
        for _ in range(20):
            if not khoa_viec.ai_giu(nick=[p]): break
            time.sleep(60)
        else: log(f"#{p}: phiên khác giữ, bỏ qua lượt này"); continue
        on, url, khung = trang(p)
        if on != (x["nhom"] == "T"): log(f"#{p}: lịch đã bị đổi từ lúc lập, bỏ qua"); kq[str(p)] = {"kq": "bo_qua"}; so_an_toan.ghi(KQ, kq); continue
        khoa_viec.giu(PHIEN, "thử kênh mới hạng A/B", nick=[p], gio=1)
        try:
            if x["nhom"] == "TAT" and len(khung) > 1:
                ok, db = dtb.luu_slot(p, [max(khung, key=lambda s: dtb.diem_slot(s, hs))])
                if not ok or trang(p)[0]: log(f"#{p}: LỖI giảm khung {db}"); kq[str(p)] = {"kq": "loi_khung"}; so_an_toan.ghi(KQ, kq); continue
            e = {"kq": "khong_doi", "kenh_cu": url, "khung_cu": khung}
            for k in x["kenh"]:
                r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(p), "--kenh", k["handle"], "--that", "--ly-do", f"thử kênh hạng {k['hang']} (người dùng duyệt 30/12)"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA, timeout=3000)
                on2, url2, kh2 = trang(p); cuoi = (r.stdout.strip().splitlines() or [r.stderr[-200:] or "?"])[-1][:260]
                if url2 != url:   # da sang kenh moi: khong thu them kenh nua
                    e.update(kq="xong" if on2 else "da_doi_chua_bat", kenh=k["handle"], khung=kh2, luc=f"{dt.datetime.now():%Y-%m-%d %H:%M}"); break
                log(f"#{p} {k['handle']}: chưa đổi — {cuoi}")
            kq[str(p)] = {**e, "nhom": x["nhom"]}; so_an_toan.ghi(KQ, kq); log(f"#{p} {x['nhom']}: {e['kq']} {e.get('kenh', '')} | {cuoi}")
            if e["kq"] == "xong" and x["nhom"] == "TAT":
                nc = os.path.join(DA, "data", "nick_chet", "trang_thai.json"); tt = so_an_toan.doc(nc, {})
                if tt.pop(str(p), None) is not None: so_an_toan.ghi(nc, tt)
        except Exception as loi: log(f"#{p}: LỖI {loi!r}"[:300])
        finally: khoa_viec.tha(PHIEN)
        time.sleep(5)
    log("XONG " + json.dumps(collections.Counter(f"{v.get('nhom')}:{v['kq']}" for v in kq.values()), ensure_ascii=False))


if __name__ == "__main__":
    a = sys.argv[1:] or [""]
    if a[0] == "ung-vien": print(json.dumps(ung_vien(), ensure_ascii=False))
    elif a[0] == "kho": print(json.dumps([k["handle"] for k in kho()]))
    elif a[0] == "lap": lap()
    elif a[0] == "chay": chay("--that" in a)
    else: sys.exit(__doc__)
