# -*- coding: utf-8 -*-
"""THI NGHIEM 50/50 + TU TINH THOI GIAN (08/12/2026, nguoi dung: "tang so test len 50/50, test bao lau thi tu tinh toan;
chu de nick moi can lau, chrome / cai linh tinh co khi nhanh").

- Chia nhom: nhom(ten, pid) = md5(ten-pid) chan → 'T' (thu), le → 'C' (doi chung). Moi thi nghiem 1 ten → cac thi nghiem
  chia DOC LAP nhau (cheo), chay cung luc tren cung nick van so duoc tung cai (thiet ke giai thua).
- Thoi gian: tu du lieu that (luot xem tung bai data/luot_xem, fl tung ngay data/sheet_tt_us/quet_*.jsonl) tach phuong sai
  GIUA nick va TRONG nick, tim so ngay it nhat de bat duoc hieu ung muc tieu (mac dinh +25%) voi 95% tin cay / 80% luc.
  Loai NHANH (chi so = view bai: Chrome, hashtag, CTA, gio dang, do dai): so ngay = do tre do (2 ngay de bai du 48h) + ngay gom bai.
  Loai CHAM (chi so = +fl/ngay hoac nick moi: chu de, kenh, nuoi, Chrome nick moi): + giai doan khoi dong nick moi 7 ngay.
- So: data/thi_nghiem/so_50_50.json. Ap dan: thang → 'ap_nua' (nua may) → so lai → 'ap_het'.
    py -X utf8 scripts/thi_nghiem.py                 # bang thoi gian tung loai + danh sach thi nghiem
    py -X utf8 scripts/thi_nghiem.py tinh nhanh 170  # so ngay cho loai nhanh, 170 nick/nhom
"""
import glob, hashlib, json, math, os, re, statistics as st, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8")
SO = os.path.join(DA, "data", "thi_nghiem", "so_50_50.json")
Z = 1.96 + 0.84          # 95% tin cay, 80% luc
LOAI = {"nhanh": dict(chi_so="view", tre=2, khoi_dong=0, it_nhat=3),
        "cham": dict(chi_so="fl", tre=1, khoi_dong=0, it_nhat=7),
        "nick_moi": dict(chi_so="fl", tre=1, khoi_dong=7, it_nhat=14)}


def nhom(ten, pid):
    return "T" if int(hashlib.md5(f"{ten}-{pid}".encode()).hexdigest(), 16) % 2 == 0 else "C"


def _tach(nhom_gia_tri):
    """{nick: [gia tri]} → (phuong sai giua nick, phuong sai trong nick, trung binh)."""
    ds = {k: v for k, v in nhom_gia_tri.items() if len(v) >= 2}
    trong = st.mean(st.variance(v) for v in ds.values())
    tb = [st.mean(v) for v in ds.values()]
    k_tb = st.mean(len(v) for v in ds.values())
    giua = max(st.variance(tb) - trong / k_tb, 0)
    return giua, trong, st.mean(tb)


def phuong_sai():
    """Uoc luong tu du lieu that. view: log(play+1) tung bai >= 48h. fl: +fl tung ngay (chenh 2 lan quet lien tiep)."""
    f = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)[-1]
    moc = time.time() - 48 * 3600; v = {}
    for d in open(f, encoding="utf-8"):
        x = json.loads(d)
        if x.get("ok"):
            v[x["pid"]] = [math.log((a.get("play") or 0) + 1) for a in x["video"] if (a.get("createTime") or 0) < moc][:30]
    q = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_[0-9]*.jsonl")), key=os.path.getmtime)[-8:]
    ngay = []
    for p in q:
        m = {}
        for l in open(p, encoding="utf-8"):
            try: d = json.loads(l)
            except ValueError: continue
            if d.get("fl") is not None: m[d["pid"]] = d["fl"]
        ngay.append(m)
    g = {}
    for a, b in zip(ngay, ngay[1:]):
        for pid in a.keys() & b.keys():
            if 0 <= b[pid] - a[pid] < 5000: g.setdefault(pid, []).append(math.log1p(b[pid] - a[pid]))
    return {"view": _tach(v), "fl": _tach(g), "bai_ngay": 1.6}


