"""THU VIDEO NHIEU VIEW NHAT CUA KENH, BAN LON (30/12/2026, nguoi dung "duyet het").
Lan thu 23-29/12 (video_hot.py, 35 nick moi ben) qua nho: view +68% nhung khoang +5..+170%. Lan nay 100 nick thu + 100 nick giu, chi M1.
Ca hai nhom deu la nick tai_san.py dang tai san → cach tai, gio, so bai, kenh nhu nhau; CHI KHAC thu tu chon video:
  T: tai_san lay truoc cac Shorts nhieu view nhat cua CHINH kenh (nguon 30.000 toi 1 trieu view), het thi lay tiep nhu cu.  C: y nhu cu.
Tu het: qua ngay HET hoac bai nhom T bi Trung > 5% (tu 60 bai) → tai_san tu ve thu tu cu, khong phai ghi gi vao app.

    py -X utf8 scripts/video_hot_lon.py chon [--that]     # chia nhom 1 lan
    py -X utf8 scripts/video_hot_lon.py bao               # so ket qua
    py -X utf8 scripts/video_hot_lon.py dung --that       # dung tay
"""
import concurrent.futures as cf, datetime as dt, json, os, random, statistics as st, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
from tai_truoc import doc, ghi, hoi, ten_tep
MA = "video_hot_lon_3012"
TEP = os.path.join(DA, "data", f"thi_nghiem_{MA}.json"); DS = os.path.join(DA, "data", "tai_san", "video_hot_lon.json")
VIEW, SO, NGAY = (30_000, 1_000_000), 100, 10   # nick vao thu tu ngay mai (kho san cu dang het truoc), chay NGAY ngay
HAN_MO, CAN_QUOTA = "2027-01-02", 2000   # tu mo khi YouTube API con du luot; qua han thi thoi
TRUNG_TOI_DA, TRUNG_MAU = .05, 60


def dang_thu() -> dict:
    """{str(pid): [[video_id, tieu de], ...]} view giam dan cho tai_san; {} khi khong thu / da het han / da dung."""
    d = doc(DS, {})
    if not d or d.get("dung") or dt.date.today().isoformat() >= d["het"]: return {}
    return d["nick"]


def ty_le_trung():
    """(bai bi Trung, tong bai) cua nhom T, tinh tu sau VAO."""
    import web_do
    kv = web_do.kho_video(); R = [r for x in doc(TEP, {}).get("nick", []) if x["nhom"] == "T" for r in kv.get(x["pid"], []) if (r.get("ngay") or "") > x["vao"]]
    R = [r for r in R if r.get("trung") is not None]   # chi bai doc duoc co
    return sum(bool(r["trung"]) for r in R), len(R)


def dung(ly_do):
    d = doc(DS, {}); d["dung"] = f"{dt.datetime.now():%Y-%m-%d %H:%M} {ly_do}"; ghi(DS, d)


def canh():
    """tai_san goi moi luot: Trung qua nguong → tu dung va bao web."""
    if not dang_thu(): return
    a, n = ty_le_trung()
    if n < TRUNG_MAU or a <= TRUNG_TOI_DA * n: return
    dung(f"Trung {a}/{n}"); print(f"DUNG thu video hot: Trung {a}/{n}")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", MA, f"Thử đăng video nhiều view nhất: {a}/{n} bài bị Trùng, đã tự dừng và về cách chọn video cũ",
                    "Nhắn chat: chốt thử nghiệm video nhiều view nhất"], cwd=DA, timeout=120, creationflags=0x08000000, capture_output=True)


def uu_tien(p, giu, ds, thuong) -> list:
    """Hang tai cua nick nhom T: video nhieu view truoc, het thi 'thuong' (video_id, tieu de) nhu cu; khong lap ma / ten tep."""
    ra, ma, ten = [], set(), set()
    for v in [*con_dung(p, giu, ds), *thuong]:
        t = ten_tep(v[1]).casefold()
        if v[0] in ma or (v in thuong and t in ten): continue
        ma.add(v[0]); ten.add(t); ra.append((v[0], v[1]))
    return ra


def tu_mo():
    """tai_san goi moi luot: M1 chua chia nhom va YouTube API con du luot → chia (cach nhau it nhat 4 gio)."""
    hom = f"{dt.date.today()}"; moc = os.path.join(DA, "data", "tai_san", "video_hot_lon_thu.json")
    if os.path.exists(TEP) or hom > HAN_MO or doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may") != "M1" or time.time() - doc(moc, {}).get("luc", 0) < 4 * 3600: return   # hong thi 4 gio sau thu lai
    import gemini_youtube as gy
    if gy.yt_quota_con()["con"] < CAN_QUOTA: return
    ghi(moc, {"luc": time.time()}); chon(True)


