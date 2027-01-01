"""THAY KENH CHO NICK HET VIDEO (20/12/2026).

Truoc: buoi_sang.sua_loi_nhe nap lai kenh cu, van < 9 video thi chi GHI "⚠ kenh het video, can doi kenh" vao bao cao
→ khong ai doc (nguoi dung chi xem web) → M1 20/12 co 14 nick sap het video (#201 con 0) nam im nhieu ngay.
Nguoi dung duyet 20/12 ("duyet ca 2 ... dam bao nhung lan sau hoat dong muot"): nick lich BAT, folder chinh, hang cho
< NGUONG video, nap lai kenh cu khong du → doi_kenh_1nick CUNG CHU DE (khong tu doi chu de: nick ngon cam doi chu de 07/12).
Bo qua: acc da ban / beta / nick bao ve / thi nghiem dang chay. Nick nhom DOI CHUNG A/B doi kenh (thi_nghiem_doi_kenh_1912)
het video van phai co kenh moi → doi + ghi 'bo' khoi A/B (de C khong bi tinh sai la nick ngung dang).
25/12: truoc khi doi, doi_kenh_1nick doc thang kenh cu tren YouTube (kenh_con_video.py): con video / van ra deu / khong doc duoc → GIU KENH.
30/12 (nguoi dung gat): nick BAO VE co ten trong data/kenh_chi_dinh.json {pid: {handle, cid, chu_de, nguong, ...}} con < nguong video → doi sang DUNG kenh do.
01/01 (nguoi dung: "nhung cai nay sau tu de y ma tu quyet dinh, dung bao toi, tuong tu het video"): nick bao ve sap het video thi AI TU CHON kenh
  cung NOI DUNG THAT (khong theo nhan chu de: nhan rong, nick nha gach ti hon bi goi y kenh LEGO tieng Tay Ban Nha) roi ghi bang lenh chi-dinh.
  Nick dang tu tep tai san: dem bang tai_san.con_that, khong dem dong 'pending'.
Goi tu doi_kenh_tu_dong.py (task 10:40 + 14:40) TRUOC phan nick chet view (nick het video = khong dang duoc gi, can hon).
    py -X utf8 scripts/doi_kenh_het_video.py          # THU: in danh sach
    py -X utf8 scripts/doi_kenh_het_video.py --that
    py -X utf8 scripts/doi_kenh_het_video.py chi-dinh <pid> <@kenh> "<vi sao hop noi dung>" [--that]   # chi ghi so, may doi khi con < 5 video
Ket qua: data/doi_kenh_het_video/<ddmm>.json + dong 'theo doi' tren web (nick khong co kenh cung chu de → can them kenh kho).
"""
import datetime as dt, json, os, re, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, soi_studio as ss
from tang_bai import jl, tn_dang_chay

NGUONG = 9      # giong sua_loi_nhe: < 9 video cho = sap het (2 bai/ngay → < 5 ngay)
TOI_DA = 15     # moi luot (task 90 phut con phan nick chet view)
OUT = os.path.join(DA, "data", "doi_kenh_het_video"); os.makedirs(OUT, exist_ok=True)
CHI_DINH = os.path.join(DA, "data", "kenh_chi_dinh.json")
AB_TEP = os.path.join(DA, "data", "thi_nghiem_doi_kenh_1912.json")


def video_moi(c, p):
    """01/01 (tai_san_507): nick dang tu tep tai san con dong YouTube 'pending' cua video da tai/da dang → dem theo tieu de chua dang."""
    import tai_truoc as tt
    r = c.execute("select source, status, title from channel_videos where profile_id=? and auto=0", (p,)).fetchall()
    khoa = lambda t: tt.ten_tep(t or "").casefold()
    da = {khoa(t) for s, st, t in r if s == "local" and st == "posted"} | {khoa(t) for s, st, t in r if st == "posted"}
    return len({khoa(t) for s, st, t in r if st == "pending"} - da)