def so_ngay(loai, n, hieu_ung=0.25, ps=None):
    """So ngay it nhat de thay hieu ung `hieu_ung` (view: +25% luot xem; fl: +25% fl/ngay) voi n nick/nhom."""
    L = LOAI[loai]; ps = ps or phuong_sai()
    giua, trong, tb = ps[L["chi_so"]]
    d = math.log(1 + hieu_ung)   # ca view va fl deu o thang log → hieu ung tuong doi
    for ngay_gom in range(1, 61):
        k = ngay_gom * (ps["bai_ngay"] if L["chi_so"] == "view" else 1)
        # nick CU: so TRUOC/SAU trong cung nick (moc truoc = cung so ngay) → mat phuong sai giua nick
        # nick MOI: khong co moc truoc → so cheo 2 nhom, chiu ca phuong sai giua nick
        se2 = 2 * (2 * trong / k) / n if L["khoi_dong"] == 0 else 2 * (giua + trong / k) / n
        if Z * math.sqrt(se2) <= d:
            return max(L["it_nhat"], L["khoi_dong"] + L["tre"] + ngay_gom)
    return None   # khong du nick: hieu ung giua nick qua lon → tang n hoac chap nhan hieu ung lon hon


def doc_so():
    try: return json.load(open(SO, encoding="utf-8"))
    except (OSError, ValueError): return {"thi_nghiem": {}}


def luu_so(s):
    os.makedirs(os.path.dirname(SO), exist_ok=True)
    json.dump(s, open(SO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def dang_ky(ten, mo_ta, loai, pids, hieu_ung=0.25, trang_thai="dang_chay"):
    """Ghi 1 thi nghiem 50/50 vao so, tu tinh ngay so. → dict."""
    t = [p for p in pids if nhom(ten, p) == "T"]; c = [p for p in pids if nhom(ten, p) == "C"]
    n = so_ngay(loai, min(len(t), len(c)) or 1, hieu_ung)
    bd = time.strftime("%Y-%m-%d")
    so = time.strftime("%Y-%m-%d", time.localtime(time.time() + (n or 30) * 86400))
    s = doc_so(); s["thi_nghiem"][ten] = dict(mo_ta=mo_ta, loai=loai, bat_dau=bd, ngay_so=so, so_ngay=n, hieu_ung=hieu_ung,
                                               T=t, C=c, trang_thai=trang_thai, buoc_ap="thu_nghiem")
    luu_so(s); return s["thi_nghiem"][ten]


def main(a):
    ps = phuong_sai()
    if a[:1] == ["tinh"]:
        print(so_ngay(a[1], int(a[2]), float(a[3]) if len(a) > 3 else 0.25, ps), "ngày"); return
    gv, tv, mv = ps["view"]; gf, tf, mf = ps["fl"]
    print(f"Dữ liệu: view/bài TB {math.exp(mv):.0f} (lệch giữa nick {math.sqrt(gv):.2f}, trong nick {math.sqrt(tv):.2f} log) | "
          f"log(1+fl/ngày) TB {mf:.2f} (lệch giữa {math.sqrt(gf):.2f}, trong {math.sqrt(tf):.2f})")
    print("Số ngày cần (bắt hiệu ứng +25% / +50%):")
    for loai in LOAI:
        print(f"  {loai:9}", "  ".join(f"{n} nick/nhóm: {so_ngay(loai, n, 0.25, ps)}/{so_ngay(loai, n, 0.5, ps)}" for n in (30, 60, 170, 300)))
    print("  (nhanh/cham = nick cũ, so trước/sau trong cùng nick; nick_moi = so chéo 2 nhóm nick mới; None = không đủ nick)")
    for ten, t in doc_so()["thi_nghiem"].items():
        print(f"- {ten}: {t['loai']} T{len(t['T'])}/C{len(t['C'])} {t['bat_dau']}→{t['ngay_so']} ({t.get('so_ngay') or '?'} ngày) | {t['trang_thai']} | {t['mo_ta'][:60]}")


if __name__ == "__main__":
    main(sys.argv[1:])
