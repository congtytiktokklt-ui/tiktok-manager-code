# -*- coding: utf-8 -*-
"""CHO SONG (29/12/2026, nguoi dung: "co nhieu kenh lau no khong len nhung bong 1 ngay no can xu huong" → duyet "Giam bai 280 nick").
Nick im lau KHONG tat lich, chi con 1 bai/ngay; co bai >= 1.000 view thi tra lai khung cu ngay (>= 10.000 view: tang_bai.py nang len 3).

Vao so khi (chi luc nguoi dung gat, lenh --them): lich BAT, folder "Acc dang nuoi", bai dau >= 14 ngay, >= 8 bai da do,
chua bai nao >= 1.000 view, dang > 1 khung. Loai: acc ban, beta, buff, bao ve, thi nghiem dang chay, dang bi dieu_tiet, ngoi sao.
Khong tu them nick moi vao so, TRU nick 0 follow (30/12, nguoi dung duyet "giu 1 bai/ngay, ngung de xuat bo"): moi luot tu vao, toi da 20.
dieu_tiet_bai.py goi main() moi luot: lam not nick bi hoan + tra lai nick da bat len.
    py -X utf8 scripts/cho_song.py                  # THU: nick trong so se giam / tra lai
    py -X utf8 scripts/cho_song.py --them           # THU: danh sach se vao so
    py -X utf8 scripts/cho_song.py --them --that    # vao so + giam (nguoi dung da gat)
    py -X utf8 scripts/cho_song.py --that           # chi lam tiep so dang co
So: data/dieu_tiet/cho_song.json {pid: {vao, slot_cu, slot_giu, giam_luc}}; slot_cu = null la chua giam."""
import collections, datetime as dt, json, os, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
import so_an_toan
SO = os.path.join(DA, "data", "dieu_tiet", "cho_song.json"); KHO = os.path.join(DA, "data", "kho_video", "kho_video.jsonl")
NGAY, IT_NHAT, MOC, KHO_CU, TRAN_0FL = 14, 8, 1000, 36, 20


def doc() -> dict: return so_an_toan.doc(SO, {})


def dang_cho() -> set: return {int(p) for p in doc()}


def nen_vao(ngay_tuoi, so_bai, view_max, so_khung) -> bool:
    return ngay_tuoi >= NGAY and so_bai >= IT_NHAT and view_max < MOC and so_khung > 1


def view_nick():
    """{pid: (so bai, view cao nhat)} ca doi nick (kho video) gop lan do moi nhat. Kho cu qua → dung, khong doan."""
    import dieu_tiet_bai as dtb
    if time.time() - os.path.getmtime(KHO) > KHO_CU * 3600: raise RuntimeError(f"kho video cũ quá {KHO_CU} giờ")
    so, cao = collections.Counter(), collections.Counter()
    with open(KHO, encoding="utf-8") as f:
        for l in f:
            r = json.loads(l); p = r["pid"]; so[p] += 1; cao[p] = max(cao[p], r.get("play") or 0)
    for p, v in dtb.video_gan({})[0].items(): cao[p] = max([cao[p]] + [a.get("play") or 0 for a in v])
    return {p: (so[p], cao[p]) for p in so.keys() | cao.keys()}