def tep_san_can(c, bo_qua):
    """Nick dang tu tep tai san (tai_san.py) con < NGUONG video that; cau SQL cua danh_sach khong thay vi dong 'pending' cu van con."""
    import tai_san
    cua = tai_san.cua_minh()
    if not cua: return []
    so = tai_san.doc(tai_san.SO, {})
    r = c.execute("""select s.profile_id, p.folder_id, s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id
                     where s.enabled=1 and p.deleted_at is null""").fetchall()
    return [(p, f, n) for p, f, u in r if p not in bo_qua and cua.get(p) == u and (n := tai_san.con_that(p, so)) < NGUONG]


def danh_sach():
    c = db_app.ket_noi()
    ban, beta = ss.acc_da_ban(c), ss.acc_beta(c)
    r = c.execute("select id from folders where name='Acc đang nuôi'").fetchone()
    nuoi = r[0] if r else None
    bv = {int(k) for k in (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    tn = tn_dang_chay()
    ds = c.execute("""select s.profile_id, p.folder_id, coalesce(sum(v.status='pending'),0)
                      from profile_schedules s join profiles p on p.id=s.profile_id
                      left join channel_videos v on v.profile_id=s.profile_id and v.auto=0 and (v.source='youtube' or s.video_source='local')
                      where s.enabled=1 and p.deleted_at is null group by 1, 2
                      having coalesce(sum(v.status='pending'),0) < ?""", (NGUONG,)).fetchall()
    ra, bo, cd = [], [], jl(CHI_DINH, {}) or {}
    # Muc co "dem_moi": nguong rieng tren so video CHUA DANG (co the > NGUONG nen khong nam trong cau SQL tren)
    rieng = {int(k): v for k, v in cd.items() if v.get("dem_moi") and not v.get("xong")}
    if rieng:
        ds = [x for x in ds if x[0] not in rieng]
        for p in rieng:
            r = c.execute("""select p.folder_id from profile_schedules s join profiles p on p.id=s.profile_id
                             where p.id=? and s.enabled=1 and p.deleted_at is null""", (p,)).fetchone()
            if r and (n := video_moi(c, p)) < rieng[p].get("nguong", 5): ds.append((p, r[0], n))
    ds += tep_san_can(c, {x[0] for x in ds} | set(rieng))
    for p, f, n in sorted(ds, key=lambda x: x[2]):
        if f != nuoi or p in ban | beta: continue
        k = cd.get(str(p))
        if k and p not in tn and not k.get("xong"):
            if n < k.get("nguong", 5): ra.append({"pid": p, "cho": n, "chi_dinh": k["handle"], "nguong": k.get("nguong", 5)})
            continue
        if p in bv | tn: bo.append({"pid": p, "cho": n, "bao_ve": p not in tn, "ly_do": "thí nghiệm/bảo vệ — không tự đổi"}); continue
        ra.append({"pid": p, "cho": n})
    return ra, bo


def nap_lai(p):
    """Thu nap them tu kenh cu (nhu sua_loi_nhe). → so video cho sau khi nap."""
    from mcp import may
    import nap_dung
    from chan_reset_video import video_chan
    import kenh_con_video
    c = db_app.ket_noi()
    try:
        chan = video_chan(c, p)
    finally:
        c.close()
    ct = db_app.ket_noi().execute("select content_type from profile_schedules where profile_id=?", (p,)).fetchone()
    ct = ct[0] if ct else "both"
    try:
        if not chan:
            may.json_tool("schedule_videos", {"profile": p, "action": "reset-errored"})
        hc = nap_dung.hang_cho(p)
        if not (ct == "both" and sum(hc.values()) > 2 and not hc.get("video")):   # giai doan uu tien short: de yen
            # Nap kenh lam app lat nguon 'tep san' ve YouTube; nick bao ve thi khoa chan luon viec TRA LAI cau hinh cu (#500 01/01)
            cu = os.environ.get("CHO_DOI_KENH_NICK_NGON"); os.environ["CHO_DOI_KENH_NICK_NGON"] = str(p)
            try: nap_dung.nap(p, "short" if ct == "short" else "both")
            finally:
                if cu is None: os.environ.pop("CHO_DOI_KENH_NICK_NGON", None)
                else: os.environ["CHO_DOI_KENH_NICK_NGON"] = cu
    except Exception as loi:
        print(f"  #{p}: nạp lại kênh cũ lỗi {loi!r}"[:200])
    if chan:
        # Khong tu doi kenh chi vi khong the reset tung video.
        print(f"  #{p}: giữ kênh, bỏ qua khôi phục hàng loạt vì có {len(chan)} video không dùng được")
        return None
    c = db_app.ket_noi()
    try: return kenh_con_video.dem_tep_san(c, p, c.execute("select count(*) from channel_videos where profile_id=? and auto=0 and status='pending'", (p,)).fetchone()[0])[0]
    finally: c.close()


def doi(p, kenh=None):
    """doi_kenh_1nick CUNG chu de. → dict(xong, kenh, bat, ghi_chu)."""
    # kenh chi dinh = nguoi dung da gat dung nick nay → mo khoa bao ve nick ngon cho rieng nick do
    env = {**os.environ, "CHO_DOI_KENH_NICK_NGON": str(p)} if kenh else None
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(p), "--that",
                        "--ly-do", "kênh cũ hết video (luật 20/12, người dùng duyệt)", *(["--kenh", kenh] if kenh else [])],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA, env=env)
    out = r.stdout + r.stderr
    giu = re.search(r"^GIỮ KÊNH: (.*)", out, re.M)
    if giu: return {"xong": False, "giu": True, "ghi_chu": f"giữ kênh: {giu[1].strip()}"[:160]}
    if "Đã ghi sổ" not in out:
        return {"xong": False, "ghi_chu": (out.strip().splitlines() or [""])[-1][:160]}
    bat = bool(re.search(rf"{p} BẬT ok", out)); gc = ""
    if not bat and "CHƯA BẬT" in out:
        canh = (re.findall(r"⚠ (.*)", out) or [""])[-1].strip()
        if re.fullmatch(r"\d+ video dài lọt", canh):
            from doi_kenh_shorts_0812 import bat_short
            bat = bat_short(p); gc = "bật ct=short"
        else: gc = "để TẮT: " + canh
    return {"xong": True, "kenh": (re.findall(r"→ chọn (\S+)", out) or [""])[-1], "bat": bat, "ghi_chu": gc}


