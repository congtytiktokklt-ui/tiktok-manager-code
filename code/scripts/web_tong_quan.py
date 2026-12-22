"""TAB TONG QUAN + GIAI THICH cho web bang dieu khien (04/12/2026).

Ve tu data/cong_ty/so_lieu.json (scripts/cong_ty.py ghi moi gio). CHI DOC.
Muc tieu: nguoi khong biet code mo ra hieu ngay — tom tat bang loi, the so lon co giai thich,
bieu do 2 cai rieng (khong 2 truc), bang chi tiet o duoi.
Dung chung cho web localhost (web_bang.py) va ban web tinh Cloudflare (xuat_web_tinh.py).
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP_SO_LIEU = os.path.join(DA, "data", "cong_ty", "so_lieu.json")
MUC_TIEU_NICK = 10000   # muc tieu cong ty (bo nho 01/12): 10k nick

# Ten de doc cua task Windows "TiktokManager - <ten>" (dung o web_bang + Tong quan)
import web_lich as _wl
TEN_TASK = _wl.ten_hien()   # 22/12: ten de doc nam o tac_vu_cum.json ('hien'), khong chep tay o day nua


def e(s) -> str:
    return html.escape(str(s), quote=True)


import re as _re
_KY_THUAT = _re.compile(r"\s*\((?=[^()]*(?:\.py|\.jsonl?|\.md|\.txt|scripts/|data/|tasks/|py -X|--that|_tt\b))[^()]*\)")
_DUONG_DAN = _re.compile(r"\bpy -X utf8 \S+(?: --?[\w-]+)*|(?:[A-Za-z]:\\|/c/)[^\s,;)]*|(?:scripts|data|tasks|tai_lieu)/[\w./*<>-]+"
                         r"|(?:\bfile\s+)?\b[\w-]*\.(?:py|jsonl?|md|txt)\b(?: --?[\w-]+)*")
_TEN_MA = _re.compile(r"(?<![@\w.])(?:task\s+)?[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b|(?<![@\w.])(?:task\s+)?[a-z0-9]+(?:-[a-z0-9]+){2,}\b")


_LOI_DE_HIEU = [
    (r"Không thể tải video|tải trực tiếp|yt-dlp|Lỗi tải video", "Không tải được video từ YouTube (proxy YouTube / kênh chặn)"),
    (r"File local không tồn tại|File video mất|render lỗi", "File video tải về bị mất hoặc dựng lỗi trước khi đăng"),
    (r"Chuẩn bị upload", "Lỗi lúc chuẩn bị đăng (app không nói lý do)"),
    (r"error decoding response body|không phải JSON", "TikTok trả lời hỏng lúc đăng (mạng chập chờn)"),
    (r"timeout|timed out|chập chờn|SendRequest|ECONN", "Mạng hoặc proxy của nick chập chờn"),
    (r"proxy authorization|tunne|connect error|407|Proxy die", "Proxy của nick từ chối kết nối (lỗi 407)"),
    (r"Login expired|phiên đăng nhập", "Nick bị văng đăng nhập"),
    (r"Kiểm tra phiên", "Không kiểm tra được đăng nhập của nick"),
]


def loi_de_hieu(t) -> str:
    """06/12: doi thong bao loi ky thuat cua app sang loi de hieu; khong khop mau thi loc bang de_hieu."""
    for mau, loi in _LOI_DE_HIEU:
        if _re.search(mau, str(t or ""), _re.I): return loi
    return de_hieu(t)


def gom_loi(ds) -> list[tuple[str, int]]:
    """[(loi tho, so)] → gop theo cau de hieu, nhieu nhat truoc (22/12: truoc hien 5 dong 'Khac: Kiem tra phien...' cung 1 nguyen nhan)."""
    d = {}
    for k, v in ds:
        t = loi_de_hieu(_re.sub(r"^Khác:\s*", "", str(k))); d[t] = d.get(t, 0) + v
    return sorted(d.items(), key=lambda x: -x[1])


_DAU_CHU_DE = {"ao thuat - mo hinh": "ảo thuật, mô hình", "chua ro": "chưa rõ", "cong viec nguy hiem - nghe la": "công việc nguy hiểm, nghề lạ",
    "do kim loai - san kho bau": "dò kim loại, săn kho báu", "dong vat hoang da - san moi": "động vật hoang dã", "du lich - kham pha": "du lịch, khám phá",
    "game vui": "game vui", "hai - fail": "hài, fail", "hang khong - may bay": "hàng không, máy bay", "hoat hinh 3D ke chuyen": "hoạt hình 3D kể chuyện",
    "hoat hinh giai thich": "hoạt hình giải thích", "in 3D - che tao": "in 3D, chế tạo", "khac": "khác", "khoa hoc - su that": "khoa học, sự thật",
    "kinh hien vi - sieu nho": "kính hiển vi, siêu nhỏ", "lich su - chuyen xua": "lịch sử, chuyện xưa", "may cong trinh - xay dung": "máy công trình, xây dựng",
    "me va be": "mẹ và bé", "meo vat - DIY": "mẹo vặt, DIY", "nau an - cong thuc": "nấu ăn, công thức", "nau an short - asmr": "nấu ăn ngắn, ASMR",
    "nha cua - xay dung": "nhà cửa, xây dựng", "nha may - san xuat": "nhà máy, sản xuất", "noi that - nha nho am cung": "nội thất, nhà nhỏ ấm cúng",
    "pov - goc nhin thu nhat": "góc nhìn thứ nhất", "quan su - chien tranh": "quân sự, chiến tranh", "ren - thu cong": "rèn, thủ công",
    "satisfying - phuc hoi": "satisfying, phục hồi", "su that gay soc - lam tuong": "sự thật gây sốc, lầm tưởng", "tau bien - dai duong": "tàu biển, đại dương",
    "the hinh - suc khoe": "thể hình, sức khỏe", "the thao - ky nang": "thể thao, kỹ năng", "thi nghiem - cai nao thang": "thí nghiệm, cái nào thắng",
    "thien nhien - sinh ton": "thiên nhiên, sinh tồn", "thu cung - dong vat": "thú cưng, động vật", "trang trai - nong trai": "trang trại",
    "tre gaming": "trẻ: game", "tre gym - calisthenics": "trẻ: gym", "tre nhay": "trẻ: nhảy", "tre phong van duong pho": "trẻ: phỏng vấn đường phố",
    "tre prank - troll": "trẻ: chơi khăm", "tre thu thach": "trẻ: thử thách", "ve - nghe thuat": "vẽ, nghệ thuật", "xe - may moc": "xe, máy móc",
    "xep hang - ai hon ai": "xếp hạng, ai hơn ai", "xep hang - quiz": "xếp hạng, đố vui"}


def chu_de_dep(s) -> str:
    """'meo vat - DIY (thử: dang_thu)' → 'mẹo vặt, DIY (đang thử)'. Ten la giu nguyen."""
    m = _re.match(r"^(.*?)(?: \(thử: (\w+)\))?$", str(s or "")); duoi = {"dang_thu": " (đang thử)", "bo": " (đã bỏ)"}.get(m.group(2) or "", "")
    return _DAU_CHU_DE.get(m.group(1), m.group(1)) + (duoi if m.group(2) in ("dang_thu", "bo") else f" (thử: {m.group(2)})" if m.group(2) else "")


def de_hieu(s) -> str:
    """06/12: chu cho NGUOI DUNG (khong biet code): bo ten script/duong dan file/lenh, doi list Python ['#1=8', 2] -> '#1=8, #2'.
    Tra ve chuoi THO (chua escape) — goi e(de_hieu(x)) khi in HTML."""
    s = str(s or "")
    s = _KY_THUAT.sub("", s)
    s = _re.sub(r"\[((?:\s*'?#?\w+(?:[=(][^,'\]]*)?'?\s*,?)+)\]", lambda m: ", ".join(
        ("#" + x if x.isdigit() else x) for x in (y.strip(" '") for y in m.group(1).split(",")) if x), s)
    s = _DUONG_DAN.sub("", s)
    s = _TEN_MA.sub(lambda m: _re.sub(r"^task\s+", "việc ", m.group(0)).replace("_", " ").replace("-", " "), s)
    s = _re.sub(r"(?:\s*\+\s*)+(?=[,.;:])|(?:Hoàn tác|Lệnh|Chạy)\s*:\s*(?=[.;]|$)", "", s)
    s = _re.sub(r"\(\s+", "(", _re.sub(r"\s+(?:trong|ở|tại)(?=[,.;])", "", s))
    s = _re.sub(r":\s*,", ":", s)
    s = _re.sub(r"\s+([,.;→)])", r"\1", _re.sub(r"\(\s*\)", "", s))
    return _re.sub(r"\s{2,}", " ", s).strip(" ;,")


def so2(n) -> str:
    """2 so le (follower/nick/ngay, fl/1k view thuong < 1 nen so() 1 so le lam mat y nghia)."""
    return "–" if n is None else f"{n:.2f}".replace(".", ",")


def so(n, dau=False) -> str:
    """4800 → '4.800' (kieu Viet); dau=True → '+1.103'."""
    if n is None: return "—"
    if isinstance(n, float) and not n.is_integer(): t = f"{n:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    else: t = f"{int(n):,}".replace(",", ".")
    return ("+" + t if dau and n > 0 else t)


def pct(a, b) -> float:
    return 100.0 * a / b if b else 0.0


def doc_so_lieu() -> dict | None:
    try:
        with open(TEP_SO_LIEU, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None


# ---------- bieu do SVG (1 chuoi / 1 bieu do, hover = <title>) ----------
def bieu_do_cot(ds: list[tuple[str, float]], ten: str, dau=False) -> str:
    """Cot tron dau 4px, cach nhau 2px, nhan ngay duoi, so tren cot cao nhat + cot cuoi."""
    if not ds: return '<div class="trong">Chưa đủ dữ liệu</div>'
    W, H, tr, du = 640, 190, 22, 22   # rong, cao, le tren, le duoi (nhan ngay)
    mx = max([abs(v) for _, v in ds] + [1])
    n = len(ds); buoc = W / n; rong = max(4, buoc - 6)
    i_max = max(range(n), key=lambda i: ds[i][1])
    cot = []
    for i, (nhan, v) in enumerate(ds):
        h = max(2, (H - tr - du) * max(v, 0) / mx)
        x = i * buoc + (buoc - rong) / 2; y = H - du - h
        hien = i in (i_max, n - 1)
        cot.append(f'<g class="cot-g"><title>{e(nhan)}: {so(v, dau)}</title>'
                   f'<rect x="{x:.1f}" y="{tr - 6}" width="{buoc - 1:.1f}" height="{H - tr:.0f}" class="vung-cham"/>'
                   f'<path d="M{x:.1f},{H - du} v{-(h - 4):.1f} q0,-4 4,-4 h{rong - 8:.1f} q4,0 4,4 v{h - 4:.1f} z" class="cot-ve"/>'
                   + (f'<text x="{x + rong / 2:.1f}" y="{y - 5:.1f}" class="so-cot">{so(v, dau)}</text>' if hien else "")
                   + (f'<text x="{x + rong / 2:.1f}" y="{H - 6}" class="nhan-truc">{e(nhan)}</text>' if n <= 16 or i % 2 == (n - 1) % 2 else "")
                   + "</g>")
    return (f'<svg viewBox="0 0 {W} {H}" class="bieu" role="img" aria-label="{e(ten)}">'
            f'<line x1="0" x2="{W}" y1="{H - du}" y2="{H - du}" class="truc"/>{"".join(cot)}</svg>')


def bieu_do_duong(ds: list[tuple[str, float]], ten: str) -> str:
    if len(ds) < 2: return '<div class="trong">Chưa đủ dữ liệu</div>'
    W, H, tr, du, trai = 640, 190, 22, 22, 8
    vs = [v for _, v in ds]; lo, hi = 0, max(vs) * 1.08 or 1
    n = len(ds)
    X = lambda i: trai + (W - 2 * trai) * i / (n - 1)
    Y = lambda v: H - du - (H - tr - du) * (v - lo) / (hi - lo)
    duong = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vs))
    vung = duong + f" L{X(n - 1):.1f},{H - du} L{X(0):.1f},{H - du} Z"
    diem = "".join(f'<g class="cot-g"><title>{e(nh)}: {so(v)} follower</title>'
                   f'<rect x="{X(i) - (W / n) / 2:.1f}" y="0" width="{W / n:.1f}" height="{H}" class="vung-cham"/>'
                   f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="{5 if i == n - 1 else 3.5}" class="diem"/></g>' for i, (nh, v) in enumerate(ds))
    nhan = "".join(f'<text x="{X(i):.1f}" y="{H - 6}" class="nhan-truc">{e(nh)}</text>'
                   for i, (nh, _) in enumerate(ds) if n <= 16 or i % 2 == (n - 1) % 2)
    luoi = "".join(f'<line x1="0" x2="{W}" y1="{Y(hi * k / 4):.1f}" y2="{Y(hi * k / 4):.1f}" class="luoi"/>'
                   f'<text x="2" y="{Y(hi * k / 4) - 3:.1f}" class="nhan-truc trai">{so(round(hi * k / 4))}</text>' for k in (2, 4))
    return (f'<svg viewBox="0 0 {W} {H}" class="bieu" role="img" aria-label="{e(ten)}">{luoi}'
            f'<line x1="0" x2="{W}" y1="{H - du}" y2="{H - du}" class="truc"/>'
            f'<path d="{vung}" class="vung-ve"/><path d="{duong}" class="duong-ve"/>{diem}{nhan}'
            f'<text x="{X(n - 1) - 8:.1f}" y="{Y(vs[-1]) - 10:.1f}" class="so-cot phai">{so(vs[-1])}</text></svg>')


# ---------- the nho ----------
def thanh(gt, toi_da, lop="") -> str:
    w = max(1.5, min(100, pct(gt, toi_da))) if gt else 0
    return f'<span class="thanh"><i class="{lop}" style="width:{w:.1f}%"></i></span>'


def the_so(nhan, gia_tri, phu="", giai_thich="", lop="") -> str:
    # 07/12: giai thich an san, cham/bam vao the moi hien (dien thoai: 6 the dai ca man hinh vi chu giai thich)
    bam = ' tabindex="0" role="button" aria-expanded="false"' if giai_thich else ""   # JS (web_bang) bat bam / Enter
    return (f'<div class="the-so {lop}{" co-gt" if giai_thich else ""}"{bam}><span class="nhan-so">{nhan}</span><b>{gia_tri}</b>'
            f'{f"<small>{phu}</small>" if phu else ""}{f"<p class=gt>{giai_thich}</p>" if giai_thich else ""}</div>')


def bang(dau_cot: list[str], dong: list[list], so_cot: set[int] = frozenset()) -> str:
    th = "".join(f'<th class="{"so" if i in so_cot else ""}">{e(h)}</th>' for i, h in enumerate(dau_cot))
    tb = "".join("<tr>" + "".join(f'<td class="{"so" if i in so_cot else ""}">{o}</td>' for i, o in enumerate(r)) + "</tr>" for r in dong)
    return f'<div class="cuon"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'


DEN_CHU = {"🟢": ("tot", "Ổn"), "🟡": ("canh", "Để ý"), "🔴": ("xau", "Cần xử lý"), "⚪": ("xam", "Chưa có số")}
GIAI_THICH_PHONG = {
    "Tăng trưởng": "Follower tăng nhanh hay chậm so với tuần trước.",
    "Thành phẩm": "Số nick đã đủ 1.000 follower (bán được / mở giỏ hàng) và sắp đủ.",
    "Vận hành đăng": "Tỷ lệ bài đăng lỗi trong 24 giờ. Dưới 8% là bình thường.",
    "Kiểm định": "Video bị TikTok bóp (giới hạn view), video viral, nick chết.",
    "Mua hàng / Kho": "Số profile trống còn trong kho để gắn acc mới.",
    "Sức chứa máy": "Máy còn chạy thêm được bao nhiêu nick (lịch, RAM, ổ cứng).",
    "Nhân viên (script)": "Các việc máy tự chạy theo giờ có chạy đúng không.",
}


def nick(x: dict) -> str:
    t = (x.get("nick") or "").strip()
    return f'<b>#{x.get("pid")}</b> <span class="mo">@{e(t)}</span>' if t else f'<b>#{x.get("pid")}</b>'


def tom_tat_bang_loi(s: dict, cho: dict) -> tuple[str, str, list[str]]:
    """(lop mau, tieu de, cac cau) — 'cau chuyen 30 giay' bang tieng Viet de hieu."""
    h = s["hom"]; cau = []
    tg, tb = h.get("tang_fl_tb_nick"), s.get("tb_truoc")
    so_sanh = ""
    if tg is not None and tb:
        d = pct(tg - tb, tb)
        so_sanh = f" — {'nhanh hơn' if d >= 0 else 'chậm hơn'} trung bình 7 ngày trước {abs(d):.0f}%"
    cau.append(f"📈 Hôm qua cả công ty tăng <b>{so(h.get('tang_fl_1n'), True)} follower</b> "
               f"(trung bình {so(tg)}/nick){so_sanh}. Tổng hiện có <b>{so(h.get('tong_fl'))}</b> follower trên {so(h.get('nick_doc'))} nick.")
    gan = (s.get("sap_1k") or [None])[0]
    if h.get("du_gio_hang"): cau.append(f"🏆 Đã có <b>{h['du_gio_hang']} nick đủ 1.000 follower</b> (bán được / mở giỏ hàng).")
    else: cau.append("🎯 Chưa có nick nào đủ 1.000 follower.")
    if gan: cau.append(f"⏳ Gần nhất: {nick(gan)} có {so(gan['fl'])} follower, tăng ~{so(gan['toc'])}/ngày → còn khoảng <b>{gan['con_ngay']} ngày</b>. "
                       f"Tổng cộng {h.get('sap_1k_30n') or len(s['sap_1k'])} nick dự kiến chạm 1k trong 30 ngày.")
    ok, loi = h.get("ok24") or 0, h.get("loi24") or 0
    tl = pct(loi, ok + loi)
    # 05/12: them 3 gio gan nhat — 24h cao vi su co da qua thi noi ro "da on lai", khoi bao dong gia
    o3, l3 = h.get("ok3"), h.get("loi3")
    tl3 = pct(l3 or 0, (o3 or 0) + (l3 or 0)) if (o3 or l3) else None
    if tl >= 8 and tl3 is not None and tl3 < 8:
        duoi = f"cao vì sự cố đã qua; <b>3 giờ gần nhất đã ổn lại</b> ({so(o3)} OK / {so(l3)} lỗi)."
    else:
        duoi = ("bình thường." if tl < 8 else ("hơi cao, đang theo dõi." if tl < 15 else "<b>cao, cần xem mục Lỗi đăng</b>."))
        if tl3 is not None and tl >= 8: duoi += f" 3 giờ gần nhất: {so(o3)} OK / {so(l3)} lỗi."
    cau.append(f"📤 24 giờ qua đăng <b>{so(ok)} bài thành công</b>, {so(loi)} bài lỗi ({tl:.0f}%) — " + duoi)
    loi_nv = [t for t in s.get("nhan_vien", []) if str(t.get("ket_qua", "")).startswith("LỖI")]
    if loi_nv: cau.append("⚠️ Việc máy tự chạy bị lỗi: " + ", ".join(f"<b>{e(TEN_TASK.get(t['ten'], t['ten']))}</b> ({e(t['ket_qua'])})" for t in loi_nv)
                          + '. <a class="lk" href="#lich" data-t="lich">Xem lịch tự động →</a>')
    # 07/12: nut bam thay cho "(xem tab Hom nay)" — dien thoai bam 1 lan la toi
    cau.append(f'🙋 Cần bạn quyết <b>{len(cho)} việc</b>. <a class="nut nut-chinh" href="#homnay" data-t="homnay">Xem và quyết →</a>' if cho else "🙋 Không có việc nào cần bạn quyết.")
    dens = [p["den"] for p in s.get("phong", [])]
    if "🔴" in dens or cho: return "xau" if "🔴" in dens else "canh", ("Có việc cần để ý" if not cho else "Có việc chờ bạn"), cau
    if "🟡" in dens: return "canh", "Mọi việc đang chạy, có vài chỗ để ý", cau
    return "tot", "Mọi thứ đang ổn", cau


def tab_tong_quan(cho: dict | None = None) -> str | None:
    s = doc_so_lieu()
    if not s: return None
    cho = cho or {}
    h = s["hom"]; ls = s.get("lich_su", [])
    lop, tieu_de, cau = tom_tat_bang_loi(s, cho)
    try:
        tuoi = (dt.datetime.now() - dt.datetime.strptime(s["luc"], "%Y-%m-%d %H:%M")).total_seconds() / 60
        cu = f'<span class="nhan vang">số liệu cũ {tuoi / 60:.0f} giờ</span>' if tuoi > 120 else ""
    except (KeyError, ValueError): cu = ""
    hero = (f'<div class="khoi hero {lop}"><div class="hero-dau"><span class="cham"></span><h2>{tieu_de}</h2>{cu}</div>'
            f'<ul class="cau">{"".join(f"<li>{c}</li>" for c in cau)}</ul>'
            f'<small class="mo">Follower quét ngày {e(s.get("ngay_quet", "")[8:])}/{e(s.get("ngay_quet", "")[5:7])} · bảng tính lúc {e(s["luc"][11:])}</small></div>')

    # the so lon
    truoc = ls[-2] if len(ls) >= 2 else {}
    d_fl = h.get("tong_fl", 0) - truoc.get("tong_fl", h.get("tong_fl", 0))
    tl_ok = 100 - pct(h.get("loi24") or 0, (h.get("ok24") or 0) + (h.get("loi24") or 0))
    # 10/12: follower / 1.000 view (bang_trach_nhiem.py ghi data/trach_nhiem/<ddmm>.json) — chi so FL thu 2 sau +fl/ngay
    fl1k_txt, fl1k_phu = "–", "chưa có bảng chấm hôm nay"
    try:
        import glob as _g
        _f = max(_g.glob(os.path.join(DA, "data", "trach_nhiem", "[0-9][0-9][0-9][0-9].json")), key=os.path.getmtime)
        with open(_f, encoding="utf-8") as f_: tn_ = json.load(f_)
        if (tn_.get("so") or {}).get("fl_1k") is not None:
            fl1k_txt = so2(tn_["so"]["fl_1k"]); fl1k_phu = f'mục tiêu ≥0,35 · mẫu {so(((tn_.get("chi_tiet") or {}).get("mau") or {}).get("fl_1k"))} nick trưởng thành'
    except (OSError, ValueError, KeyError): pass
    the = "".join([
        the_so("👥 Tổng follower", so(h.get("tong_fl")), f"{so(d_fl, True)} so với lần quét trước (cả nick mới/bỏ)", "Cộng follower của mọi nick đang nuôi (không tính nick đã bán)."),
        the_so("📈 Tăng hôm qua", so(h.get("tang_fl_1n"), True), f"TB {so(h.get('tang_fl_tb_nick'))}/nick · tuần trước {so(s.get('tb_truoc'))}", "Follower mới trong 1 ngày, giữa 2 lần quét sáng."),
        the_so("💬 Follower / 1.000 view", fl1k_txt, fl1k_phu, "Cứ 1.000 lượt xem thì được bao nhiêu follower. Mục tiêu ≥0,35. Số này cho biết video có làm người xem muốn theo dõi không, khác với việc có nhiều view."),
        the_so("🏆 Nick đủ 1.000 fl", so(h.get("du_gio_hang")), f"{so(h.get('sap_1k_30n'))} nick sắp đủ (≤30 ngày)", "Đủ 1k follower = mở giỏ hàng / bán được. Đây là thành phẩm của công ty.", "noi"),
        the_so("📤 Đăng bài 24h", f"{tl_ok:.0f}% OK", f"{so(h.get('ok24'))} thành công · {so(h.get('loi24'))} lỗi" + (f" · 3h: {so(h.get('loi3'))} lỗi" if h.get('ok3') is not None else ""), "Tỷ lệ bài đăng thành công. Trên 92% là tốt."),
        the_so("👁 View trung vị", so(h.get("view_tv")), f"{so(h.get('viral_7n'))} video ≥10k view (7 ngày)", "Một video ở giữa (sau ≥24h) có bao nhiêu view. Viral = video từ 10.000 view."),
        the_so("🚫 Video bị bóp", f"{so(h.get('ty_bop'))}%" if h.get("ty_bop") is not None else "chưa rõ", f"{so(h.get('nick_chet'))} nick chết · {so(h.get('dung_yen'))} nick đứng yên", "TikTok giới hạn view. Dưới 15% là bình thường."),
    ])
    # muc tieu
    bl = h.get("bat_lich") or 0; tran = s.get("tran") or 0
    tm = s.get("tran_may") or {}
    tran_chu = "Trần = ước tính số nick tối đa theo sức máy (CPU, RAM, ổ đĩa), không tính Nord và proxy."
    if tm.get("phan"):
        tran_chu += " " + " · ".join(f"{e(k)} chịu {so(v)}" for k, v in tm["phan"].items()) + f' nick; vướng trước ở {e(tm.get("vuong", ""))}.'
    muc_tieu = (f'<div class="khoi"><h2>🎯 Tiến tới mục tiêu</h2>'
                f'<div class="mt"><span>Nick đang chạy lịch</span>{thanh(bl, MUC_TIEU_NICK)}<b>{so(bl)} / {so(MUC_TIEU_NICK)}</b></div>'
                f'<div class="mt"><span>Sức chứa máy này (trần)</span>{thanh(bl, tran, "vang" if pct(bl, tran) > 70 else "")}<b>{so(bl)} / {so(tran)}</b></div>'
                f'<div class="mt"><span>Nick đủ 1.000 follower</span>{thanh(h.get("du_gio_hang"), max(bl, 1), "noi")}<b>{so(h.get("du_gio_hang"))}</b></div>'
                f'<div class="mt"><span>Nick đủ 10.000 (Creator Rewards)</span>{thanh(h.get("du_cr"), max(bl, 1), "noi")}<b>{so(h.get("du_cr"))}</b></div>'
                f'<p class="gt">{tran_chu} RAM {so(h.get("ram_pct"))}% · ổ trống {so(h.get("o_trong_gb"))} GB · {so(s.get("kho"))} profile trống trong kho.</p></div>')
    # bieu do
    ls14 = [x for x in ls if not x.get("bu") or x.get("tong_fl")][-14:]
    nh = lambda x: f'{x["ngay"][8:]}/{x["ngay"][5:7]}'
    bd = (f'<div class="luoi2"><div class="khoi"><h2>Tổng follower theo ngày</h2>{bieu_do_duong([(nh(x), x.get("tong_fl") or 0) for x in ls14], "Tổng follower theo ngày")}'
          f'<p class="gt">Chạm vào điểm (hoặc rê chuột) để xem số từng ngày.</p></div>'
          f'<div class="khoi"><h2>Follower tăng mỗi ngày</h2>{bieu_do_cot([(nh(x), x.get("tang_fl_1n") or 0) for x in ls14[1:]], "Follower tăng mỗi ngày", True)}'
          f'<p class="gt">Mỗi cột = số follower mới của cả công ty trong ngày đó.</p></div></div>')
    # den cac phong
    phong = "".join(
        f'<div class="phong {DEN_CHU.get(p["den"], DEN_CHU["⚪"])[0]}"><span class="cham"></span><div><b>{e(p["ten"])}</b> '
        f'<span class="nhan-den">{DEN_CHU.get(p["den"], DEN_CHU["⚪"])[1]}</span><br>{e(p["mo_ta"])}'
        f'<small>{e(GIAI_THICH_PHONG.get(p["ten"], ""))}</small></div></div>' for p in s.get("phong", []))
    # pheu
    pheu = s.get("pheu", []); mx = max([x["so"] for x in pheu] + [1])
    the_pheu = "".join(f'<div class="mt"><span>{e(x["moc"])}</span>{thanh(x["so"], mx, "noi" if i >= 4 else "")}<b>{so(x["so"])}</b></div>' for i, x in enumerate(pheu))
    # bang
    top = bang(["Nick", "Chủ đề", "Tăng", "Follower"], [[nick(x), e(chu_de_dep(x["chu_de"])), so(x["tang"], True), so(x["fl"])] for x in s.get("top_tang", [])], {2, 3})
    sap = bang(["Nick", "Follower", "Tăng/ngày", "Còn ~ngày"], [[nick(x), so(x["fl"]), so(x["toc"]), f'<b>{x["con_ngay"]}</b>'] for x in s.get("sap_1k", [])], {1, 2, 3}) \
        if s.get("sap_1k") else '<div class="trong">Chưa có nick nào sắp đủ trong 30 ngày</div>'
    cds = s.get("chu_de", []); mxc = max([x.get("tang1_tb") or 0 for x in cds] + [1])
    chu_de = bang(["Chủ đề", "Nick gắn kênh", "Nick có số fl", "Follower tăng / nick / ngày", "Follower (trung vị)", "View cao nhất (trung vị)"],
                  [[e(chu_de_dep(x["chu_de"])), so(x.get("so_gan", x["so"])), so(x["so"]), f'<span class="o-thanh">{thanh(x.get("tang1_tb") or 0, mxc)}<b>{so(x.get("tang1_tb"))}</b></span>', so(x.get("fl_tv")), so(x.get("view_max_tv"))] for x in cds], {1, 2, 4, 5})
    vid = bang(["Nick", "View", "Nội dung"], [[f'<b>#{x["pid"]}</b>', so(x["view"]), e(x["noi_dung"])] for x in s.get("top_video", [])], {1})
    loi = bang(["Loại lỗi", "Số bài"], [[e(k), so(v)] for k, v in gom_loi(s.get("loi_dang", []))], {1}) if s.get("loi_dang") else '<div class="trong">Không có lỗi 🎉</div>'
    tuoi_n = bang(["Tuổi nick", "Số nick", "Follower (trung vị)", "Tăng/ngày"], [[e(x["tuoi"]), so(x["so"]), so(x["fl_tv"]), so(x.get("tang1_tb"))] for x in s.get("theo_tuoi", [])], {1, 2, 3})
    tn = "".join(f"<li>{e(x)}</li>" for x in s.get("thi_nghiem", []))
    # 05/12: o "Tu kiem" — so lieu/viec da chuan chua, cho nao nghi loi (scripts/tu_kiem.py, cong_ty goi moi gio)
    tk = ""
    try:
        with open(os.path.join(DA, "data", "tu_kiem", "tu_kiem.json"), encoding="utf-8") as f_: k_ = json.load(f_)
        ky = {"ok": "✅", "nghi": "🟡", "loi": "🔴"}; d_ = k_.get("dem", {})
        # 06/12: chu de hieu (bo ten script/file), muc ✅ gap lai — nguoi dung chi can thay cho nghi/loi
        def _d(x): return (f'<li>{ky.get(x["trang_thai"], "")} <b>{e(x["nhom"])} · {e(x["ten"])}</b>: {e(de_hieu(x["chi_tiet"]))}'
                           + (f' <span class="mo">→ {e(de_hieu(x["nen_lam"]))}</span>' if x.get("nen_lam") else "") + "</li>")
        ds_ = sorted(k_.get("muc", []), key=lambda x: {"loi": 0, "nghi": 1, "ok": 2}.get(x["trang_thai"], 3))
        dong = "".join(_d(x) for x in ds_ if x["trang_thai"] != "ok")
        dong_ok = "".join(_d(x) for x in ds_ if x["trang_thai"] == "ok")
        if dong_ok: dong += f'<li><details><summary>✅ {d_.get("ok", 0)} mục đã chuẩn (bấm để xem)</summary><ul class="cau">{dong_ok}</ul></details></li>'
        tk = (f'<div class="khoi"><h2>🔍 Tự kiểm: số liệu đã chuẩn chưa? <small>(lúc {e(k_.get("luc", "")[11:])} · '
              f'✅ {d_.get("ok", 0)} chuẩn · 🟡 {d_.get("nghi", 0)} nghi lỗi · 🔴 {d_.get("loi", 0)} lỗi)</small></h2><ul class="cau">{dong}</ul>'
              f'<small class="mo">Máy tự soi mỗi giờ: quét có đủ nick không, cảnh báo có gây lỗi thật không, việc đêm có hỏng không, '
              f'đề xuất có nhắc nick đã chết không, thí nghiệm đủ nick để kết luận chưa.</small></div>')
    except (OSError, ValueError): pass
    # 10/12 nguoi dung: "them don bay FL giong don bay view, uu tien FL hon" — tu data/nghien_cuu/fl_don_bay_moi_nhat.json (fl_don_bay.py, chay sau quet follower moi sang)
    fb = ""
    try:
        with open(os.path.join(DA, "data", "nghien_cuu", "fl_don_bay_moi_nhat.json"), encoding="utf-8") as f_: c_ = json.load(f_)
        nb_f = "".join(f"<li>{e(x)}</li>" for x in (c_.get("noi_bat") or [])[:10]) or "<li>Chưa nhóm nào lệch rõ so với cả máy.</li>"
        top_f = "".join(f'<li>{nick({"pid": x["pid"]})}: <b>+{so2(x["fl"])}</b> fl/ngày · {e(chu_de_dep(x["chu_de"]))} · view TV {so(x["tv"])} · {so(x["bai_ngay"])} bài/ngày</li>' for x in c_.get("top", []))
        hang_f = [[e(x["don_bay"]), e(x["nhom"]), so(x["n"]), so2(x["tb"]), so(x["dung_im"]) + "%", so2(x["fl_1k"]) if x.get("fl_1k") is not None else "–", e(x["do_tin"])]
                  for x in sorted(c_.get("bang", []), key=lambda r: -(r.get("lech") or 0)) if x["do_tin"] != "ít"][:14]
        fb = (f'<details class="khoi gap" open><summary><h2>🧬 Đòn bẩy follower <small>(cái gì làm nick lên follower · ưu tiên số 1 · tính lúc {e(c_.get("luc", "")[11:])} {e(c_.get("luc", "")[8:10])}/{e(c_.get("luc", "")[5:7])})</small></h2></summary>'
              f'<p>{so(c_.get("n_nick"))} nick đang nuôi có đủ lần quét: tăng trung bình <b>+{so2(c_.get("tb"))}</b> fl/nick/ngày (nick ở giữa +{so2(c_.get("tv"))}) · '
              f'<b>{so(c_.get("pt_dung_im"))}%</b> đứng im (≤0,05/ngày) · follower / 1.000 view ≈ <b>{so2(c_.get("fl_1k"))}</b> (mẫu {so(c_.get("n_fl_1k"))} nick).</p>'
              f'<h3>Nhóm lệch nhiều so với cả máy</h3><ul class="cau">{nb_f}</ul>'
              f'<h3>Nick lên nhanh nhất</h3><ul class="cau">{top_f or "<li>Chưa có</li>"}</ul>'
              + (bang(["Đòn bẩy", "Nhóm", "Nick", "+fl/nick/ngày", "Đứng im", "fl/1k view", "Độ tin"], hang_f, {2, 3, 4, 5}) if hang_f else "")
              + '<small class="mo">Đây là tương quan giữa các nick (mỗi nick 1 dòng), chưa phải nguyên nhân. Mẫu càng nhỏ càng dễ nhiễu: "sơ bộ" = 8–14 nick, "đủ" = ≥15 nick. '
                'Muốn chắc phải làm thí nghiệm A/B hoặc so trong cùng nick.</small></details>')
    except (OSError, ValueError, KeyError): pass
    # 05/12: "Don bay hom nay" — tu data/nghien_cuu/don_bay_moi_nhat.json (phan_tich_don_bay.py, chay lai moi lan do view moi)
    db = ""
    try:
        with open(os.path.join(DA, "data", "nghien_cuu", "don_bay_moi_nhat.json"), encoding="utf-8") as f_: b_ = json.load(f_)
        t7 = b_.get("tong_7") or {}; tl = b_.get("tong_lo") or {}
        nb = "".join(f"<li>{e(x)}</li>" for x in (b_.get("noi_bat") or [])[:12])
        cn = "".join(f'<li><b>{e(x["ten"])}</b>: {x["hon"]} nick cao hơn / {x["kem"]} thấp hơn — {e(x["huong"])}</li>' for x in b_.get("cung_nick", []))
        db = (f'<details class="khoi gap"><summary><h2>🧪 Đòn bẩy view <small>(cái gì làm view lên/xuống · tính lúc {e(b_.get("luc", "")[11:])} {e(b_.get("luc", "")[8:10])}/{e(b_.get("luc", "")[5:7])})</small></h2></summary>'
              f'<p>7 ngày: <b>{so(t7.get("video"))}</b> video · view trung vị <b>{so(t7.get("view_tv"))}</b> · ≥1k view {so(t7.get("pt_1k"))}% · 0 view {so(t7.get("pt_0"))}%. '
              f'Lô mới nhất ({e(str(b_.get("lo_moi") or "")[5:])}): {so(tl.get("video"))} video, view trung vị <b>{so(tl.get("view_tv"))}</b>, 0 view {so(tl.get("pt_0"))}%.</p>'
              f'<h3>Nhóm lệch nhiều so với cả máy</h3><ul class="cau">{nb or "<li>Chưa có</li>"}</ul>'
              f'<h3>So trong cùng nick (chắc hơn)</h3><ul class="cau">{cn}</ul>'
              f'<small class="mo">Đây là tương quan, chưa chắc là nguyên nhân. Bảng đủ ở tab Báo cáo → Phòng Nghiên cứu. Muốn chắc thì làm thí nghiệm A/B.</small></details>')
    except (OSError, ValueError): pass
    return f"""{hero}