def ung_vien(c, vw) -> list:
    import dieu_tiet_bai as dtb, nick_buff, soi_studio as ss
    from tang_bai import jl, tn_dang_chay
    bao_ve = {int(p) for p in (so_an_toan.doc(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", [])}
    sao = {int(p) for p in (jl(os.path.join(DA, "data", "ngoi_sao_muc.json"), {}) or {}).get("muc", {})}
    loai = set(ss.acc_da_ban(c)) | set(ss.acc_beta(c)) | set(nick_buff.ds()) | set(tn_dang_chay()) | bao_ve | sao | {int(p) for p in so_an_toan.doc(dtb.TT, {})} | dang_cho()
    dau = {p: dt.datetime.fromisoformat(t[:19]).replace(tzinfo=dt.timezone.utc).timestamp() for p, t in
           c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id")}
    ra = []
    for p, t in c.execute("select s.profile_id, s.time_slots from profile_schedules s join profiles p on p.id=s.profile_id "
                          "join folders f on f.id=p.folder_id where s.enabled=1 and p.deleted_at is null and f.name='Acc đang nuôi'"):
        if p in loai or p not in dau or p not in vw: continue
        if nen_vao((time.time() - dau[p]) / 86400, *vw[p], len(json.loads(t or "[]"))): ra.append(p)
    return sorted(ra)


def nick_0fl_that() -> set:
    """0 follow that: bo nick bao ve va nick nghi quet doc sai."""
    import nick_0fl
    return {x["pid"] for x in nick_0fl.tinh() if x["trang_thai"] not in ("bao_ve", "nghi_doc_sai")}


def viec(so, lich, vw):
    """(giam, tra): giam = [pid] chua cat; tra = [pid] da bat len. Nick tat lich / khong con lich: de yen."""
    giam, tra = [], []
    for k, e in so.items():
        p = int(k)
        if p not in lich: continue
        if vw.get(p, (0, 0))[1] >= MOC: tra.append(p)
        elif not e.get("slot_cu") and len(lich[p]) > 1: giam.append(p)
    return giam, tra


def main(that=None, them=None):
    that = ("--that" in sys.argv) if that is None else that
    them = ("--them" in sys.argv) if them is None else them
    import db_app, dieu_tiet_bai as dtb, khoa_viec, soi_studio as ss, xep_gio
    so = doc()
    c = db_app.ket_noi(); vw = view_nick()
    if not them:
        khong = nick_0fl_that(); moi = [p for p in ung_vien(c, vw) if p in khong][:TRAN_0FL]
        if moi: print(f"Chờ sóng: {len(moi)} nick 0 follow lâu ngày vào sổ: {moi}")
        for p in moi: so[str(p)] = {"vao": f"{dt.date.today()}", "slot_cu": None, "vi": "0 follow"}
        if moi and that: so_an_toan.ghi(SO, so)
    if them:
        moi = ung_vien(c, vw); print(f"Chờ sóng: {len(moi)} nick vào sổ: {moi}")
        for p in moi: so[str(p)] = {"vao": f"{dt.date.today()}", "slot_cu": None}
        if that: so_an_toan.ghi(SO, so)
    lich = {p: json.loads(t or "[]") for p, t in c.execute("select profile_id, time_slots from profile_schedules where enabled=1")}
    giam, tra = viec(so, lich, vw); hs = xep_gio.he_so_gio()[0]
    print(f"Chờ sóng: sổ {len(so)} nick, sẽ giảm {len(giam)}, trả lại {len(tra)}")
    if not that: print("THỬ — thêm --that để làm thật"); return
    ok_g = hoan = 0
    for p in giam:
        # doc lai ngay truoc khi ghi: phien khac co the vua doi / tat lich nick nay
        r = c.execute("select enabled, time_slots from profile_schedules where profile_id=?", (p,)).fetchone(); co = json.loads(r[1] or "[]") if r else []
        if not r or not r[0] or len(co) < 2: continue
        if ss.sat_gio_dang(co, 15) or khoa_viec.ai_giu(nick=[p]): hoan += 1; continue
        giu = max(co, key=lambda s: dtb.diem_slot(s, hs)); ok, db = dtb.luu_slot(p, [giu])
        if not ok: dtb.ghi(f"#{p}: LỖI chờ sóng, DB = {db}"); continue
        so[str(p)].update(slot_cu=co, slot_giu=giu, giam_luc=time.time()); so_an_toan.ghi(SO, so); ok_g += 1
        dtb.ghi(f"#{p}: CHỜ SÓNG {len(co)}→1 bài/ngày, giữ {giu}")
    for p in tra:
        cu = so[str(p)].get("slot_cu"); co = lich[p]
        if cu and len(co) < len(cu):
            if ss.sat_gio_dang(co, 15) or khoa_viec.ai_giu(nick=[p]): hoan += 1; continue
            ok, db = dtb.luu_slot(p, cu)
            if not ok: dtb.ghi(f"#{p}: LỖI trả khung chờ sóng, DB = {db}"); continue
        so.pop(str(p)); so_an_toan.ghi(SO, so); dtb.ghi(f"#{p}: BẬT LÊN (có bài ≥{MOC} view), trả khung {cu or co}")
    print(f"XONG chờ sóng: giảm {ok_g}/{len(giam)}, hoãn {hoan} (sát giờ đăng / phiên khác giữ, lượt sau làm)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    main()
