"""XEP GIO DANG TOI UU cho nick moi (29/11) — thay chuoi_89.xep_gio (tham lam, rai deu 720/N, khong biet gio nao tot).

Moi profile 2 bai/ngay cach 12 gio (x, x+720). Chon x trong 720 phut co DIEM cao nhat, trong cac x HOP LE:
  RANG BUOC (giu nguyen kiem_gian_cach_0311 / chuoi_89): cung server >= 20', cung thanh pho >= 5', profile chia phan chiem 25'
  (19/12: chi lich chia phan KHONG phai 'short' — xem chiem_25),
  khung 3 phut <= 6 bai.
  DIEM = he so gio(x) + he so gio(x+720) - PHAT_TAI * (so bai da xep trong +-7 phut quanh x va x+720)
  HE SO GIO (theo gio mien Dong My, ET = UTC-5): tron giua
    - TIEN NGHIEM: gio nguoi My hay luot TikTok (dem khuya thap, toi cao)
    - SO LIEU THAT: luot xem trung vi theo khung 3 gio ET tu data/luot_xem/*.jsonl (video sau ngay gan kenh, 36h–10 ngay tuoi),
      chia cho trung vi chung. Tron kieu Bayes: (n*so_lieu + K*tien_nghiem)/(n+K), K = 40 → it du lieu thi nghe tien nghiem,
      du lieu nhieu thi nghe so lieu (tu hoc dan, khong can sua code).
  → ket qua: gio dep duoc uu tien nhung van rai deu (khong don 1 khung lam nghen render).
    py -X utf8 scripts/xep_gio.py          # in bang he so gio hien tai (tien nghiem + so lieu)
"""
import glob, json, os, statistics, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)

# tien nghiem: he so theo gio ET (0..23). Khung dem 1–5h ET thap; 18–22h ET cao.
TIEN_NGHIEM = [0.6, 0.45, 0.35, 0.3, 0.3, 0.4, 0.6, 0.8, 0.9, 0.95, 1.0, 1.0,
               1.05, 1.05, 1.0, 1.0, 1.05, 1.1, 1.2, 1.25, 1.25, 1.2, 1.0, 0.8]
K_BAYES, PHAT_TAI, LECH_ET = 40, 0.08, -5
# 01/12: so bai TOI DA cung 1 phut tren ca may (data/cong_ty/cau_hinh.json "bai_moi_phut").
# Truoc day cung 1 bai/phut → tran 1.440 bai/ngay = 720 nick. Do 01/12: app dang qua API (khong mo trinh duyet, khong render),
# 1 bai xong trung vi 1,1 phut, p90 2,1 phut → nang dan 2 → 3 → 4, moi nac theo doi % loi 2–3 ngay.
def bai_moi_phut():
    try: return max(1, int(json.load(open(os.path.join(DA, "data", "cong_ty", "cau_hinh.json"), encoding="utf-8")).get("bai_moi_phut", 1)))
    except (OSError, ValueError, TypeError): return 1   # ET = UTC-5 (gio mua dong); VN = UTC+7 → ET = VN - 12


def chiem_25(split_enabled, content_type) -> bool:
    """19/12: lich CHIEM 25' (profile cung thanh pho/server khong bat dau trong 25' do) chi khi chia phan VA lich khong phai 'short'.
    Tu 01/12 moi lich deu split_enabled=1 + split_random_one=1 (chi cat 1 khuc 3p) → truoc day MOI nick bi tinh 25' → het khung gio:
    tang_bai M1 'khong tim duoc khung gio hop le' 70 nick/luot (19/12), nick qua 7 ngay ket 1 bai/ngay.
    Do 48h (19/12): lich 'short' dang xong trung vi 1', p95 4-5' (M1 1806 bai, M2 929 bai); lich 'both' p95 27' → giu 25'."""
    return bool(split_enabled) and (content_type or "both") != "short"