def ab_bo(p):
    """Nick doi chung A/B (C) phai doi kenh vi het video → ghi 'bo' (khong tinh vao so sanh)."""
    d = jl(AB_TEP, None)
    if not d: return
    for x in d.get("nick", []):
        if x.get("pid") == p and x.get("nhom") == "C":
            x["nhom"], x["ly_do_bo"] = "bo", f"{dt.date.today()} kênh hết video phải đổi kênh"
            with open(AB_TEP + ".tmp", "w", encoding="utf-8") as g: json.dump(d, g, ensure_ascii=False, indent=1)
            os.replace(AB_TEP + ".tmp", AB_TEP)
            return


def bao_chi_dinh(p, k):
    """Nick bao ve doi theo kenh chi dinh: xong thi danh dau, hong / lich de TAT thi bao web (nick manh, khong duoc im)."""
    import cho_duyet as cdu, so_an_toan
    if k.get("xong"):
        d = jl(CHI_DINH, {}) or {}; d[str(p)]["xong"] = f"{dt.datetime.now():%Y-%m-%d %H:%M}"; so_an_toan.ghi(CHI_DINH, d)
    ma = (jl(CHI_DINH, {}) or {}).get(str(p), {}).get("the")
    if ma and k.get("xong") and k.get("bat"):
        try: subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "xong", ma,
                             f"Đã đổi #{p} sang {k['chi_dinh']}, lịch đang bật"], cwd=DA, timeout=120)
        except Exception as loi: print("không đóng được thẻ:", loi)
    if k.get("giu") or (k.get("xong") and k.get("bat")): the = None
    else: the = {"viec": f"#{p} (nick mạnh) còn {k['cho']} video nhưng đổi sang {k['chi_dinh']} chưa xong: {k.get('ghi_chu') or 'không rõ'}",
                 "de_xuat": f"AI tự lo, không hỏi người dùng: kiểm lịch #{p} có bật không, kênh hỏng thì chi-dinh kênh khác",
                 "tu_ngay": f"{dt.date.today()}", "han": f"{dt.date.today()}", "loai": "theo_doi"}
    try: cdu.sua_the({f"kenh_chi_dinh_{p}": the})
    except Exception as loi: print("không ghi được cho_duyet:", loi)


