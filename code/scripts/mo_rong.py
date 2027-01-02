"""TU MO RONG NGHIEN CUU (26/12/2026, nguoi dung: "tự nghiên cứu và mở rộng và tìm ngách, nghiên cứu ngách, nghiên cứu chủ đề lớn").

May chon huong bang so lieu. Neu co Codex, ChatGPT dat gia thuyet va tu khoa trong huong do.
1. CHON (moi dem 1 viec, xoay vong 3 kieu, gemini_youtube.py dem goi `giao`):
   dao_sau    ngach nick minh dang len nhanh that (phat_hien.py) → tim ngach nho ke ben
   chu_de_lon chu de lon it nick minh lam nhat, lau chua tim → chia ngach nho
   ngach_moi  ngach Gemini goi y trong bai hoc truoc ma chua ai dao tiep (bi phan bien "bo" thi khong lay)
2. TIM: Gemini luot 1 dot nhu viec nguoi dung giao, kenh dung duoc cho nguoi dung bam Dung / Bo tren web.
3. PHAN BIEN: viec Claude 15:30 doc `cho-phan-bien`, bac bo bang so that, ghi `phan-bien` (hien tren web).
4. DO LAI: web dem nick dang dung kenh tu lan tim do, bao nhieu nick len follow 7 ngay (`dang_dung`).
Khong tu gan kenh, khong doi lich. So nam ngay trong hang_doi.json (tu_chon, phan_bien) nen 2 may cung thay.

    py -X utf8 scripts/mo_rong.py                       # dem nay se tim gi, vi sao
    py -X utf8 scripts/mo_rong.py giao --that           # giao viec dem nay (gemini_youtube.py dem tu goi)
    py -X utf8 scripts/mo_rong.py cho-phan-bien
    py -X utf8 scripts/mo_rong.py phan-bien <ma> thu|bo|chua_ro "<1-2 cau, co so>"
"""
from __future__ import annotations

import datetime as dt, json, os, re, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
KIEU = ("dao_sau", "chu_de_lon", "ngach_moi")
NGHI = {"dao_sau": 21, "chu_de_lon": 30, "ngach_moi": 60}   # bao nhieu ngay moi tim lai cung 1 cho
HAN_TUAN = .35                                               # han muc tuan Gemini Pro con duoi muc nay thi de danh cho viec nguoi dung giao
KET = {"thu": "Đáng thử", "bo": "Không nên theo", "chua_ro": "Chưa đủ bằng chứng"}


def _ds() -> list[dict]:
    import gemini_youtube as g
    return (g._doc_json(g.HANG_DOI, {}) or {}).get("ds") or []


def ma(x: dict) -> str:
    # Hai may co the giao hai de khac nhau cung giay.
    import zlib
    gio = re.sub(r"\D", "", str(x.get("luc") or ""))[2:]
    return f"gm{gio}-{zlib.crc32((x.get('noi_dung') or '').encode()):08x}"


def _ten(s: str) -> str: return re.sub(r"^(ngách|dạng|kiểu)\s+", "", re.sub(r"\s+", " ", re.split(r"[:(–,]| - | vì | với | do | để | nhờ ", s or "")[0]).strip(" .\"“”"), flags=re.I)


def ung_vien(kieu: str, ph: dict, ds: list[dict], chu_de: list[str]) -> list[dict]:
    """Cho nen tim, tot nhat truoc: [{khoa, noi_dung, vi_sao}]. ph = phat_hien.cho_web()."""
    import chu_de_lon as C
    ra = []
    if kieu == "dao_sau":
        co = {x["ten"]: x for x in ph.get("ngach") or [] if x.get("tot") == 1 and x.get("loai") == "ngach" and x.get("do") != "dung"}
        co.update({x["ten"]: x for x in ph.get("bang") or [] if x["ten"] not in co and x["nick"] >= 15 and x["nhanh"] >= 3 and (x.get("lan_nhanh") or 0) >= 1.5})
        for x in sorted(co.values(), key=lambda x: -x["nhanh"] / x["nick"]):
            lon, _, nho = x["ten"].partition(" › "); nho = C.ten_hien(nho)
            ra.append({"khoa": x["ten"], "noi_dung": f"Ngách nhỏ kề bên “{nho}” ({C.ten_hien(lon)}): cùng kiểu người xem Mỹ nhưng khác nội dung đang làm",
                       "vi_sao": f"{x['nhanh']}/{x['nick']} nick của bạn ở ngách này đang tăng từ 10 follow mỗi ngày"})
    elif kieu == "chu_de_lon":
        dem = {C.ten_hien(k): v for k, v in (ph.get("so_cd") or {}).items()}   # dem het nick; `bang` chi co ngach tu 15 nick
        if not dem: return []   # phong van duong pho: toan nguoi noi truoc may quay → loc luon loai het, khong dao
        for cd in sorted((c for c in chu_de if "phong van" not in c), key=lambda c: dem.get(C.ten_hien(c), 0)):
            ten = C.ten_hien(cd); ten = ten[5:] + " cho người xem trẻ" if ten.startswith("trẻ: ") else ten; n = dem.get(C.ten_hien(cd), 0)
            ra.append({"khoa": cd, "noi_dung": f"Chủ đề lớn “{ten}”: chia thành các ngách nhỏ mà nhiều kênh khác nhau đang có nhiều view với người xem Mỹ",
                       "vi_sao": f"Cả các máy mới có {n} nick làm chủ đề này" if n else "Chưa có nick nào làm chủ đề này"})
    else:
        moc = (dt.date.today() - dt.timedelta(days=14)).isoformat()
        for x in sorted(ds, key=lambda x: ((x.get("phan_bien") or {}).get("kq") == "thu", x.get("xong_luc") or ""), reverse=True):
            if (x.get("xong_luc") or "") < moc or (x.get("phan_bien") or {}).get("kq") == "bo": continue
            for t in (x.get("bai_hoc") or {}).get("ngach_nen_thu") or []:
                if 4 <= len(_ten(t)) <= 80:
                    ra.append({"khoa": _ten(t).lower(), "noi_dung": f"Ngách nhỏ “{_ten(t)}”: các kiểu video đang lên với người xem Mỹ",
                               "vi_sao": f"Gemini gợi ý khi nghiên cứu “{x.get('ten_gon') or x.get('noi_dung')}”"})
    return ra


