# -*- coding: utf-8 -*-
"""TU DOI KENH NICK CHET VIEW — LUAT THUONG TRUC (08/12/2026, nguoi dung "duyet het" ke hoach 10k, viec 3:
"nick 7 ngay khong ra view thi may tu doi kenh, khong hoi tung lan; nick bao ve va nick >= 100 fl khong dung").
Chay kem dieu_tiet_bai.py luot 08:10 (sau buoi_sang do luot xem). Toi da MAX_NGAY nick/ngay.

Nick bi doi khi TAT CA:
  lich BAT, folder "Acc đang nuôi", gan kenh hien tai >= 7 ngay, >= 6 video (>= 24h tuoi) tu ngay gan kenh,
  view trung vi < 300 (09/12, truoc: 0 video >= 1k va < 150), follower < 100,
  KHONG: acc ban/BETA, nick_bao_ve.json, nick 5 thi nghiem dang chay, dang trong dieu_tiet vi 141 (de dieu tiet xu ly).
Kenh moi: doi_kenh_1nick (cung chu de, Shorts >= 30, uu tien < 50k sub, kenh da bi thay khong quay lai);
  khong co kenh cung chu de -> --khac-chu-de. Hang cho lot video dai -> bat voi contentType='short'.
23/12 (nguoi dung: "nick 0k nen toi uu, doi chu de; den 1 muc ma van xit thi toi se bo"):
  - nick 0 fl (fl==0) du dieu kien -> doi CHU DE: doi_kenh_1nick --khac-chu-de + --tranh-chu-de (khong lap chu de da thu),
    khong quay lai cung chu de; xep truoc trong ds.
  - nick 0 fl da qua muc (xem nick_0fl.py: >=14 ngay tuoi + da doi >=1 lan + >=7 ngay tu lan doi cuoi, hoac >=21 ngay tuoi)
    -> KHONG doi nua, dua vao danh sach DE XUAT BO cho nguoi dung quyet (cho_duyet ma bo_nick_0fl).
  - DUNG A/B giu kenh doi chung (id chan) - moi nick du dieu kien deu duoc toi uu.
Ket qua: data/doi_kenh_tu_dong/<ddmm>.json + dong "AI dang theo doi" tren web (cho_duyet loai theo_doi).
19/12: task RIENG 10:40 + 14:40 (tac_vu_cum "doi kenh nick cham"), chi chay khi luot xem hom nay DA DO XONG (diem_<ddmm>.json).
  Truoc do moc vao luot 08:10 cua dieu_tiet_bai luc do_luot_xem chua xong → M1 16–19/12 doi 2/5/1/0 nick/ngay trong khi
  176 nick du dieu kien; M2 chua doi nick nao.
19/12 A/B toi AB_DEN: nick id LE doi kenh (T), id CHAN giu kenh (C, doi chung) → data/thi_nghiem_doi_kenh_1912.json (web tu so).
  Dung 23/12 theo luat nick 0 fl (tren).
    py -X utf8 scripts/doi_kenh_tu_dong.py           # THU: in danh sach
    py -X utf8 scripts/doi_kenh_tu_dong.py --that
"""
import datetime as dt, json, os, re, statistics as st, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, soi_studio as ss
import dieu_tiet_bai as dtb
import nick_0fl
from tang_bai import jl, tn_dang_chay

