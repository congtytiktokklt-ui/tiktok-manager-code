"""DOI KENH NGUON CHO 1 NICK (05/12/2026) — lay y tuong tu may doc lap (scripts/doi_kenh_1nick.py ben do), viet lai cho M1.
Truoc day moi lan doi kenh phai sao 1 script moi (doi_kenh_9nick_0412 → doi_kenh_2nick_0512...). Script nay dung chung, 1 nick / lan.

    py -X utf8 scripts/doi_kenh_1nick.py 242                    # THU: in kenh se chon (+ dem Shorts that bang yt-dlp)
    py -X utf8 scripts/doi_kenh_1nick.py 242 --kenh @CraftClassy # THU voi kenh chi dinh
    py -X utf8 scripts/doi_kenh_1nick.py 242 --that [--kenh @x] [--khac-chu-de] [--tranh-chu-de "cd1|cd2"] [--ly-do "..."]

Chon kenh: kho_kenh.da_duyet() (da duyet OK, CHUA nam trong app may nay + cac may khac trong cum, khong chu de cam),
  chi kenh Shorts (chia_phan=False), tieng Anh >= 0.9, hindi = 0, mau >= 30 Shorts; mac dinh CUNG chu de kenh cu
  (--khac-chu-de: chi lay chu de KHAC, uu tien ngach dang manh roi moi chu de khac chua thu - luat nick 0 fl 23/12;
   --tranh-chu-de: bo qua cac chu de da thu);
  sap trung vi view giam dan. Truoc khi lam that DEM SHORTS THAT bang yt-dlp (bai hoc 05/12: #20 gan kenh 11 Shorts) - < 30 thi thu kenh ke tiep.
Lam that = doi_kenh_2nick_0512.mot_nick (sao luu lich data/sao_luu_doi_kenh/, xoa hang cho cu, nap Shorts, ep contentType short,
  thu tai, du >= 30 video moi BAT lai; thieu thi de TAT cho nguoi dung xem) roi ghi so kenh_youtube.json + link_DA_DUNG.txt.
25/12: ly do "het video/het bai" thi DOC THANG kenh cu truoc (kenh_con_video.xem) — con video / van ra deu / khong doc duoc → GIU KENH,
  khong doi. Co --kenh cung kiem. Chac chan muon doi: them --bo-kiem-kenh-cu.
AN TOAN: bo acc da ban / folder ban-tat / lich dang tat; ne +-15 phut gio dang (mot_nick tu cho). DOI KENH LA VIEC PHAI HOI NGUOI DUNG
  (CLAUDE.md) — chi chay --that khi nguoi dung da duyet nick do.
"""
import json, os, re, subprocess, sys
from datetime import datetime
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, kho_kenh
import doi_kenh_2nick_0512 as m

m.TT = os.path.join(DA, "data", "doi_kenh_1nick_tt.json")      # trang thai rieng, khong lan voi lo 0512
m.SAO = os.path.join(DA, "data", "sao_luu_doi_kenh")
IT_NHAT = m.IT_NHAT
# 16/12: ngach dang thang tu dong doc tu danh_gia_chu_de.json (trong so >= 1.2), giu mac dinh neu file trong
_NGACH_MAC_DINH = {"quan su - chien tranh", "thien nhien - sinh ton", "ao thuat - mo hinh", "hai - fail", "meo vat - DIY"}


def ngach_thang():
    try:
        ts = (json.load(open(os.path.join(DA, "data", "danh_gia_chu_de.json"), encoding="utf-8")).get("trong_so") or {})
        ds = {k for k, v in ts.items() if float(v) >= 1.2}
        return ds or _NGACH_MAC_DINH
    except (OSError, ValueError, TypeError):
        return _NGACH_MAC_DINH


NGACH_THANG = ngach_thang()


