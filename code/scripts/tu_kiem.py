"""TU KIEM — "so lieu / viec da lam da CHUAN chua, cho nao NGHI LOI" (05/12, nguoi dung: "phien lam viec nen biet thong bao
cac thu da chuan chua va nghi loi"). CHI DOC (DB mode=ro, file data/, log app). Khong sua gi.

Vi sao co: 04–05/12 cac phien tu dong ket luan sai vi KHONG kiem lai — goi canh bao proxy YT la "bao gia" (dem do 124 bai loi),
de xuat doi kenh 10 nick da chet, 13/40 doi ho so hong khong ai lam lai, so thi nghiem khi moi nhom 3–4 nick.
Giai phap: may tu kiem bang so lieu, moi phien CHAY TRUOC khi bao cao va CHEP ket qua vao bao cao (muc "Tự kiểm").

    py -X utf8 scripts/tu_kiem.py          # in bang + ghi data/tu_kiem/tu_kiem.json (web doc file nay)
    py -X utf8 scripts/tu_kiem.py --gon    # chi in dong NGHI/LOI (de chep vao bao cao)

Moi muc: trang_thai "ok" (da chuan) | "nghi" (nghi loi, can xem) | "loi" (sai ro, phai xu ly), kem chi tiet + viec nen lam.
Cong_ty.py goi moi gio (web tab Tong quan: o "Tự kiểm").
"""
import collections, csv, glob, json, os, re, sqlite3, sys, datetime as dt
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
sys.stdout.reconfigure(encoding="utf-8")
import db_app

OUT = os.path.join(DA, "data", "tu_kiem"); os.makedirs(OUT, exist_ok=True)
BAY = dt.datetime.now().astimezone()
APP_LOG = os.path.expandvars(r"%APPDATA%\TiktokManager\logs\app.log")
ket = []


def muc(nhom, ten, trang_thai, chi_tiet, nen_lam=""):
    ket.append({"nhom": nhom, "ten": ten, "trang_thai": trang_thai, "chi_tiet": chi_tiet, "nen_lam": nen_lam})


def jl(f):
    out = []
    try:
        for l in open(f, encoding="utf-8"):
            try: out.append(json.loads(l))
            except ValueError: pass
    except OSError: pass
    return out


def moi_nhat(mau):
    fs = sorted(glob.glob(os.path.join(DA, mau)), key=os.path.getmtime)
    return fs[-1] if fs else None