MAX_NGAY = 25
# 22/12: task bi cat o phut 90 (kho kenh can, ~35 giay/nick thu khong ra kenh) → mat so nick cuoi, khong cap nhat web, khong doi ten nick
# vua doi kenh. Tu dung o phut 70, luot sau (14:40 / hom sau) lam tiep nick chua thu.
PHUT_TOI_DA = 70
TANG_GIU = 3   # 09/12: nick tang >= 3 follower trong 3 lan quet gan nhat = dang len, giu kenh
NGUONG_VIEW = 300   # 09/12 (dung_im_3_luat): view trung vi < 300 la 'chet view' (truoc: < 150 va 0 video >= 1k)
OUT = os.path.join(DA, "data", "doi_kenh_tu_dong"); os.makedirs(OUT, exist_ok=True)
TAM_DUNG = os.path.join(OUT, "TAM_DUNG.txt")
# 19/12 (nguoi dung: "phai co bien phap cho toan bo nick dung im va len cham"). Do M1 09–18/12: 56 nick DA doi kenh vs 56 nick
# du dieu kien ma khong doi duoc (het kenh): view TV 192→223 vs 207→216, +fl/ngay sau 0,93 vs 0,85 → CHUA thay doi kenh hon giu.
# → so A/B sach: id le doi (T), id chan giu (C); ca 2 nhom van theo luat tang bai. Het AB_DEN: ca 2 nhom lai theo luat cu,
#   phien so ket qua quyet giu/bo luat doi kenh.
AB_TEP = os.path.join(DA, "data", "thi_nghiem_doi_kenh_1912.json")
AB_DEN = dt.date(2026, 12, 28)   # 23/12 nguoi dung chot lui 24/12 → 28/12 (nhom doi moi 21/50 nick co so); 21/12: "so som 24/12" (truoc 27/12) + them 57 nick >=30 video <10 fl


def ab_ghi(nhom, xs):
    """Them nick vao tep thi nghiem A/B (nick da co giu nguyen nhom + ngay vao dau tien)."""
    if not xs: return
    d = jl(AB_TEP, None) or {"ten": "Nick chết view ≥7 ngày: ĐỔI kênh (T, id lẻ) vs GIỮ kênh (C, id chẵn)",
                              "bat_dau": f"{dt.date.today()}", "so_ket_qua": f"{AB_DEN}", "trang_thai": "dang_chay",
                              "cach_so": "+fl/ngày từ lúc vào nhóm, view TV 48h — T vs C (cả 2 nhóm vẫn theo luật tăng bài)",
                              "hoan_tac": "không cần: hết hạn thì nhóm C lại theo luật đổi kênh",
                              "nguoi_dung": "19/12 'phải có biện pháp cho toàn bộ nick đứng im và lên chậm'", "nick": []}
    d["so_ket_qua"] = f"{AB_DEN}"   # 22/12: M2 con ghi 27/12 sau khi doi AB_DEN → 2 may lech ngay so
    co = {x["pid"] for x in d["nick"]}
    d["nick"] += [{"pid": x["pid"], "nhom": nhom, "vao": f"{dt.date.today()}", "view_tv": x["view_tv"], "fl": x["fl"]}
                  for x in xs if x["pid"] not in co]
    with open(AB_TEP + ".tmp", "w", encoding="utf-8") as g: json.dump(d, g, ensure_ascii=False, indent=1)
    os.replace(AB_TEP + ".tmp", AB_TEP)