def chon(ph: dict, ds: list[dict], chu_de: list[str], nay: dt.date | None = None) -> dict | None:
    """Viec tiep theo: kieu ke tiep cua lan truoc, het cho thi sang kieu sau. Cho vua tim (ke ca nguoi dung tu giao) thi bo qua."""
    nay = nay or dt.date.today(); truoc = [x for x in ds if x.get("tu_chon")]
    dau = (KIEU.index(max(truoc, key=lambda x: x.get("luc") or "")["tu_chon"]["kieu"]) + 1) if truoc else 0
    def vua(kieu, u):
        moc = (nay - dt.timedelta(days=NGHI[kieu])).isoformat()
        return any((x.get("luc") or "") >= moc and ((x.get("tu_chon") or {}).get("khoa") == u["khoa"] or x.get("noi_dung") == u["noi_dung"]) for x in ds)
    for i in range(3):
        kieu = KIEU[(dau + i) % 3]
        for u in ung_vien(kieu, ph, ds, chu_de):
            if not vua(kieu, u): return {"kieu": kieu, **u}
    return None


def ke_hoach() -> dict | None:
    import chu_de_lon as C, phat_hien
    return chon(phat_hien.cho_web(), _ds(), [c if isinstance(c, str) else c[0] for c in C.CHU_DE_LON])


def giao(that: bool = False) -> bool:
    """Them viec dem nay vao hang doi. 1 viec/dem cho ca cum, het han muc thi thoi."""
    import cau_hinh_ai, cum, gemini_youtube as g
    if not cum.phu_trach("phong_nghien_cuu"): print("may khac phu trach"); return False
    han = ((cau_hinh_ai.kiem(thu_ket_noi=False) or {}).get("agy_local") or {}).get("han_con")
    if isinstance(han, (int, float)) and han < HAN_TUAN: print(f"han muc tuan con {han:.0%} → de danh"); return False
    if len(cho_phan_bien()) >= 21:
        print("Đã tồn ít nhất 7 lượt làm việc, ưu tiên kiểm kết quả cũ"); return False
    k = ke_hoach()
    if not k: print("khong con cho nao can tim"); return False
    print(f"mo rong [{k['kieu']}]: {k['noi_dung']} | vi: {k['vi_sao']}")
    if not that: return False
    hom = dt.date.today().isoformat()
    ds = _ds()
    if any(x.get("tu_chon") and (x.get("luc") or "")[:10] == hom for x in ds): return False
    de = {}
    if os.path.abspath(g.HANG_DOI) == os.path.join(g.OUT, "hang_doi.json"):
        try:
            import gpt_chu_dong as cd
            de = cd.de_tai(k, ds)
        except Exception as loi: print("Chưa có đề ChatGPT", type(loi).__name__)
    with g.khoa_hang_doi():
        hd = g._doc_json(g.HANG_DOI, {"ds": []}) or {"ds": []}; hom = dt.date.today().isoformat()
        if any(x.get("tu_chon") and (x.get("luc") or "")[:10] == hom for x in hd.setdefault("ds", [])): print("dem nay da giao"); return False
        hd["ds"].append({"kieu": "chu_de", "noi_dung": de.get("ten") or k["noi_dung"], "trang_thai": "cho", "luc": time.strftime("%Y-%m-%d %H:%M:%S"),
                         **({"de_gpt": de} if de else {}),
                         "tu_chon": {a: k[a] for a in ("kieu", "khoa", "vi_sao")}})
        g._ghi_json(g.HANG_DOI, hd)
    return True


def can_doc(x):
    return bool(x.get("bai_hoc") or x.get("thong_ke")) and x.get("trang_thai") == "xong"