def utc(h):
    return (BAY - dt.timedelta(hours=h)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")


c = db_app.ket_noi()
from tinh_hinh_dang_bai import acc_da_ban
ban = acc_da_ban(c)
pf = {}
for p, fo, ta, ck in c.execute("select id, folder_id, tiktok_account, cookie from profiles where deleted_at is null"):
    try: u = json.loads(ta)["user"]["uniqueId"]
    except Exception: u = ""
    pf[p] = {"folder": fo, "u": u, "acc": bool(ck) or bool(u)}
bat = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")} - ban
tat_ban = {p for p, x in pf.items() if x["folder"] in (3, 4)} | ban

# ===== 1. QUET: phu du chua, co cu khong
f = moi_nhat("data/sheet_tt_us/quet_[0-9]*.jsonl")  # 08/12: bo quet_lai_* (quet le vai nick) khoi chon file chinh
if f:
    rows = jl(f); doc = {d["pid"] for d in rows if d.get("fl") is not None}
    for f2 in glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_lai_*.jsonl")):  # cong them nick quet lai sau file chinh
        if os.path.getmtime(f2) >= os.path.getmtime(f): doc |= {d["pid"] for d in jl(f2) if d.get("fl") is not None}
    tuoi = (BAY.timestamp() - os.path.getmtime(f)) / 3600
    co_acc = {p for p, x in pf.items() if x["acc"]} - tat_ban
    thieu = sorted((bat & co_acc) - doc)
    tt = "ok" if not thieu and tuoi < 30 else ("nghi" if len(thieu) <= 10 and tuoi < 30 else "loi")
    muc("Quét", "Follower", tt, f"{len(doc & co_acc)}/{len(co_acc)} nick có acc (file {os.path.basename(f)}, {tuoi:.0f} giờ trước)"
        + (f"; nick bật lịch không đọc được: {thieu[:10]}" if thieu else ""),
        "" if tt == "ok" else ("Quét lại nick thiếu / xem acc còn sống không" if thieu else "File quét cũ > 30 giờ: kiểm task quét sáng"))
f = moi_nhat("data/luot_xem/[0-9]*.jsonl")
if f:
    ok = {d["pid"] for d in jl(f) if d.get("ok") is True and isinstance(d.get("video"),list) and "pid" in d}
    # 08/12: nick chua co bai dang nao truoc luc do (lo vua bat) thi chua the do → khong tinh thieu
    luc_do = dt.datetime.fromtimestamp(os.path.getmtime(f)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    co_bai = {p for (p,) in c.execute("select distinct profile_id from post_history where result='success' and posted_at < ?", (luc_do,))}
    thieu = sorted((bat & co_bai) - ok)
    tuoi = max(0, (dt.datetime.now().timestamp() - os.path.getmtime(f)) / 3600)
    dang_do = (0 <= tuoi < 90/3600 and os.path.basename(f) == BAY.strftime("%d%m.jsonl")
               and not os.path.exists(os.path.join(DA, "data", "luot_xem", BAY.strftime("diem_%d%m.json"))))
    tt = "nghi" if dang_do else ("ok" if len(thieu) <= 5 and tuoi < 30 else ("nghi" if len(thieu) <= 30 else "loi"))
    muc("Quét", "Lượt xem", tt, f"đo được {len(bat & ok)}/{len(bat)} nick bật lịch ({tuoi:.0f} giờ trước)"
        + (f"; còn {len(thieu)}: {thieu[:10]}" if thieu else ""),
        "Lượt đo vừa ghi thêm dữ liệu, chờ kết thúc rồi kiểm lại" if dang_do else ("" if tt == "ok" else "Chạy lại do_luot_xem cho nick thiếu"))

# ===== 2. DANG BAI + CANH BAO: canh bao co hau qua that khong
o3 = l3 = 0
for p,kq in c.execute("select profile_id,result from post_history where posted_at >= ?", (utc(3),)):
    if p in ban or kq not in ("success","failed"): continue
    if kq == "success": o3 += 1
    else: l3 += 1
tl3 = 100 * l3 / max(1, o3 + l3)
muc("Đăng bài", "3 giờ gần nhất", "ok" if tl3 < 8 else ("nghi" if tl3 < 20 else "loi"), f"{o3} OK / {l3} lỗi ({tl3:.0f}%)",
    "" if tl3 < 8 else "Xem nhóm lỗi trong post_history 3 giờ qua")
cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
ds = [x for x in (cf.get("ytextract_proxy_list") or "").splitlines() if x.strip()]
# 08/12: danh sach 'chet' cua app co the con proxy CU (da thay list) → chi dem proxy dang co trong list
try: chet = len({x.strip().split("@")[-1] for x in ds} & {str(x) for x in json.loads(cf.get("ytextract_proxy_dead") or "[]")})
except ValueError: chet = 0
ip_may = 0
try:
    with open(APP_LOG, "rb") as fh:
        fh.seek(max(0, os.path.getsize(APP_LOG) - 400_000))
        doan = fh.read().decode("utf-8", "replace")
    # 12/12: dem trong ca doan log cuoi (~400KB = vai gio gan day). Ban 08/12 chi dem SAU dong "Trích qua proxy" cuoi
    # nhung dong do chi la LAN THU (khong phai thanh cong) → luon ra 0, che mat 97 lan dung IP may o M2 ngay 12/12.
    ip_may = doan.count("tạm dùng IP máy")
    yt_chan = doan.count("not a bot")
except OSError: yt_chan = 0
if cf.get("ytextract_proxy_enabled") == "1" and ds:
    n_ip = len({x.strip().split("@")[-1].rsplit(":", 1)[0] for x in ds})
    tt = "loi" if ip_may >= 3 else ("ok" if chet * 100 < len(ds) * 30 and not ip_may else "nghi")
    muc("Đăng bài", "Proxy YouTube", tt, f"app ghi {chet}/{len(ds)} chết ({n_ip} IP khác nhau); log app gần đây "
        f"{ip_may} lần 'tạm dùng IP máy', {yt_chan} lần YouTube chặn proxy ('not a bot')",
        "" if tt == "ok" else ("Proxy bị YouTube chặn (bấm 'Kiểm tra' không chữa được) → cần thêm proxy khác dải IP"
                               if yt_chan >= 10 else "App đang tải bằng IP máy → YouTube sẽ chặn. canh_app tự bấm 'Kiểm tra'; không được, mở trang Proxy YouTube bấm 'Kiểm tra'"))

# ===== 2b. LICH: bai hoc lap lai bien thanh kiem tra (05/12)
# - nap68/schedule_import_channel lat content_type → video dai lot vao nick khong chia phan (bai hoc 30/11, 01/12, 02/12)
lot = [p for (p,) in c.execute("select distinct s.profile_id from profile_schedules s join channel_videos v on v.profile_id = s.profile_id "
                                "and v.status = 'pending' and v.video_type = 'video' where s.enabled = 1 and s.split_enabled = 0") if p not in ban]
muc("Lịch", "Video dài lọt vào nick không chia phần", "ok" if not lot else "loi", f"{len(lot)} nick" + (f": {lot[:12]}" if lot else ""),
    "" if not lot else "Xoá video dài khỏi hàng chờ / ép contentType='short' (bẫy nap68)")
het = [(p, n) for p, n in c.execute("select s.profile_id, (select count(*) from channel_videos v where v.profile_id = s.profile_id and v.status = 'pending' and (v.source = 'youtube' or s.video_source = 'local')) "
                                     "from profile_schedules s where s.enabled = 1") if n < 10 and p not in ban]
muc("Lịch", "Nick sắp hết video chờ (<10)", "ok" if not het else "nghi", f"{len(het)} nick" + (f": {[f'#{p}={n}' for p, n in het[:12]]}" if het else ""),
    "" if not het else "Đổi/thêm kênh nguồn trước khi hết (kho kênh đã duyệt)")

# - 26/12: nick da dang nhap + gan kenh ma lich tat, chua len bai nao (truoc day 54 nick nam im 2 tuan khong ai biet)
try:
    import nick_nam_im
    ni = nick_nam_im.dem_web()
    muc("Nick mới", "Đã đăng nhập mà chưa đăng bài nào", "ok" if not ni["so"] else "nghi", f"{ni['so']} nick lịch đang tắt" + (": " + ", ".join(f"{n} {v}" for v, n in ni["vi"]) if ni["so"] else ""),
        "" if not ni["so"] else "Máy tự thử lại mỗi lượt nhập nick; nick cũ và việc đổi kênh cần người dùng cho phép (nick_nam_im.py)")
except Exception as ex: muc("Nick mới", "Đã đăng nhập mà chưa đăng bài nào", "nghi", f"không đếm được: {type(ex).__name__}")

# ===== 2c. NICK GIAM BAI LAU VAN CHUA SACH → ung vien doi kenh (05/12, y tuong tu may doc lap: nghi/giam roi van bi → doi kenh)
# dieu_tiet_bai tu tra 2 bai khi da giam >= 7 ngay VA sach (>= 3 video moi, 0 co bop, khong 141). Con nam trong trang thai sau
# >= 10 ngay = chua sach → nen doi kenh (scripts/doi_kenh_1nick.py, PHAI hoi nguoi dung). Ghi danh sach cho Phong Ky thuat.
try:
    dtt = json.load(open(os.path.join(DA, "data", "dieu_tiet", "trang_thai.json"), encoding="utf-8"))
    # 21/12: nick vua doi kenh < 10 ngay thi chua phai "chua sach" → khong bao lai (14 nick doi 19–20/12 van bi bao moi ngay)
    with open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8") as f:
        moi_doi = {e.get("profile_id") for e in json.load(f).get("phan_cong", [])
                   if str(e.get("ngay_gan") or "")[:10] > (BAY - dt.timedelta(days=10)).strftime("%Y-%m-%d")}
    lau = sorted(((int(p), round((BAY.timestamp() - v["giam_luc"]) / 86400), v.get("ly_do", "")) for p, v in dtt.items()
                  if v.get("giam_luc") and int(p) in bat and int(p) not in moi_doi and (BAY.timestamp() - v["giam_luc"]) / 86400 >= 10), key=lambda x: -x[1])
    json.dump({"luc": BAY.strftime("%Y-%m-%d %H:%M"), "cach_doi": "py -X utf8 scripts/doi_kenh_1nick.py <pid> (THU) → nguoi dung duyet → --that",
               "nick": [{"pid": p, "ngay_giam": n, "ly_do": l} for p, n, l in lau]},
              open(os.path.join(DA, "data", "dieu_tiet", "ung_vien_doi_kenh.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    muc("Lịch", "Nick giảm 1 bài ≥10 ngày vẫn chưa sạch", "ok" if not lau else "nghi",
        f"{len(lau)} nick" + (f": {[f'#{p}({n}n)' for p, n, _ in lau[:12]]}" if lau else ""),
        "" if not lau else "Ứng viên đổi kênh (data/dieu_tiet/ung_vien_doi_kenh.json) — Phòng Kỹ thuật xem, đề xuất người dùng duyệt, đổi bằng doi_kenh_1nick.py")
except (OSError, ValueError, KeyError) as ex:
    muc("Lịch", "Nick giảm bài lâu", "nghi", f"không đọc được data/dieu_tiet/trang_thai.json: {ex}")


def _cat(t, n):
    """06/12: cat o ranh gioi tu + '…' (truoc cat giua chu: 'khô ×1')."""
    t = str(t or "").strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(" ,:(") + "…"

# ===== 3. VIEC DEM: ket qua da doi chieu + phan hong da co huong xu ly chua
f = moi_nhat("data/doi_ho_so_*.ket_qua.jsonl")
if f:
    rows = jl(f)
    cuoi = {}
    for d in rows: cuoi[d["profile_id"]] = d  # 08/12: nick lam lai thanh cong sau do → tinh lan cuoi
    rows = list(cuoi.values()); hong = [d for d in rows if not d.get("ok")]
    # 14/12: "Da bam Save nhung TikTok chua nhan" thuong OAN (1212+1312 bao 0/40, quet sang thay 39/40 khop)
    # → doi chieu voi lan quet follower moi nhat (ten + bio cong khai); khop thi tinh OK
    try:
        fq = moi_nhat("data/sheet_tt_us/quet_*.jsonl"); ftsv = f.replace(".ket_qua.jsonl", ".tsv")
        if fq and os.path.getmtime(fq) > os.path.getmtime(f) and os.path.exists(ftsv):
            q = {d["pid"]: d for d in jl(fq)}
            muon = {int(r["Profile"]): r for r in csv.DictReader(open(ftsv, encoding="utf-8"), delimiter="\t")}
            def _khop(d):
                r, x = muon.get(d["profile_id"]), q.get(d["profile_id"], {})
                return bool(r) and x.get("nick") == r["Tên"] and (x.get("sig") or "").strip() == r["Bio"].strip()
            hong = [d for d in hong if not ("Đã bấm Save" in d.get("chu", "") and _khop(d))]
    except Exception:
        pass
    con_hong = [d["profile_id"] for d in hong if d["profile_id"] in pf and d["profile_id"] not in tat_ban]
    # da duoc lam lai thanh cong o file sau? → @ hien tai trong DB khac @ cu
    ly = collections.Counter(("@ đã có người dùng" if "isn" in d.get("chu", "") else _cat(d.get("chu", ""), 60)) for d in hong)
    tt = "ok" if not con_hong else "nghi"
    muc("Việc đêm", f"Đổi hồ sơ ({os.path.basename(f)[10:14]})", tt, f"{len(rows) - len(hong)}/{len(rows)} OK"
        + (f"; hỏng {len(hong)}: " + ", ".join(f"{k} ×{v}" for k, v in ly.most_common(3)) + f" — nick {con_hong[:13]}" if hong else ""),
        "" if tt == "ok" else "Đưa nick hỏng vào lượt đổi hồ sơ tối nay (doi_ho_so tự thử biến thể @ từ 05/12)")
for f in sorted(glob.glob(os.path.join(DA, "data", "*_tt.json")), key=os.path.getmtime)[-3:]:
    if (BAY.timestamp() - os.path.getmtime(f)) > 3 * 86400: continue
    try: tt_ = json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): continue
    xong = [k for k, v in tt_.items() if isinstance(v, dict) and v.get("xong")]
    # 09/12: nick doi kenh xong (luu ok) ma lich DA BAT trong DB, hoac dang trong hen_bat_lich (nick moi cho 2 ngay) → khong tinh loi
    # (co "xong" chi dat khi chinh script bat lich; truoc day bao nham 43/48 "chua xong" trong khi 42 da bat, 6 dang cho hen)
    try: _hen = json.dumps(json.load(open(os.path.join(DA, "data", "hen_bat_lich.json"), encoding="utf-8")))
    except (OSError, ValueError): _hen = ""
    _bat = {str(r[0]) for r in c.execute("select profile_id from profile_schedules where enabled=1")}
    def _xong_that(k, v): return v.get("luu") == "ok" and not v.get("loi") and (k in _bat or re.search(r"(?<!\d)%s(?!\d)" % re.escape(k), _hen))
    loi = [k for k, v in tt_.items() if isinstance(v, dict) and not v.get("xong") and (v.get("loi") or v.get("canh")) and not _xong_that(k, v)]
    muc("Việc đêm", os.path.basename(f).replace("_tt.json", ""), "ok" if not loi else "nghi",
        f"{len(xong)} xong" + (f", {len(loi)} chưa xong/lỗi: {loi[:10]}" if loi else ""), "" if not loi else "Xem lý do trong file _tt.json, làm lại hoặc báo người dùng")

# ===== 4. DE XUAT CHO DUYET: co nhac nick da chet / tat / ban khong
try: cho = json.load(open(os.path.join(DA, "data", "cho_duyet.json"), encoding="utf-8"))
except (OSError, ValueError): cho = {}
for k, v in cho.items():
    chu = json.dumps(v, ensure_ascii=False)
    ids = {int(x) for x in re.findall(r"#(\d{1,4})\b", chu)}
    sai = sorted(i for i in ids if i in tat_ban or i not in pf)
    if isinstance(v, dict) and v.get("loai") == "theo_doi": continue   # 23/12: AI tu theo doi (vd nick tat lich cho mo lai) khong phai de xuat gui nguoi dung → khong bao do
    if k in ("nick_chet",) or k.startswith("bao_shop"): continue   # muc nay noi ve nick chet la dung (09/12: bao shop bao hanh nick chet cung vay)
    if sai:
        muc("Đề xuất", k, "loi", f"nhắc {len(sai)} nick đã tắt lịch/bán/xoá: {sai[:12]}", "Viết lại đề xuất, bỏ các nick này")
    tu = v.get("tu_ngay")
    if tu:
        try:
            ngay = (BAY.date() - dt.date.fromisoformat(tu)).days
            if ngay > 3 and not v.get("da_duyet"): muc("Đề xuất", k, "nghi", f"chờ {ngay} ngày chưa quyết", "Nhắc 1 lần kèm phương án mặc định")
        except ValueError: pass

# ===== 5. THI NGHIEM: du mau chua (so theo LO ngay)
try: ab = json.load(open(os.path.join(DA, "data", "ab_nuoi.json"), encoding="utf-8"))
except (OSError, ValueError): ab = None
if ab:
    dang = {p for (p,) in c.execute("select distinct profile_id from post_history where result='success'")}
    a = sum(1 for p in ab["nhom"]["A"] if int(p) in dang); b = sum(1 for p in ab["nhom"]["B"] if int(p) in dang)
    tt = "ok" if min(a, b) >= 15 else "nghi"
    muc("Thí nghiệm", "A/B nuôi", tt, f"nick đã đăng: A {a}/{len(ab['nhom']['A'])}, B {b}/{len(ab['nhom']['B'])} — so theo lô ngày (ab_nuoi_sanh.py)",
        "" if tt == "ok" else "Kết quả chỉ là SƠ BỘ/chưa đủ; báo số theo lô, không đổi quy trình")
f = os.path.join(DA, "data", "thi_nghiem_kenh_nho.json")
if os.path.exists(f):
    try:
        tn = json.load(open(f, encoding="utf-8")); ns = tn.get("nick") or []
        ids = [x if isinstance(x, int) else (x.get("pid") or x.get("profile_id")) for x in (ns if isinstance(ns, list) else ns.keys())]
        ids = [int(i) for i in ids if i]
        dang = {p for (p,) in c.execute("select distinct profile_id from post_history where result='success'")}
        n = sum(1 for i in ids if i in dang)
        # 06/12: nick con dang CHO HEN BAT (data/hen_bat_lich.json, chua toi gio) thi chua dang la dung, khong bao nghi
        hen = {}
        try:
            for h_ in json.load(open(os.path.join(DA, "data", "hen_bat_lich.json"), encoding="utf-8")):
                if not h_.get("xong"):
                    for p_ in h_.get("pids", []): hen[int(p_)] = h_.get("bat_tu", "")
        except (OSError, ValueError): pass
        bay = dt.datetime.now().isoformat(timespec="minutes")
        cho_hen = [i for i in ids if i not in dang and hen.get(i, "") > bay]
        qua_hen = [i for i in ids if i not in dang and i in hen and hen[i] <= bay]
        tt_ = "ok" if n >= 24 or (len(cho_hen) + n >= 24 and not qua_hen) else "nghi"
        muc("Thí nghiệm", "Kênh nhỏ vs lớn", tt_, f"{n}/{len(ids)} nick đã đăng bài"
            + (f", {len(cho_hen)} nick chờ hẹn bật lúc {min(hen[i] for i in cho_hen)[11:16]} {min(hen[i] for i in cho_hen)[8:10]}/{min(hen[i] for i in cho_hen)[5:7]}" if cho_hen else "")
            + (f", {len(qua_hen)} nick QUÁ giờ hẹn mà chưa đăng" if qua_hen else "") + f"; so {tn.get('so_ket_qua', '?')}",
            "" if tt_ == "ok" else "Chưa đủ nick đăng — kiểm lịch hẹn bật đã chạy chưa")
    except (OSError, ValueError, TypeError): muc("Thí nghiệm", "Kênh nhỏ vs lớn", "nghi", "không đọc được data/thi_nghiem_kenh_nho.json")

# Thi nghiem hashtag x tran 75s (05/12): app co THAT SU gan hashtag vao caption / cat ~75s khong (doc lan do view moi nhat)
f = os.path.join(DA, "data", "thi_nghiem_hashtag_tran75.json")
f_lx = moi_nhat("data/luot_xem/[0-9]*.jsonl")
if os.path.exists(f) and f_lx and '"trang_thai": "da_chot' not in open(f, encoding="utf-8").read():   # 15/12: chot roi thi thoi kiem
    try:
        tn = json.load(open(f, encoding="utf-8")); bd = dt.datetime.fromisoformat(tn["bat_dau"]).timestamp()
        nk = {x["pid"]: x for x in tn["nick"]}
        ht_ok = ht_sai = t_ok = t_sai = 0
        for d in jl(f_lx):
            x = nk.get(d.get("pid"))
            if not x: continue
            for v in d.get("video") or []:
                if (v.get("createTime") or 0) < bd: continue
                desc = (v.get("desc") or "").lower()
                if x["hashtag"] == "co":
                    if x["hashtags_chu"].split()[0].lower() in desc: ht_ok += 1
                    else: ht_sai += 1
                if x["tran"] == "75s":
                    if (v.get("duration") or 0) / 1000 <= 95: t_ok += 1
                    else: t_sai += 1
        if ht_ok + ht_sai + t_ok + t_sai == 0:
            muc("Thí nghiệm", "Hashtag × trần 75s: app áp đúng chưa", "nghi", "chưa có bài nào sau lúc áp dụng để kiểm (lô 6t0 bật 06/12 18:11)", "Chờ bài đầu")
        else:
            tt = "ok" if ht_sai <= 0.05 * (ht_ok + ht_sai) and t_sai <= 0.05 * (t_ok + t_sai) else "loi"   # 13/12: le 1-2 bai khong tinh la app sai
            muc("Thí nghiệm", "Hashtag × trần 75s: app áp đúng chưa", tt,
                f"hashtag vào caption {ht_ok}/{ht_ok + ht_sai} bài; khúc ≤95s {t_ok}/{t_ok + t_sai} bài (nhóm 75s)",
                "" if tt == "ok" else "App không áp ô Hashtag/chia phần như mong đợi — xem lại cấu hình, báo người dùng")
    except (OSError, ValueError, KeyError) as ex:
        muc("Thí nghiệm", "Hashtag × trần 75s", "nghi", f"không đọc được file thí nghiệm: {ex}")

# ===== 6. BAO CAO PHIEN: file bao cao co du khong
hq_d = BAY.date() - dt.timedelta(days=1); hq = hq_d.strftime("%d%m")
# 12/12: lay danh sach tu tac_vu_ai.json (truoc ghi cung 3 viec → van bao thieu Phong Noi dung da GOP vao Phong Nghien cuu
# tu 11/12, ca 2 may bao do sai). Chi viec hang ngay, khong tam_dung; 'mot' chi o may phu trach; 'dien_thoai' chi may cam dien thoai.
try: _ds_ai = json.load(open(os.path.join(DA, "tac_vu_ai", "tac_vu_ai.json"), encoding="utf-8"))["ds"]
except (OSError, ValueError, KeyError): _ds_ai = []
for t in _ds_ai:
    tep, cron = t.get("tep_ket_qua"), (t.get("cron") or "").split()
    if not tep or t.get("tam_dung") or len(cron) != 5 or cron[2:] != ["*", "*", "*"]: continue
    if t.get("may") == "dien_thoai" and not os.path.isdir(r"C:\code\phone_tiktok"): continue
    if t.get("may") == "mot":
        try:
            import cum
            if cum.ai_phu_trach(t.get("viec", "")) != cum.may_nay()["ma_may"]: continue
        except Exception: continue
    mau = tep.replace("{ddmm}", hq).replace("{iso}", hq_d.isoformat() + "*")
    co = glob.glob(os.path.join(DA, mau))
    ten = re.sub(r"^【[^】]*】", "", t.get("title") or t["taskId"]).split("—")[0].strip()
    muc("Phiên tự động", f"{ten} hôm qua", "ok" if co else "loi", "có file" if co else f"thiếu {mau}", "" if co else "Kiểm task có chạy không (Lịch tự động)")

c.close()
dem = collections.Counter(x["trang_thai"] for x in ket)
kq = {"luc": BAY.strftime("%Y-%m-%d %H:%M"), "dem": dict(dem), "muc": ket}
json.dump(kq, open(os.path.join(OUT, "tu_kiem.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ky = {"ok": "✅", "nghi": "🟡", "loi": "🔴"}
print(f"TỰ KIỂM {kq['luc']}: ✅ {dem['ok']} chuẩn · 🟡 {dem['nghi']} nghi · 🔴 {dem['loi']} lỗi")
for x in ket:
    if "--gon" in sys.argv and x["trang_thai"] == "ok": continue
    print(f"{ky[x['trang_thai']]} [{x['nhom']}] {x['ten']}: {x['chi_tiet']}" + (f" → {x['nen_lam']}" if x["nen_lam"] else ""))