<div class="luoi-so">{the}</div>
{bd}
{fb}
{tk}
<div class="luoi2"><div class="khoi"><h2>🚦 Đèn các phòng <small>(xanh ổn · vàng để ý · đỏ cần xử lý)</small></h2>{phong}</div>
<div>{muc_tieu}<div class="khoi"><h2>📶 Phễu follower <small>(số nick theo mức follower)</small></h2>{the_pheu}</div></div></div>
<div class="luoi2"><div class="khoi"><h2>🔥 Tăng mạnh nhất hôm qua</h2>{top}</div><div class="khoi"><h2>⏳ Sắp chạm 1.000 follower</h2>{sap}</div></div>
<div class="khoi"><h2>🗂 Chủ đề nào đang ăn? <small>(xếp theo tốc độ tăng follower)</small></h2>{chu_de}
<p class="gt">"Trung vị" = con số của nick ở giữa danh sách — không bị 1–2 nick quá to làm lệch. Chủ đề "(thử: …)" là chủ đề mới đang thử nghiệm.</p></div>
<div class="luoi2"><div class="khoi"><h2>🎬 Video nhiều view nhất</h2>{vid}</div><div class="khoi"><h2>❌ Lỗi đăng 24 giờ</h2>{loi}</div></div>
{db}
<div class="luoi2"><div class="khoi"><h2>🧪 Thí nghiệm đang chạy</h2><ul>{tn}</ul><small class="mo">Chủ đề thử chưa có nick: {e(", ".join(s.get("cho_thu") or []) or "không")}</small></div>
<div class="khoi"><h2>🌱 Theo tuổi nick</h2>{tuoi_n}<p class="gt">Tuổi tính từ ngày gắn kênh nguồn.</p></div></div>"""


THUAT_NGU = [
    ("fl / follower", "Người theo dõi nick. Mục tiêu chính để bán acc hoặc kiếm tiền."),
    ("Đủ giỏ hàng (≥1k)", "Nick có từ 1.000 follower — mở được giỏ hàng TikTok Shop, bán được giá. Đây là \"thành phẩm\"."),
    ("Creator Rewards (≥10k)", "Chương trình TikTok trả tiền cho video >1 phút; cần 10.000 follower."),
    ("Đòn bẩy", "Một yếu tố có thể chỉnh (số hashtag, độ dài video, kênh nguồn, giờ đăng…) mà số liệu cho thấy nick/video làm yếu tố đó đang lên hoặc xuống hơn mặt bằng. Có 2 bảng: Đòn bẩy follower (ưu tiên) và Đòn bẩy view. Cả hai chỉ là tương quan, muốn chắc phải thí nghiệm A/B."),
    ("Follower / 1.000 view", "Cứ 1.000 lượt xem thì kéo được bao nhiêu follower. Cao = video làm người xem muốn theo dõi. Mục tiêu ≥0,35."),
    ("Trung vị (TV)", "Xếp các nick từ thấp đến cao, lấy nick ở giữa. Đáng tin hơn trung bình vì không bị vài nick quá to kéo lệch."),
    ("Bị bóp", "TikTok giới hạn lượt xem của video hoặc nick. Từ 21/12 TikTok không cho đọc dấu hiệu này nữa nên web ghi \"chưa rõ\"."),
    ("Nick chết", "Acc bị TikTok khoá/xoá. Máy tự tắt lịch đăng của nick đó."),
    ("Nick đứng yên", "Nick đã chạy ≥7 ngày mà hôm qua không tăng follower nào."),
    ("Lịch / slot", "Giờ đăng bài tự động của mỗi nick (thường 2 bài/ngày). Slot = 1 giờ đăng."),
    ("Trần", "Ước tính số nick tối đa theo sức máy: CPU, RAM, ổ đĩa. Không tính Nord và proxy."),
    ("Kênh nguồn / ngách", "Kênh YouTube mà nick lấy video về đăng lại. Ngách = chủ đề nhỏ (vd quân sự, nấu ăn)."),
    ("Chủ đề thử", "Chủ đề mới đang thử trên vài nick; tốt thì nhân rộng, xấu thì bỏ."),
    ("Lô TEST / ngách mạnh", "Nick mới chia 30% để thử nghiệm, 70% vào ngách đang ăn chắc."),
    ("Việc AI", "Claude tự chạy 2 lần mỗi ngày: 12:00 kiểm máy, 15:30 đánh giá thí nghiệm và đề xuất."),
    ("Việc máy (Windows)", "Các script máy tự chạy theo giờ: quét follower, canh app, điều tiết bài…"),
    ("Cụm máy", "Nhiều máy NGANG HÀNG cùng chạy, mỗi máy nuôi nick riêng. Cứ 30 phút các máy gộp code và bài học với nhau. Việc chung như tìm kênh do một máy làm, máy đó tắt thì máy kia làm thay."),
    ("407 / Proxy die", "Proxy (Nord) tạm hỏng. Máy tự nghỉ 15 phút rồi chạy lại."),
]

DEN_HUONG_DAN = [
    ("🟢 Xanh", "Ổn, không cần làm gì."),
    ("🟡 Vàng", "Chưa sai nhưng nên để ý (ví dụ chưa có nick đủ 1k)."),
    ("🔴 Đỏ", "Có thứ hỏng. Nếu cần bạn quyết, việc đó hiện ở trang Cần quyết."),
]


def tab_giai_thich() -> str:
    tn = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in THUAT_NGU)
    dn = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in DEN_HUONG_DAN)
    return f"""<div class="khoi"><h2>🧭 Đọc web này thế nào?</h2>