def ung_vien():
    import db_app, nick_buff, soi_studio as ss, tai_truoc as tt, web_do as w
    from nhom_thu import tn_dang_chay
    from tinh_hinh_dang_bai import acc_da_ban
    from tool_profile import bao_ve_kenh
    c = db_app.ket_noi(); cam = {int(x) for x in acc_da_ban(c) | ss.acc_beta(c) | tn_dang_chay() | set(bao_ve_kenh.danh_sach())} | {int(x) for x in nick_buff.ds()} | tt.nick_bai_dai(); c.close()
    kv, fl = w.kho_video(), w.fl_theo_ngay(); fl = fl[max(fl)]; tu = (dt.date.today() - dt.timedelta(days=12)).isoformat(); ra = []
    lich = {r[0]: r for r in hoi("select s.profile_id,s.time_slots,s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id "
                                 "where s.enabled=1 and s.video_source='local' and p.deleted_at is null and f.name='Acc đang nuôi'")}
    for x in doc(os.path.join(DA, "data", "tai_san", "nick.json"), {}).get("nick", []):
        p = x["pid"]; l = lich.get(p)
        if not l or p in cam or l[2] != x["url"] or not 0 <= fl.get(p, -1) < 5000: continue
        v = [k for r in kv.get(p, []) if (r.get("ngay") or "") >= tu and (k := w._view48(r)) is not None]
        if len(v) >= 4: ra.append({"pid": p, "url": x["url"], "slot": len(json.loads(l[1])), "fl": fl[p], "view": round(st.geometric_mean([k + 1 for k in v])), "giu": x["giu"]})
    return ra


def con_dung(p, giu, ds):
    """Video nguon 30k–1tr view, chua dang / chua tai / khong thuoc phan du phong 'giu'."""
    import loc_noi_dung, tai_san as t
    bo = set(giu) | {r[0] for r in hoi("select video_id from channel_videos where profile_id=? and status<>'pending' union select video_id from post_history where profile_id=? and result='success'", (p, p))}
    bo |= set(doc(t.SO, {}).get(str(p), {})); ten = t.ten_da_co(p)
    return [v for v in ds or [] if VIEW[0] <= v[2] <= VIEW[1] and v[0] not in bo and not loc_noi_dung.cam_dang(v[1]) and ten_tep(v[1]).casefold() not in ten]


def chon(that):
    if os.path.exists(TEP): print("da chon roi"); return
    import video_hot as vh
    uv = ung_vien(); print("nick du dieu kien", len(uv))
    with cf.ThreadPoolExecutor(6) as ex: kq = list(ex.map(lambda x: vh.pho_bien(x["pid"], x["url"]), uv))
    tot = []; kho = {}
    for x, d in zip(uv, kq):
        v = con_dung(x["pid"], x.pop("giu"), d)
        if len(v) >= max(8, x["slot"] * 6): x["co"] = len(v); kho[str(x["pid"])] = [[a[0], a[1], a[2]] for a in v]; tot.append(x)
    hong = sum(d is None for d in kq); print("khong doc duoc kenh", hong, "| du video nhieu view", len(tot))
    rd = random.Random(3012); tot.sort(key=lambda x: (x["slot"], x["view"])); cap = [(a, b) for a, b in zip(tot[::2], tot[1::2]) if a["slot"] == b["slot"]]
    cap = rd.sample(cap, min(SO, len(cap))); nick = []
    if hong > .15 * len(uv) or len(cap) < 50: print(f"CHUA CHIA: chi {len(cap)} cap, {hong}/{len(uv)} kenh khong doc duoc"); return
    vao = f"{dt.date.today() + dt.timedelta(days=1)}"; het = f"{dt.date.today() + dt.timedelta(days=NGAY + 1)}"
    for i, c in enumerate(cap):
        c = list(c); rd.shuffle(c); nick += [{**x, "nhom": n, "cap": i, "vao": vao} for n, x in zip("TC", c)]
    for n in "TC":
        g = [x for x in nick if x["nhom"] == n]; print(n, len(g), "nick | bai/ngay", sum(x["slot"] for x in g), "| view truoc tv", st.median(x["view"] for x in g), "| fl tv", st.median(x["fl"] for x in g), "| video dung duoc tv", st.median(x["co"] for x in g))
    if not that: print("THU, chua ghi"); return
    ghi(TEP, {"ten": "Đăng video nhiều view nhất của kênh trước (nguồn 30.000 tới 1 triệu view) so với giữ thứ tự cũ", "bat_dau": f"{dt.date.today()}", "bat_dau_luc": dt.datetime.now().isoformat(" ", "seconds"),
              "so_ket_qua": het, "trang_thai": "dang_chay", "may": doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may"), "chinh": "view",
              "cach_so": "Chính: lượt xem sau 48 giờ, trừ mức sẵn có của từng nick (so_thi_nghiem.cong_bang). Phụ: follow, tỷ lệ Trùng (>5% tự dừng).",
              "hoan_tac": "py -X utf8 scripts/video_hot_lon.py dung --that", "nguoi_dung": "30/12 'duyệt hết bạn tự tối ưu mà làm cho tốt'", "nick": nick})
    ghi(DS, {"bat_dau": f"{dt.date.today()}", "het": het, "nick": {str(x["pid"]): kho[str(x["pid"])] for x in nick if x["nhom"] == "T"}}); print("da ghi")


def bao():
    import so_thi_nghiem as s, web_do as w
    t = next((x for x in s.doc()[0] if x["ma"] == MA), None)
    if not t: print("chua chia nhom"); return
    so = doc(os.path.join(DA, "data", "tai_san", "so_video.json"), {}); d = doc(DS, {})
    print("trang thai:", d.get("dung") or f"chay toi {d.get('het')}", "| da tai", sum(1 for p, ds in d.get("nick", {}).items() for v in ds if (so.get(p, {}).get(v[0]) or {}).get("tep")), "video nhieu view")
    print("Trung nhom T:", *ty_le_trung()); print("cong bang:", s.cong_bang(t, w, w.kho_video(), w.fl_theo_ngay()))


if __name__ == "__main__":
    a = sys.argv[1:]
    if "chon" in a: chon("--that" in a)
    elif "dung" in a:
        if "--that" in a: dung("dung tay"); print("da dung")
        else: print("THU: them --that de dung")
    else: bao()
