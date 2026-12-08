"""QUET SHADOWBAN + CHUYEN SANG FOLDER "Acc tắt lịch" (07/12, nguoi dung: "quet chuyen het shadowban sang acc tat lich").

    py -X utf8 -u scripts/quet_shadow.py quet     # CHI DOC: do lai moi nick da dang trong "Acc đang nuôi" (bat + tat lich) roi phan loai
    py -X utf8 -u scripts/quet_shadow.py loc      # chi phan loai lai tu lan quet hom nay
    py -X utf8 -u scripts/quet_shadow.py chuyen   # THU; them --that: tat lich + chuyen folder cac nick da loc

Shadowban (nguong giong soi_0view.py, chi video cong khai, chua xoa, sau ngay gan kenh):
  CO     = >= 2 video du 6 gio tuoi, >= 80% bi co shadow
  0 VIEW = >= 3 video du 48 gio tuoi, >= 80% co < 5 view
BO QUA nick co bai dau thanh cong chua du 48 gio (08/12): co 48h dau thuong tu het.
Gap loi proxy -> dung, cho 15 phut chay lai "quet" (tu doc tiep).
"""
import sys, os, json, time, shutil, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app, do_luot_xem as dlx, soi_0view as s0, nick_chet as nc, soi_studio as ss
from mcp import call

DDMM = dt.datetime.now().strftime("%d%m")
OUT = os.path.join(DA, "data", "quet_shadow"); os.makedirs(OUT, exist_ok=True)
TEP = os.path.join(OUT, f"quet_{DDMM}.jsonl")
KQ = os.path.join(OUT, f"ket_qua_{DDMM}.json")


def folder(c, ten):
    return c.execute("select id from folders where name=?", (ten,)).fetchone()[0]


def ds_nick():
    c = db_app.ket_noi()
    bo = ss.acc_da_ban(c) | ss.acc_beta(c)
    return [r[0] for r in c.execute("""select id from profiles where folder_id=? and deleted_at is null
        and id in (select profile_id from post_history where result='success') order by id""", (folder(c, "Acc đang nuôi"),)) if r[0] not in bo]