def gio_et_cua_phut_vn(m):
    """Phut trong ngay theo gio VN → gio ET (0..23)."""
    return ((m // 60) - 12) % 24


def he_so_gio():
    """→ (list 24 he so theo gio ET, so video dung, bang khung 3 gio)."""
    tu = {}
    try:
        for e in json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8")).get("phan_cong", []):
            if e.get("ngay_gan") and e.get("profile_id") is not None:
                tu[int(e["profile_id"])] = dt.datetime.fromisoformat(e["ngay_gan"]).timestamp()
    except Exception: pass
    bay_gio, khung, thay = time.time(), {}, set()
    for f in sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)[-7:]:   # 7 lan do gan nhat (26/12: theo luc ghi; ten ddmm xep sai khi qua thang/nam)
        for d in open(f, encoding="utf-8"):
            x = json.loads(d)
            for v in x.get("video", []):
                ct, aid = v.get("createTime") or 0, v.get("awemeId")
                if aid in thay or ct < tu.get(x["pid"], 0) or not (36 * 3600 <= bay_gio - ct <= 10 * 86400): continue
                thay.add(aid)
                et = (dt.datetime.fromtimestamp(ct, dt.timezone.utc).hour + LECH_ET) % 24
                khung.setdefault(et // 3, []).append(v.get("play") or 0)
    tat_ca = [p for v in khung.values() for p in v]
    tv = statistics.median(tat_ca) if tat_ca else 0
    hs, bang = [], {}
    for h in range(24):
        ds = khung.get(h // 3, [])
        so_lieu = (statistics.median(ds) / tv) if (ds and tv) else TIEN_NGHIEM[h]
        so_lieu = max(0.2, min(3.0, so_lieu))
        hs.append((len(ds) * so_lieu + K_BAYES * TIEN_NGHIEM[h]) / (len(ds) + K_BAYES))
        bang[h // 3] = (len(ds), round(so_lieu, 2))
    return hs, len(tat_ca), bang


def xep(pids, chia, host, cu, bo_qua=False, bai_ngay=2):
    """Nhu chuoi_89.xep_gio nhung chon gio theo DIEM. pids: profile can xep; chia: {pid: chia_phan}; host: {pid: server};
    cu: [(pid, [phut...]) hoac (pid, [phut...], chia_phan)] lich dang BAT. bai_ngay=1 chi xep 1 khung gio tot nhat.
    29/11: nick CU chia phan cung chiem 25' (truoc day bo qua → 3 cap vi pham 14-16' cung thanh pho)."""
    chia = dict(chia)
    for e in cu:
        if len(e) > 2 and e[2]: chia.setdefault(e[0], True)
    city = {}
    for ct, lst in json.load(open(os.path.join(DA, "data", "nord_thanh_pho_us.json"), encoding="utf-8")).items():
        for s in lst: city[s["hostname"].split(".")[0]] = ct
    try: city.update(json.load(open(os.path.join(DA, "data", "sheet_tt_us", "nord_host_city.json"), encoding="utf-8")))
    except OSError: pass
    hs, _, _ = he_so_gio()
    BMP = bai_moi_phut()
    info = lambda pid: (host.get(pid), city.get(host.get(pid)), 25 if chia.get(pid) else 0)
    cho, dat, dem = {}, [], [0] * 1440
    for e in cu:
        pid, ss = e[0], e[1]
        cho[pid] = info(pid)
        for x in ss: dat.append((x, pid)); dem[x] += 1

    def can(a, b, kc_tp=5):
        sv = a[0] and a[0] == b[0]; ct = a[1] and a[1] == b[1]
        # 18/12: 2 nick chung 1 server (chung_server_nord / tao_lo_3acc --chung-server) → gio dang cach >= 60' (luat 16/12)
        return max(60 if sv else 0, kc_tp if ct else 0, a[2] if (sv or ct) else 0)

    def hop_le(x, pid, lien_quan, kc_tp=5):
        if dem[x] >= BMP: return False                # cung phut toi da BMP bai (bai_moi_phut)
        me = cho[pid]
        for y, q in lien_quan:                        # chi profile cung server / cung thanh pho moi co khoang cach toi thieu
            o = cho[q]; d = (y - x) % 1440
            if d < can(me, o, kc_tp) or (1440 - d) < can(o, me, kc_tp): return False
        return all(dem[(w) % 1440] + dem[(w + 1) % 1440] + dem[(w + 2) % 1440] + 1 <= max(6, 3 * BMP) for w in range(x - 2, x + 1))

    def tai(x): return sum(dem[(x + i) % 1440] for i in range(-7, 8))

    def _tim(pid, lien_quan, kc_tp=5):
        tot, x_tot = None, None
        if bai_ngay == 1:
            for x in range(1440):
                if not hop_le(x, pid, lien_quan, kc_tp): continue
                diem = hs[gio_et_cua_phut_vn(x)] - PHAT_TAI * tai(x)
                if tot is None or diem > tot: tot, x_tot = diem, x
        else:
            for x in range(720):
                y = x + 720
                if not (hop_le(x, pid, lien_quan, kc_tp) and hop_le(y, pid, lien_quan, kc_tp)): continue
                diem = hs[gio_et_cua_phut_vn(x)] + hs[gio_et_cua_phut_vn(y)] - PHAT_TAI * (tai(x) + tai(y))
                if tot is None or diem > tot: tot, x_tot = diem, x
        return x_tot

    ra = {}
    # profile chia phan (chiem 25') xep truoc vi kho xep hon
    for pid in sorted(pids, key=lambda p: not chia.get(p)):
        cho[pid] = info(pid); me = cho[pid]
        lien_quan = [(y, q) for y, q in dat if q != pid and ((me[0] and cho[q][0] == me[0]) or (me[1] and cho[q][1] == me[1]))]
        x_tot = _tim(pid, lien_quan, 5)
        if x_tot is None:
            x_tot = _tim(pid, lien_quan, 3)
            if x_tot is not None:
                print(f"  [xep_gio] noi khoang cach thanh pho 3' cho profile {pid}")
        if x_tot is None:
            if bo_qua: print(f"  khong xep duoc gio cho profile {pid} → bo qua, luot sau thu lai"); continue   # 11/12: 1 nick ket khong duoc lam hong ca lo
            raise RuntimeError(f"khong xep duoc gio cho profile {pid}")
        slots = [x_tot] if bai_ngay == 1 else [x_tot, x_tot + 720]
        for y in slots: dat.append((y, pid)); dem[y] += 1
        ra[pid] = [f"{y // 60:02d}:{y % 60:02d}" for y in slots]
    return ra


if __name__ == "__main__":
    hs, n, bang = he_so_gio()
    print(f"He so gio (tron tien nghiem + {n} video that, K={K_BAYES}):")
    for h in range(0, 24, 3):
        print(f"  ET {h:02d}-{h + 3:02d}h | VN {(h + 12) % 24:02d}-{(h + 15) % 24:02d}h | so video {bang[h // 3][0]:3d} | so lieu {bang[h // 3][1]:.2f} | "
              f"he so dung {statistics.mean(hs[h:h + 3]):.2f}")