def danh_sach():
    c = db_app.ket_noi()
    ban, beta = ss.acc_da_ban(c), ss.acc_beta(c)
    nuoi = c.execute("select id from folders where name='Acc đang nuôi'").fetchone()[0]
    bat = [p for p, f in c.execute("select s.profile_id, p.folder_id from profile_schedules s join profiles p on p.id=s.profile_id "
                                   "where s.enabled=1 and p.deleted_at is null") if f == nuoi]
    tn = tn_dang_chay()   # 19/12: thi nghiem da chot/het han thi tha nick (truoc giu mai)
    bv = {int(k) for k in (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    tt = jl(dtb.TT, {}) or {}
    from web_do import fl_theo_ngay
    ds = fl_theo_ngay()
    hom = dt.date.today()
    fl = ds.get(hom.isoformat(), {})
    fl3 = ds.get((hom - dt.timedelta(days=3)).isoformat(), {})
    ng = dtb.ngay_gan()
    vids, tep = dtb.video_gan(ng)
    if tep != hom.strftime("%d%m.jsonl"):
        print("Chưa có lượt xem hôm nay, giữ nguyên kênh")
        return [], tep
    # 19/12: tep luot xem duoc ghi dan trong luc do → chi tin khi do_luot_xem da ghi diem_<ddmm>.json (buoc CUOI)
    if not os.path.exists(os.path.join(DA, "data", "luot_xem", f"diem_{hom:%d%m}.json")):
        print("Lượt xem hôm nay chưa đo xong, giữ nguyên kênh (lượt sau làm)")
        return [], tep
    ra = []
    for p in bat:
        if p not in fl or p not in fl3 or p in ban | beta | tn | bv or fl[p] >= 100: continue
        if "141" in (tt.get(str(p), {}).get("ly_do") or ""): continue
        if time.time() - ng.get(p, time.time()) < 7 * 86400: continue
        v = [a for a in vids.get(p, []) if not a.get("isDelete") and a.get("play") is not None and time.time() - (a.get("createTime") or 0) >= 86400]
        if len(v) < 6: continue
        play = [a.get("play") or 0 for a in v]
        # 21/12 nguoi dung "duyet het": nick >= 14 ngay tu gan kenh ma CHUA clip nao >= 1k view cung doi (nick >=14 ngay: chua clip 1k
        # → 1% no, 56% dung; co clip >=10k → 55% no). Truoc chi bat view TV < 300 nen sot nick view TV 300+ ma khong bao gio co clip no.
        cu_dung = time.time() - ng.get(p, time.time()) >= 14 * 86400 and max(play) < 1000
        if st.median(play) >= NGUONG_VIEW and not cu_dung: continue   # 09/12 nguoi dung duyet: view trung vi < 300
        if fl[p] - fl3[p] >= TANG_GIU: continue   # 09/12: dang len (>= 3 fl / 3 lan quet) -> khong doi kenh
        ra.append({"pid": p, "video": len(v), "view_max": max(play), "view_tv": st.median(play), "fl": fl.get(p, 0)})
    ra.sort(key=lambda x: (x["view_tv"], x["view_max"]))
    return ra, tep


def _kenh_hien_tai(pid):
    """(@kenh, chu_de) hien tai trong kenh_youtube.json."""
    try:
        k = json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))
        e = next((x for x in k.get("phan_cong") or [] if x.get("profile_id") == pid), {})
        return e.get("kenh") or "", e.get("chu_de") or ""
    except (OSError, ValueError):
        return "", ""


def doi(p, zero=False):
    from doi_kenh_shorts_0812 import bat_short
    ly = "luật 0 fl: đổi chủ đề (23/12)" if zero else "luật tự đổi kênh 08/12: nick chết view ≥7 ngày"
    if zero:
        # 23/12: nick 0 fl -> doi CHU DE that su (khac chu de cu, khong lap chu de da thu), khong quay ve cung chu de
        tranh = nick_0fl.chu_de_da_thu(p)
        them_list = [["--khac-chu-de"] + (["--tranh-chu-de", "|".join(tranh)] if tranh else [])]
    else:
        them_list = [[], ["--khac-chu-de"]]
    kenh_cu, cd_cu = _kenh_hien_tai(p)
    try:   # 25/12 thu ngach xay nha (thu_xay_nha.py): T → kenh da chon san, C → doi nhu thuong nhung tranh nha cua
        import thu_xay_nha as tx
        n_thu, ds_thu = tx.chia(p, cd_cu)
    except Exception as loi: print("  [thu_xay_nha] bỏ qua:", repr(loi)[:160]); n_thu, ds_thu = None, []
    if n_thu == "T": them_list = [["--kenh", h] for h in ds_thu]; ly = "thử ngách xây nhà 25/12 (người dùng duyệt)"
    elif n_thu == "C":
        for t in them_list:
            if "--tranh-chu-de" in t: t[t.index("--tranh-chu-de") + 1] += "|" + tx.CHU_DE
            else: t += ["--tranh-chu-de", tx.CHU_DE]
    for them in them_list:
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(p), "--that", "--ly-do", ly, *them],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
        out = r.stdout + r.stderr
        if "Đã ghi sổ" not in out:
            # 12/12: doi_kenh_1nick bao "Het kenh cung chu de ... → khong doi" (khong phai "Khong co kenh") → truoc day KHONG thu
            # --khac-chu-de nen 11/18 nick chet view ket lai moi sang. Ca 2 cau deu phai thu khac chu de.
            if n_thu == "T" and them is not them_list[-1]: continue   # kenh nay het Shorts / tai loi / vua co nick khac lay → thu kenh ke tiep
            if zero:
                return {"xong": False, "khac_chu_de": True,
                        "ghi_chu": (out.strip().splitlines() or [""])[-1][:160]}
            if ("Không có kênh" in out or "Hết kênh cùng chủ đề" in out) and "--khac-chu-de" not in them and them is not them_list[-1]: continue
            return {"xong": False, "ghi_chu": (out.strip().splitlines() or [""])[-1][:160]}
        chon = (re.findall(r"→ chọn (\S+)", out) or [""])[-1]
        bat = bool(re.search(rf"{p} BẬT ok", out)); gc = "khác chủ đề" if "--khac-chu-de" in them else "thử xây nhà" if n_thu == "T" else ""
        if not bat and "CHƯA BẬT" in out:
            canh = (re.findall(r"⚠ (.*)", out) or [""])[-1].strip()
            if re.fullmatch(r"\d+ video dài lọt", canh): bat = bat_short(p); gc += " bật ct=short"
            else: gc += " để TẮT: " + canh
        kenh_moi, cd_moi = _kenh_hien_tai(p)
        if n_thu and bat:
            try: tx.ghi(p, n_thu, kenh_moi or chon)
            except Exception as loi: print(f"  [thu_xay_nha] không ghi được #{p}: {loi}")
        try:
            nick_0fl.them_doi(p, kenh_cu, kenh_moi or chon, cd_cu, cd_moi, "--khac-chu-de" in them or n_thu == "T",
                              f"{ly} | {gc}".strip())
        except Exception as loi:
            print(f"  [nick_0fl] không ghi được lịch sử #{p}: {loi}")
        return {"xong": True, "kenh": chon, "bat": bat, "ghi_chu": gc.strip(),
                **({"khac_chu_de": True} if zero else {})}
    return {"xong": False, "ghi_chu": "không có kênh"}