def loc():
    tu, nay, cuoi = s0.ngay_gan(), time.time(), {}
    for d in open(TEP, encoding="utf-8"):
        x = json.loads(d)
        if x["pid"] not in cuoi or x.get("ok"): cuoi[x["pid"]] = x
    c = db_app.ket_noi()
    bat = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")}
    # 08/12 (nguoi dung duyet, bao cao data/nghien_cuu/chong_shadow_bai_dau_0812.md): nick moi bi co trong 48h dau ke tu
    # bai dau da so tu het (~36h) → bai dau thanh cong chua du 48h thi BO QUA, khong tinh shadowban, khong chuyen folder.
    moc48 = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%S")
    bai_dau = dict(c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id"))
    ds, khong_doc, moi_48h = [], [], []
    for pid in ds_nick():
        if (bai_dau.get(pid) or "") > moc48: moi_48h.append(pid); continue
        x = cuoi.get(pid)
        if not x or not x.get("ok"): khong_doc.append(pid); continue
        v = [a for a in x["video"] if not a.get("isPrivate") and not a.get("isDelete") and (a.get("createTime") or 0) >= tu.get(pid, 0)]
        v6 = [a for a in v if nay - (a.get("createTime") or 0) >= 6 * 3600]
        v48 = [a for a in v if nay - (a.get("createTime") or 0) >= 48 * 3600 and a.get("play") is not None]
        co = sum(1 for a in v6 if a.get("shadow") == "yes"); khong = sum(1 for a in v48 if a["play"] < 5)
        ly = []
        if len(v6) >= 2 and co / len(v6) >= 0.8: ly.append(f"cờ {co}/{len(v6)}")
        if len(v48) >= 3 and khong / len(v48) >= 0.8: ly.append(f"0 view {khong}/{len(v48)}")
        if ly: ds.append({"pid": pid, "ly_do": ", ".join(ly), "dang_bat": pid in bat, "view_max": max([a.get("play") or 0 for a in v] or [0])})
    json.dump({"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "shadow": ds, "khong_doc_duoc": khong_doc, "bo_qua_bai_dau_duoi_48h": moi_48h}, open(KQ, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"Quét {len(cuoi)} nick. SHADOWBAN: {len(ds)} (đang bật lịch {sum(d['dang_bat'] for d in ds)}). Không đọc được: {len(khong_doc)} {khong_doc}")
    print(f"Bỏ qua {len(moi_48h)} nick bài đầu chưa đủ 48 giờ (cờ lúc đầu thường tự hết): {moi_48h[:20]}")
    for d in ds: print(f"  #{d['pid']}: {d['ly_do']}; view cao nhất {d['view_max']}; lịch {'BẬT' if d['dang_bat'] else 'tắt'}")


def chuyen(that):
    kq = json.load(open(KQ, encoding="utf-8"))
    c = db_app.ket_noi()
    nuoi, dich = folder(c, "Acc đang nuôi"), folder(c, "Acc tắt lịch")
    bo = ss.acc_da_ban(c) | ss.acc_beta(c)
    doc = lambda p, md: json.load(open(p, encoding="utf-8")) if os.path.exists(p) else md
    tt_chet, tt_0view = doc(nc.TT, {}), doc(s0.TT, {})
    if that:
        luu = os.path.join(DA, "data", f"sao_luu_{DDMM}_shadow"); os.makedirs(luu, exist_ok=True)
        for p, ten in ((nc.TT, "nick_chet.json"), (s0.TT, "0view.json")):
            if os.path.exists(p): shutil.copy(p, os.path.join(luu, f"{ten}.{dt.datetime.now():%H%M%S}"))
    sang, hoan, loi = [], [], []
    tru = {int(x) for x in sys.argv[sys.argv.index("--bo") + 1].split(",")} if "--bo" in sys.argv else set()
    for d in kq["shadow"]:
        pid = d["pid"]
        if pid in tru: continue
        r = db_app.ket_noi().execute("""select p.folder_id, s.enabled from profiles p left join profile_schedules s on s.profile_id=p.id
                                        where p.id=? and p.deleted_at is null""", (pid,)).fetchone()
        if not r or r[0] != nuoi or pid in bo: continue
        if not that: sang.append(pid); continue
        if r[1]:
            ok, cfg = nc.tat_lich(pid)
            if ok == "hoan": hoan.append(pid); continue
            if ok != "ok": loi.append((pid, ok)); continue
            tt_chet[str(pid)] = {"pid": pid, "cau_hinh_cu": {k: cfg[k] for k in nc.NHAN if k in cfg}, "tat_luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}"}
        tt_chet.setdefault(str(pid), {"pid": pid, "tat_luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}"}).update({"ly_do": f"shadowban: {d['ly_do']}", "da_xu_ly": True})
        tt_0view.pop(str(pid), None)   # khong cho soi_0view tu bat lai
        json.dump(tt_chet, open(nc.TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(tt_0view, open(s0.TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sang.append(pid)
    if that and sang:
        print(call("profiles_move_folder", {"profiles": sang, "folderId": dich}))
        c = db_app.ket_noi()
        dau = ",".join(map(str, sang))
        n = c.execute(f"""select count(*) from profiles p left join profile_schedules s on s.profile_id=p.id
                          where p.id in ({dau}) and p.folder_id={dich} and coalesce(s.enabled,0)=0""").fetchone()[0]
        print(f"Kiểm DB: {n}/{len(sang)} nick đã ở 'Acc tắt lịch' và tắt lịch")
    print(f"{'ĐÃ CHUYỂN' if that else 'THỬ — sẽ chuyển'} {len(sang)}: {sang}\nHoãn (sát giờ đăng): {hoan}\nLỗi: {loi}")


if __name__ == "__main__":
    viec = sys.argv[1]
    if viec == "quet":
        dlx.TEP = TEP
        if not dlx.do(ds_nick()): sys.exit(2)
        loc()
    elif viec == "loc": loc()
    elif viec == "chuyen": chuyen("--that" in sys.argv)