def dem_shorts(handle: str) -> int:
    url = f"https://www.youtube.com/{handle}/shorts"
    try:
        p = subprocess.run([m.YT, "--flat-playlist", "--print", "id", "--no-warnings", "-q", "--playlist-end", "200", url],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        return len([l for l in p.stdout.splitlines() if l.strip()])
    except Exception:
        return 0


def thu_truoc(handle: str):
    """Thu tai toi da 3 Shorts dau cua kenh moi; 1 cai duoc la dat. → (ok, loi)."""
    try:
        p = subprocess.run([m.YT, "--flat-playlist", "--print", "id", "--no-warnings", "-q", "--playlist-end", "3", f"https://www.youtube.com/{handle}/shorts"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        ids = [l.strip() for l in p.stdout.splitlines() if l.strip()]
        loi = "không đọc được danh sách Shorts"
        for i in ids:
            ok, loi = m.thu_tai(f"https://www.youtube.com/watch?v={i}")
            if ok: return True, ""
        return False, loi
    except Exception as e: return False, repr(e)[:120]


def nick(pid: int):
    c = db_app.ket_noi()
    r = c.execute("select p.tiktok_account, s.youtube_url from profiles p join profile_schedules s on s.profile_id = p.id "
                  "where p.id = ? and p.deleted_at is null", (pid,)).fetchone()
    if not r: return None
    try: ten = json.loads(r[0])["user"]["uniqueId"]
    except Exception: ten = str(r[0] or "")[:30]
    phan = next((e for e in json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))["phan_cong"]
                 if e.get("profile_id") == pid), {})
    return {"tiktok": ten, "url_cu": r[1], "chu_de_cu": phan.get("chu_de")}


def chi_dinh(handle):
    """30/12: kenh nguoi dung da GAT rieng cho 1 nick (data/kenh_chi_dinh.json), khong can nam trong kho. Van loai khi nick khac dang / da tung dung."""
    try: ds = json.load(open(os.path.join(DA, "data", "kenh_chi_dinh.json"), encoding="utf-8"))
    except (OSError, ValueError): return []
    h = handle.lower(); x = next((x for x in ds.values() if x["handle"].lower() == h), None)
    if not x: return []
    dang = [str(u or "").lower() for (u,) in db_app.ket_noi().execute("select s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id where p.deleted_at is null")]
    if any(h in re.split(r"[/?]", u) for u in dang) or h in {str(k).lower() for k in (kho_kenh.doc_json("cham_kenh/da_dang.json", {}) or {})}:
        print(f"  {handle}: nick khác đang / đã từng dùng → bỏ"); return []
    return [x]


def ung_vien(chu_de_cu, handle=None, khac_chu_de=False, tranh_chu_de=None):
    ds = [x for x in kho_kenh.da_duyet() if not x.get("chia_phan") and (x.get("en") or 0) >= 0.9 and not x.get("hindi")
          and (x.get("so_shorts_mau") or 0) >= 30]
    if handle: return [x for x in ds if (x.get("handle") or "").lower() == handle.lower()] or chi_dinh(handle)
    import lua_chu_de
    so = lua_chu_de.so_moi()
    ts = lua_chu_de.uu_tien(kho_kenh.doc_danh_gia_cd()["trong_so"],so)
    tranh = {lua_chu_de.ten(x) for x in (tranh_chu_de or []) if x}
    if tranh:
        ds = [x for x in ds if lua_chu_de.ten(x.get("chu_de")) not in tranh]
    if chu_de_cu:
        cung = [x for x in ds if x.get("chu_de") == chu_de_cu]
        # 13/12 (Tang truong): doi sang chu de khac CHI lay ngach dang thang — truoc day lay kenh to nhat bat ky (#67 nhan kenh Roblox)
        khac = [x for x in ds if lua_chu_de.ten(x.get("chu_de")) != lua_chu_de.ten(chu_de_cu)
                and lua_chu_de.lech_ngach(x,so)>=0
                and float(ts.get(x.get("chu_de"),1.2 if x.get("chu_de") in NGACH_THANG else 0))>=1.2]
        if khac_chu_de:
            # 23/12 (luat nick 0 fl): doi CHU DE that su - khac chu de cu, khong quay lai cung chu de.
            # Uu tien ngach dang manh (khac o tren); het thi lay chu de KHAC chua thu co trong so > 0 (khong ket vi kho khan).
            khac_rong = [x for x in ds if lua_chu_de.ten(x.get("chu_de")) != lua_chu_de.ten(chu_de_cu)
                         and float(ts.get(x.get("chu_de")) or 0) > 0]
            ds = khac or khac_rong
            tot = {x["cd"]:x["diem"] for x in so.get("manh", [])}
            return sorted(ds,key=lambda x:(-tot.get(lua_chu_de.ten(x.get("chu_de")),0),
                                           -float(ts.get(x.get("chu_de")) or 0), lua_chu_de.thu_tu(x,so)))
        ds = cung or khac
    # 08/12 de xuat D: kenh NHO < 50k sub truoc, roi trung vi view
    tot = {x["cd"]:x["diem"] for x in so.get("manh", [])}
    return sorted(ds,key=lambda x:(-tot.get(lua_chu_de.ten(x.get("chu_de")),0),lua_chu_de.thu_tu(x,so)))


def ghi_so(x, t, ly_do):
    tep = os.path.join(DA, "data", "kenh_youtube.json")
    from gon_may import sao_kenh
    sao = sao_kenh(tep, x["pid"])
    k = json.load(open(tep, encoding="utf-8"))
    muc = next((e for e in k["phan_cong"] if e.get("profile_id") == x["pid"]), None)
    moi = {"kenh": x["handle"], "channel_id": x["channel_id"], "ten_kenh": x["ten_kenh"], "quoc_gia": x["quoc_gia"], "sub": x["sub"],
           "key": f"Đổi kênh {datetime.now():%d/%m} (doi_kenh_1nick): {ly_do}", "loai_video": "chỉ Shorts", "link": x["kenh"],
           "chu_de": x["chu_de"], "ngay_gan": datetime.now().strftime("%Y-%m-%dT%H:%M:%S")}
    if muc:
        k.setdefault("kenh_da_dung", []).append({"kenh": muc.get("kenh"), "channel_id": muc.get("channel_id"), "ten_kenh": muc.get("ten_kenh"),
                                                 "profile_id": x["pid"], "ngay_doi": datetime.now().strftime("%Y-%m-%d"), "ly_do": ly_do, "sub": muc.get("sub")})
        muc.update(moi); muc.pop("canh_bao", None); muc.pop("ngoai_le", None)
    else:
        k["phan_cong"].append({"profile_id": x["pid"], "tiktok": x["tiktok"], **moi})
    import so_an_toan
    so_an_toan.ghi(tep, k, 2)
    with open(os.path.join(DA, "data", "tim_link_2110", "link_DA_DUNG.txt"), "a", encoding="utf-8") as f:
        f.write(f"{x['kenh']}\tprofile {x['pid']}\t{x['tiktok']}\tlấy {datetime.now():%Y-%m-%d} ({ly_do})\n")
    t["ghi"] = True
    print("Đã ghi sổ kenh_youtube.json (sao lưu", os.path.basename(sao) + ")")


def main(a):
    if not a or not a[0].isdigit(): sys.exit(__doc__)
    pid, that = int(a[0]), "--that" in a
    handle = a[a.index("--kenh") + 1] if "--kenh" in a else None
    # 28/12: --kenh "" bi hieu la "khong chi dinh" → 7 nick nhom thu xay nha nhan kenh game, do an, hoat hinh
    if handle is not None and not handle.strip().strip("@"): print(f"#{pid}: --kenh trống → không đổi."); return 1
    ly_do = a[a.index("--ly-do") + 1] if "--ly-do" in a else "ngách xấu (người dùng duyệt)"
    n = nick(pid)
    if not n: print(f"#{pid}: không thấy profile/lịch"); return 1
    k = m.kiem_truoc(db_app.ket_noi(), {"pid": pid}, m.da_ban())
    if k.get("canh"): print(f"#{pid}: ⚠ {'; '.join(k['canh'])}")
    if any("KHÔNG làm" in w for w in k.get("canh", [])): return 1
    if re.search(r"hết (video|bài)|het (video|bai)", ly_do, re.I) and "--bo-kiem-kenh-cu" not in a:
        import kenh_con_video
        con = kenh_con_video.xem(pid)
        if not con["het"]: print(f"GIỮ KÊNH: {con['ly_do']}"); return 1
        print(f"Đã soi kênh cũ: {con['ly_do']}")
    tranh = [x.strip() for x in (a[a.index("--tranh-chu-de") + 1].split("|") if "--tranh-chu-de" in a else []) if x.strip()]
    ds = ung_vien(n["chu_de_cu"], handle, "--khac-chu-de" in a, tranh)
    print(f"#{pid} @{n['tiktok']} | kênh cũ {n['url_cu']} | chủ đề {n['chu_de_cu']} | {len(ds)} kênh ứng viên")
    chon = None
    for x in ds[:6]:
        so = dem_shorts(x["handle"])
        print(f"  {x['handle']:28} {x.get('chu_de') or '?':24} {x.get('sub') or 0:>9,} sub  trung vị {x.get('trung_vi_chung') or x.get('trung_vi')}  Shorts thật: {so}")
        if so >= IT_NHAT: chon = x; break
    if not chon: print(f"Không có kênh đủ {IT_NHAT} Shorts → không đổi."); return 1
    if n["chu_de_cu"] and chon.get("chu_de") != n["chu_de_cu"] and "--khac-chu-de" not in a and not handle:
        # 08/12: het kenh cung chu de → truoc day tu lay kenh chu de khac khong bao (#588 quan su nhan kenh nha cua)
        print(f"Hết kênh cùng chủ đề {n['chu_de_cu']} (kênh tốt nhất là {chon.get('chu_de')}) → không đổi; thêm --khac-chu-de nếu muốn."); return 1
    if "--khac-chu-de" in a and not handle and n["chu_de_cu"] and chon.get("chu_de") == n["chu_de_cu"]:
        print(f"Không có kênh KHÁC chủ đề {n['chu_de_cu']} (ứng viên trả về vẫn cùng chủ đề) → không đổi."); return 1
    print(f"→ chọn {chon['handle']}")
    if not that: print("THỬ — thêm --that để làm thật (chỉ khi người dùng đã duyệt đổi kênh nick này)"); return 0
    # 22/12: thu tai TRUOC khi doi. Truoc: doi kenh + xoa hang cho xong moi thu → YouTube chan la nick bi de TAT lich (11 nick 22/12)
    ok, loi = thu_truoc(chon["handle"])
    if not ok: print(f"Thử tải trước khi đổi bị LỖI ({loi}) → giữ nguyên kênh và lịch cũ, lượt sau thử lại."); return 1
    from mcp import may
    x = dict(pid=pid, tiktok=n["tiktok"], handle=chon["handle"], kenh=f"https://www.youtube.com/{chon['handle']}/shorts", chia=False,
             channel_id=chon["cid"], ten_kenh=chon.get("ten"), sub=chon.get("sub"), quoc_gia=chon.get("quoc_gia") or "",
             chu_de=chon.get("chu_de"), muc="kho")
    tt = json.load(open(m.TT, encoding="utf-8")) if os.path.exists(m.TT) else {}
    tt.pop(str(pid), None)   # moi lan doi la 1 lan moi
    # 12/12: PHAI chay luong diet tab /videos khi nap (nhu chay_that cua lo) — thieu luong nay video dai lot vao hang Shorts
    # va lich bi de TAT (#59 05/12: 45 video dai; #351 12/12: 8 video dai dau hang)
    import threading
    th = threading.Thread(target=m.nap68.diet_videos, daemon=True); th.start()
    try:
        m.mot_nick(x, tt, may)
    finally:
        m.nap68.dung.set()
    t = tt.get(str(pid), {})
    if t.get("luu") == "ok": ghi_so(x, t, ly_do)   # da luu kenh moi vao lich (bat hay de tat) → so phai khop app
    m.luu_tt(tt)
    print("KẾT QUẢ:", json.dumps({kk: t.get(kk) for kk in ("luu", "nap", "thu", "canh", "bat", "xong", "loi")}, ensure_ascii=False))
    return 0 if t.get("xong") else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