def main(that=None):
    that = ("--that" in sys.argv) if that is None else that
    so_ngay = MAX_NGAY
    if "--toi-da" in sys.argv:   # 23/12: chay bu dot dau luat nick 0 fl (vd hom nay 2 luot 10:40/14:40 da dung het 25 luot)
        try: so_ngay = max(MAX_NGAY, int(sys.argv[sys.argv.index("--toi-da") + 1]))
        except (ValueError, IndexError): pass
    bat_dau = time.time()
    if that:   # 20/12: nick HET VIDEO lam truoc (khong dang duoc gi) — chung kho kenh duyet voi nick chet view
        try:
            import doi_kenh_het_video
            doi_kenh_het_video.main(True)
        except Exception as loi: print("doi_kenh_het_video lỗi:", repr(loi)[:200])
    # 22/12: chot tam dung bang tep (xoa tep la chay lai). 28/12: chi dung phan nick CHET VIEW, nick het video van thay kenh o tren
    if that and os.path.exists(TAM_DUNG):
        print(f"{dt.datetime.now():%d/%m %H:%M} TẠM DỪNG đổi kênh nick chết view:", open(TAM_DUNG, encoding="utf-8").read().strip()[:200])
        try:   # 28/12: nhom thu "kenh nguoi My xem" van chay khi nguoi dung da duyet ke hoach (thu_nguoi_my.py), chung tran 25 nick/ngay
            import thu_nguoi_my
            f = os.path.join(OUT, f"{dt.datetime.now():%d%m}.json"); kq = jl(f, {}) or {}
            def luu():
                with open(f + ".tmp", "w", encoding="utf-8") as g: json.dump(kq, g, ensure_ascii=False, indent=1)
                os.replace(f + ".tmp", f)
            if thu_nguoi_my.chay(kq, luu, so_ngay, bat_dau):   # ca 2 nhom deu doi ten theo chu de moi nhu nick doi kenh truoc nay
                subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "ten_theo_clip.py"), "--sau-doi-kenh", "--that"], cwd=DA)
        except Exception as loi: print("thu_nguoi_my lỗi:", repr(loi)[:200])
        try: nick_0fl.cap_nhat(that=True)   # danh sach de xuat bo tren web van phai moi
        except Exception as loi: print("nick_0fl lỗi:", repr(loi)[:200])
        return
    ds, tep = danh_sach()
    # 23/12 (nguoi dung: "nick 0k nen toi uu, doi chu de; den 1 muc ma van xit thi toi se bo"):
    # DUNG A/B giu kenh doi chung - moi nick du dieu kien duoc doi; nick 0 fl doi CHU DE, xep truoc.
    # Nick 0 fl qua muc -> de_xuat_bo: khong doi nua, cho nguoi dung quyet.
    bo = nick_0fl.ds_de_xuat_bo()
    if bo:
        ds = [x for x in ds if x["pid"] not in bo]
    ds.sort(key=lambda x: (x["fl"] != 0, x["view_tv"], x["view_max"]))
    print(f"Nguồn {tep}. Nick chết view ≥7 ngày đủ điều kiện đổi kênh: {len(ds)} (tối đa {so_ngay}/ngày)"
          + (f"; ưu tiên {sum(1 for x in ds if x['fl'] == 0)} nick 0 fl → đổi chủ đề" if any(x['fl'] == 0 for x in ds) else "")
          + (f"; bỏ qua {len(bo)} nick đề xuất bỏ" if bo else ""))
    for x in ds[:40]: print(f"  #{x['pid']}: {x['video']} video, view cao nhất {x['view_max']}, trung vị {x['view_tv']}, fl {x['fl']}")
    if not that: print("THỬ — thêm --that"); return
    f = os.path.join(OUT, f"{dt.datetime.now():%d%m}.json"); kq = jl(f, {}) or {}
    for x in ds:
        if sum(1 for v in kq.values() if v.get("xong")) >= so_ngay: break
        if str(x["pid"]) in kq: continue
        if time.time() - bat_dau > PHUT_TOI_DA * 60:
            print(f"Đủ {PHUT_TOI_DA} phút → dừng êm, nick còn lại để lượt sau"); break
        kq[str(x["pid"])] = {**x, **doi(x["pid"], zero=(x.get("fl") == 0)), "luc": f"{dt.datetime.now():%H:%M}"}
        with open(f + ".tmp", "w", encoding="utf-8") as g: json.dump(kq, g, ensure_ascii=False, indent=1)
        os.replace(f + ".tmp", f)   # 14/12: task bi cat giua luc ghi → tep ket qua rong
        print(f"#{x['pid']}: {kq[str(x['pid'])]}")
    n = sum(1 for v in kq.values() if v.get("xong"))
    try:
        import cho_duyet as cd
        cd.sua_the({"doi_kenh_tu_dong": {"viec": f"Luật đổi kênh nick chết view: hôm nay {dt.datetime.now():%d/%m} đổi {n} nick "
                                         f"(còn {max(0, len(ds) - n)} nick chờ lượt sau). Nick 0 fl: đổi CHỦ ĐỀ (khác chủ đề, không lặp); "
                                         f"quá mức (≥14 ngày đã đổi, hoặc ≥21 ngày) → đề xuất bỏ cho bạn quyết. "
                                         f"Chi tiết data/doi_kenh_tu_dong/{dt.datetime.now():%d%m}.json",
                                 "de_xuat": "Không cần làm gì — máy tự làm 10:40 + 14:40 (sau khi đo view xong), tối đa 25 nick/ngày.",
                                 "tu_ngay": f"{dt.date.today()}", "loai": "theo_doi"}})
    except Exception as loi: print("không ghi được cho_duyet:", loi)
    # 23/12: bao cao luat nick 0 fl + cap nhat de xuat bo tren web
    try:
        nick_0fl.cap_nhat(that=True)
    except Exception as loi: print("nick_0fl lỗi:", repr(loi)[:200])
    # 21/12: nick doi sang kenh KHAC chu de → doi ten/bio theo chu de moi (ten cu lech noi dung = co view ma khong ai theo doi)
    if n:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "ten_theo_clip.py"), "--sau-doi-kenh", "--that"], cwd=DA)


if __name__ == "__main__":
    main()