<ol class="huong-dan"><li><b>Hôm nay</b>: nick tăng thế nào, đăng bài có ổn không, việc gì cần để ý ở từng máy.</li>
<li><b>Cần quyết</b>: việc chờ bạn đồng ý. Số đỏ trên nút là số việc đang chờ.</li>
<li><b>Nghiên cứu</b>: chủ đề nào đang lên, thí nghiệm đang chạy, giao Gemini tìm ngách.</li>
<li><b>Chat</b>: giao việc hoặc hỏi Claude.</li>
<li><b>Thêm → Lịch tự động</b>: máy và AI chạy gì, lúc nào, việc nào bị lỗi.</li>
<li>Follower và lượt xem đo mỗi sáng. Các số khác cập nhật mỗi giờ.</li></ol></div>
<div class="khoi"><h2>🚦 Ý nghĩa màu đèn</h2><dl class="tu-dien">{dn}</dl></div>
<div class="khoi"><h2>📖 Từ khó</h2><dl class="tu-dien">{tn}</dl></div>"""


CSS_THEM = """
.hero{border-width:1px 1px 1px 6px}.hero.tot{border-left-color:var(--xanh)}.hero.canh{border-left-color:var(--vang)}.hero.xau{border-left-color:var(--do)}
.hero-dau{display:flex;align-items:center;gap:10px;flex-wrap:wrap}.hero h2{font-size:19px;margin:0}
.cham{width:12px;height:12px;border-radius:50%;flex:none;background:var(--mo)}.tot .cham{background:var(--xanh)}.canh .cham{background:var(--vang)}.xau .cham{background:var(--do)}
ul.cau{list-style:none;padding:0;margin:10px 0 8px}ul.cau li{padding:5px 0;font-size:15.5px;line-height:1.55}
.luoi-so{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}@media (max-width:700px){.luoi-so{grid-template-columns:repeat(2,1fr)}}
.the-so{background:var(--the);border:1px solid var(--vien);border-radius:12px;padding:12px 14px}.the-so b{display:block;font-size:26px;line-height:1.25;font-variant-numeric:tabular-nums}
.the-so .nhan-so{color:var(--mo);font-size:13px}.the-so small{display:block;color:var(--mo);font-size:12.5px}.the-so.noi{border-color:var(--nhan)}
.gt{color:var(--mo);font-size:12.5px;margin:6px 0 0}
.luoi2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,440px),1fr));gap:12px}.luoi2>.khoi,.luoi2>div>.khoi{margin-bottom:12px}
.bieu{width:100%;height:auto;display:block}.truc{stroke:var(--vien);stroke-width:1}.luoi{stroke:var(--vien);stroke-dasharray:3 4}
.cot-ve{fill:var(--nhan)}.cot-g:hover .cot-ve{opacity:.75}.vung-cham{fill:transparent}.cot-g:hover .vung-cham{fill:var(--code)}
.duong-ve{fill:none;stroke:var(--nhan);stroke-width:2;stroke-linejoin:round}.vung-ve{fill:var(--nhan);opacity:.1}.diem{fill:var(--nhan);stroke:var(--the);stroke-width:2}
.so-cot{font-size:12px;fill:var(--chu);text-anchor:middle;font-weight:600}.nhan-truc{font-size:11px;fill:var(--mo);text-anchor:middle}.phai{text-anchor:end}.trai{text-anchor:start}
.phong{display:flex;gap:10px;padding:9px 0;border-bottom:1px solid var(--vien)}.phong:last-child{border:0}.phong .cham{margin-top:5px}
.phong small{display:block;color:var(--mo);font-size:12.5px}.nhan-den{font-size:12px;padding:0 7px;border-radius:9px;background:var(--code);color:var(--mo)}
.mt{display:grid;grid-template-columns:minmax(120px,190px) 1fr auto;gap:10px;align-items:center;margin:7px 0;font-size:14px}.mt b{font-variant-numeric:tabular-nums;text-align:right}
.thanh{display:block;background:var(--code);border-radius:6px;height:12px;overflow:hidden;min-width:40px}.thanh i{display:block;height:100%;background:var(--nhan);border-radius:6px}
.thanh i.vang{background:var(--vang)}.thanh i.noi{background:var(--xanh)}
.o-thanh{display:grid;grid-template-columns:1fr 44px;gap:8px;align-items:center}.o-thanh b{text-align:right}
th.so,td.so{text-align:right;font-variant-numeric:tabular-nums}
dl.tu-dien{display:grid;grid-template-columns:minmax(140px,220px) 1fr;gap:8px 16px;margin:0}dl.tu-dien dt{font-weight:600}dl.tu-dien dd{margin:0;color:var(--chu)}
ol.huong-dan li{margin:5px 0}
@media (max-width:600px){dl.tu-dien{grid-template-columns:1fr}dl.tu-dien dd{margin-bottom:6px}.mt{grid-template-columns:110px 1fr auto}.the-so b{font-size:22px}ul.cau li{font-size:14.5px}}
"""