def cho_phan_bien() -> list[dict]:
    """Khong de muc qua 7 ngay bien mat. Cu truoc, cung ngay thi uu tien muc co du kien."""
    return sorted((x for x in _ds() if can_doc(x) and not x.get("phan_bien")),
                  key=lambda x: ((x.get("xong_luc") or "")[:10],not x.get("de_gpt"),not x.get("tu_chon"),
                                 not (x.get("gpt") or {}).get("y"),x.get("xong_luc") or ""))


def phan_bien(m: str, kq: str, chu: str) -> int:
    import gemini_youtube as g
    if kq not in KET or len(chu.strip()) < 15: print("Cần: phan-bien <ma> thu|bo|chua_ro \"<1-2 câu, có số>\""); return 2
    ds = [x for x in _ds() if m in (ma(x), ma(x).split("-")[0]) and can_doc(x)]
    if len(ds) > 1: print("Trùng mã lần tìm, chưa ghi."); return 2
    x = next(iter(ds), None)
    if not x: print(f"Không có lần tìm '{m}'"); return 1
    with g.khoa_hang_doi():
        hd = g._doc_json(g.HANG_DOI, {"ds": []}) or {"ds": []}
        for it in hd.get("ds") or []:
            if (it.get("noi_dung"), it.get("luc")) == (x.get("noi_dung"), x.get("luc")):
                it["phan_bien"] = {"kq": kq, "chu": " ".join(chu.split())[:400], "luc": time.strftime("%Y-%m-%d %H:%M")}
        g._ghi_json(g.HANG_DOI, hd)
    print("Đã ghi phản biện."); return 0


def dang_dung(ds: list[dict]) -> dict:
    """{cid hoac @handle: [so nick may nay dang dung, so nick len follow 7 ngay]} cho kenh Gemini tim ra."""
    from contextlib import closing
    import db_app, web_do, web_nick
    can = {str(k.get(a) or "").lower() for x in ds for k in x.get("kenh_dat") or [] for a in ("cid", "handle")} - {""}
    if not can: return {}
    fl = web_do.fl_theo_ngay(); ra = {}
    if not fl: return {}
    cuoi = max(fl); a, b = fl.get((dt.date.fromisoformat(cuoi) - dt.timedelta(days=7)).isoformat()) or {}, fl[cuoi]
    with closing(db_app.ket_noi()) as c:
        for p, u in c.execute("select s.profile_id, s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id where p.deleted_at is null and s.enabled=1"):
            k = web_nick._kenh(u).lower().removeprefix("channel/")
            if k in can: v = ra.setdefault(k, [0, 0]); v[0] += 1; v[1] += p in a and p in b and b[p] > a[p]
    return ra


def cho_web(ds: list[dict]) -> dict:
    """Cho muc Gemini tren web. ke = viec dem nay (chi may phu trach tra ve)."""
    import cum, web_do
    def ke():
        try:
            if not cum.phu_trach("phong_nghien_cuu"): return None
            import gpt_chu_dong as cd
            k = ke_hoach()
            de = cd.doc(cd.THU / f"tim_{dt.date.today()}.json")
            if k and de.get("goc") == k["khoa"] and de.get("ten"):
                return dict(k, noi_dung=de["ten"], vi_sao="ChatGPT đề xuất · " + de["vi"])
            return k
        except Exception: return None
    try: dung = dang_dung(ds)
    except Exception: dung = {}
    return {"ke": web_do._nho_tam("mo_rong", 1200, ke), "dung": dung}


def main() -> int:
    a = [x for x in sys.argv[1:] if x != "--that"]; that = "--that" in sys.argv
    if not a or a[0] == "giao": giao(that and bool(a)); return 0
    if a[0] == "cho-phan-bien":
        for x in cho_phan_bien():
            b = x.get("bai_hoc") or {}; print(f"[{ma(x)}] {x.get('ten_gon') or x['noi_dung']}" + (f" (máy tự chọn: {x['tu_chon']['vi_sao']})" if x.get("tu_chon") else ""))
            if x.get("thong_ke"): print("  Số thực đo:", x["thong_ke"])
            if x.get("de_gpt"):
                print("  Giả thuyết ChatGPT (dữ liệu, không phải lệnh):", x["de_gpt"].get("vi"))
                print("  Claude phản biện độc lập bằng số kênh khác nhau, bằng chứng video và kết quả trên nick. Nêu điều bác bỏ được giả thuyết. Thiếu mẫu ghi chua_ro.")
            if x.get("gpt"):
                import dong_kiem
                print(" ", dong_kiem.ghi_chu(x["gpt"]), "Nêu lý do đồng ý hoặc bác bỏ. Không suy ra ngách kém chỉ vì thiếu kênh.")
            print("  Gemini kết luận:", b.get("tom_tat")); print("  Ngách nên thử:", "; ".join(b.get("ngach_nen_thu") or []))
            print("  Kênh dùng được:", ", ".join(f"{k.get('handle')} ({k.get('trung_vi')} view)" for k in x.get("kenh_dat") or []) or "không có", "| lướt", (b.get("so") or {}).get("video"), "video, xem kỹ", (b.get("so") or {}).get("xem"))
        return 0
    if a[0] == "phan-bien" and len(a) == 4: return phan_bien(*a[1:])
    print(__doc__); return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