def chi_dinh(p, kenh, ly_do, that):
    """Ghi kenh ke tiep cho 1 nick (bao ve hoac thuong). Chi ghi so; main() doi khi con < 5 video va kenh cu het that."""
    import gem_cong_cu as gc, kho_kenh, so_an_toan, doi_kenh_1nick as d1
    if not ly_do.strip(): sys.exit("thiếu lý do hợp nội dung")
    c = db_app.ket_noi()
    r = c.execute("select s.enabled, s.video_source, f.name from profile_schedules s join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id where p.id=? and p.deleted_at is null", (p,)).fetchone()
    if not r or not r[0] or r[2] != "Acc đang nuôi" or p in ss.acc_da_ban(c) | ss.acc_beta(c) | tn_dang_chay():
        sys.exit(f"#{p}: lịch tắt / ngoài folder nuôi / đã bán / beta / đang thí nghiệm → không ghi")
    cu = (jl(CHI_DINH, {}) or {}).get(str(p))
    if cu and not cu.get("xong"): sys.exit(f"#{p} đã có kênh kế tiếp {cu['handle']}")
    k = gc._tim_kenh(kenh)
    if not k: sys.exit(f"không thấy kênh {kenh}")
    h = k["snippet"].get("customUrl") or ""; so = gc.tom_kenh(gc._ds_phat("UUSH" + k["id"][2:]), [])
    print(f"{h} | {k['snippet']['title']} | {k['snippet'].get('country')} | {so.get('shorts_doc')} Shorts, trung vị {so.get('trung_vi_view')} view | {so.get('tieu_de_moi')}")
    if not h.startswith("@") or (so.get("shorts_doc") or 0) < 30 or (so.get("trung_vi_view") or 0) < 2000: sys.exit("kênh không có @, dưới 30 Shorts hoặc trung vị dưới 2.000 view → không ghi")
    if k["id"] in set(kho_kenh.doc_duyet()["bo"]): sys.exit("kênh đã bị loại khỏi kho → không ghi")
    muc = {"handle": h, "cid": k["id"], "ten": k["snippet"]["title"], "sub": int((k.get("statistics") or {}).get("subscriberCount") or 0), "quoc_gia": k["snippet"].get("country") or "",
           "chu_de": d1.nick(p)["chu_de_cu"], "trung_vi_chung": so["trung_vi_view"], "so_shorts_mau": so["shorts_doc"], "en": 1.0, "hindi": 0, "chia_phan": False, "nguong": 5,
           **({"dem_moi": True} if r[1] == "local" else {}), "duyet": f"{dt.date.today():%d/%m/%Y} AI tự chọn (quyền 01/01/2027): {ly_do.strip()[:160]}"}
    with_moi = {**(jl(CHI_DINH, {}) or {}), str(p): muc}
    dung = [q for q, v in with_moi.items() if q != str(p) and not v.get("xong") and v["handle"].lower() == h.lower()]
    dang = [q for q, u in c.execute("select s.profile_id, s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id where p.deleted_at is null") if h.lower() in re.split(r"[/?]", str(u or "").lower())]
    if dung or dang or h.lower() in {str(x).lower() for x in (kho_kenh.doc_json("cham_kenh/da_dang.json", {}) or {})}: sys.exit(f"kênh đã có nick dùng / đã hứa: {dung + dang} → không ghi")
    if not that: print("THỬ — thêm --that"); return
    so_an_toan.ghi(CHI_DINH, with_moi); print(f"Đã ghi: #{p} còn < 5 video thì đổi sang {h}")


def main(that=None):
    that = ("--that" in sys.argv) if that is None else that
    ds, bo = danh_sach()
    print(f"Nick lịch bật còn < {NGUONG} video chờ: {len(ds)} (tối đa {TOI_DA}/lượt)" + (f"; bỏ qua {len(bo)} nick thí nghiệm/bảo vệ" if bo else ""))
    for x in ds[:40]: print(f"  #{x['pid']}: còn {x['cho']} video")
    can = [x for x in bo if x.get("bao_ve")]
    if can: print("CẦN AI CHỌN KÊNH (nick bảo vệ, chưa có kênh kế tiếp): " + ", ".join(f"#{x['pid']} còn {x['cho']}" for x in can))
    if not that: print("THỬ — thêm --that"); return {}
    f = os.path.join(OUT, f"{dt.datetime.now():%d%m}.json"); kq = jl(f, {}) or {}
    lam = 0
    for x in can:   # nick bao ve: chi nap them tu CHINH kenh cu (kenh con video app chua nap: #253 #270 01/01), khong doi kenh
        sau = nap_lai(x["pid"]); print(f"#{x['pid']} bảo vệ: nạp lại kênh cũ {x['cho']} → {sau}")
    for x in ds:
        if lam >= TOI_DA: break
        p = x["pid"]
        if kq.get(str(p), {}).get("xong"): continue
        sau = nap_lai(p)
        if sau is None: continue
        if (jl(CHI_DINH, {}) or {}).get(str(p), {}).get("dem_moi"):
            c = db_app.ket_noi(); sau = video_moi(c, p); c.close()
        if sau >= x.get("nguong", NGUONG): kq[str(p)] = {**x, "xong": True, "ghi_chu": f"nạp lại kênh cũ đủ: {sau} video", "luc": f"{dt.datetime.now():%H:%M}"}
        else:
            lam += 1
            kq[str(p)] = {**x, **doi(p, x.get("chi_dinh")), "luc": f"{dt.datetime.now():%H:%M}"}
            if kq[str(p)].get("xong"): ab_bo(p)
            if x.get("chi_dinh"): bao_chi_dinh(p, kq[str(p)])
        with open(f + ".tmp", "w", encoding="utf-8") as g: json.dump(kq, g, ensure_ascii=False, indent=1)
        os.replace(f + ".tmp", f)
        print(f"#{p}: {kq[str(p)]}")
    n = sum(1 for v in kq.values() if v.get("xong")); giu = [k for k, v in kq.items() if v.get("giu")]
    ket = [k for k, v in kq.items() if not v.get("xong") and not v.get("giu")]
    try:
        import cho_duyet as cd
        if ket or n or giu:
            cd.sua_the({"doi_kenh_het_video": {"viec": f"Luật thay kênh nick hết video ({dt.datetime.now():%d/%m}): xong {n} nick"
                                               + (f"; {len(ket)} nick chưa có kênh cùng chủ đề: #{', #'.join(ket[:15])} → kho kênh duyệt thiếu" if ket else "")
                                               + (f"; giữ kênh cũ {len(giu)} nick vì kênh còn video hoặc chưa đọc được: #{', #'.join(giu[:15])}" if giu else "")
                                               + f". Chi tiết data/doi_kenh_het_video/{dt.datetime.now():%d%m}.json",
                                       "de_xuat": "Không cần làm gì — máy tự làm 10:40 + 14:40; kho kênh được AI duyệt thêm mỗi đêm.",
                                       "tu_ngay": f"{dt.date.today()}", "loai": "theo_doi"}})
        else: cd.sua_the({"doi_kenh_het_video": None})
    except Exception as loi: print("không ghi được cho_duyet:", loi)
    return kq


if __name__ == "__main__":
    if "chi-dinh" in sys.argv:
        a = [x for x in sys.argv[sys.argv.index("chi-dinh") + 1:] if x != "--that"]
        if len(a) < 3 or not a[0].isdigit(): sys.exit(__doc__)
        chi_dinh(int(a[0]), a[1], a[2], "--that" in sys.argv)
    else: main()
