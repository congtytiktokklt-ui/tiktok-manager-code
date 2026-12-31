"""LOI THONG BAO dien thoai — MOI cau chu cua tin day nam o day (24/12, nguoi dung: "than thien, day du, chuyen nghiep").
Moi ham tra (tieu de, noi dung, duong mo khi bam). Khong gui, khong doc tep → sua loi o day, thu bang test_loi_bao.py.

Giong: 1. Tieu de = bieu tuong + KET LUAN co so that (khong ghi chung chung "co su co").
       2. Dong dau = chi tiet de hieu, khong thuat ngu.  3. Dong "👉" chi co khi nguoi dung can lam gi; khong thi noi may tu lo.
Bieu tuong: 🔴 can xem ngay · ⚠️ nick tot gap chuyen · 🟢 da on lai · ✅ xong viec · 💬 Claude hoi · 👉 can quyet · ☀️ tong ket sang.
"""
import re
from urllib.parse import quote
import fl_24h


def so(n): return f"{n:,}".replace(",", ".")
def dau(n): return f"{n:+,}".replace(",", ".")


def lau(giay):
    p = max(1, int(giay // 60))
    if p < 60: return f"{p} phút"
    return f"{p // 60} giờ" + (f" {p % 60} phút" if p % 60 else "")


def chat(may, cau):
    """Bam tin → mo chat may do, cau hoi go san (nguoi dung chi can bam gui)."""
    return f"/may/{may}/chat?nhap={quote(cau)}"


def sach(s):
    """Bo dinh dang markdown."""
    s = re.sub(r"```.*?```", " ", s or "", flags=re.S)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"^\s*#+\s|[*`|]+", "", s, flags=re.M)   # giu "#366", "@ten_nick"
    return " ".join(s.split())


def cac_cau(s): return [x.strip() for x in re.split(r"(?<=[.!?…])\s+(?=[^\s\d]|\d+[^.\d])", s) if x.strip()]


def cat(s, n):
    """Cat o het cau neu duoc, khong thi het chu."""
    s = s.strip()
    if len(s) <= n: return s
    ra = ""
    for c in cac_cau(s):
        if len(ra) + len(c) + 1 > n: break
        ra = (ra + " " + c).strip()
    if len(ra) >= n * .35: return ra
    return s[:n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:–-(") + "…"


# ---------- Claude tra loi ----------
def bo_dau(s):
    """Bo bieu tuong dau dong, viet hoa chu dau."""
    s = re.sub(r"^[^\w\"“(#@+]+", "", s); return s[:1].upper() + s[1:]


def viec_gap(chu):
    """Dong bat dau bang 🔴 hoac "Gap" trong 500 chu dau → noi dung dong do."""
    for x in (chu or "")[:500].splitlines():
        s = sach(x)
        if re.match(r"(🔴|[^\w]*(Việc )?gấp\b)", s, re.I):
            r = bo_dau(re.sub(r"^[^\w]*(Việc )?gấp\s*[:,.–-]\s*", "", s, flags=re.I))
            if len(r) >= 20: return r
    return ""


def tom_tra_loi(chu):
    """→ (ket luan o dau, viec can nguoi dung lam o cuoi, co phai cau hoi khong)."""
    doan = [d.strip() for d in re.split(r"\n\s*\n", chu or "") if sach(d)]
    if not doan: return "", "", False
    dong = [x for x in doan[0].splitlines() if sach(x) and not x.lstrip().startswith(("#", "|", "```"))] or doan[0].splitlines()
    dau_ = dong[0] if re.match(r"\s*([-•]|\d+\.)\s", dong[min(1, len(dong) - 1)]) else " ".join(dong)
    gap = viec_gap(chu)
    dau_ = gap or bo_dau(sach(dau_))
    cc = cac_cau(dau_)
    if len(cc) > 1 and cc[-1].endswith(":"): cc.pop()      # "Ban se nhan:" → bo cau dan
    ket = cat(re.sub(r":$", ".", " ".join(cc)), 130)
    if len(doan) == 1 and len(cac_cau(dau_)) < 2: return ket, "", ket.endswith("?")
    cuoi = [bo_dau(re.sub(r"^\s*(?:[-•]|\d+\.)\s+", "", sach(x))) for d in doan[-2:] for x in d.splitlines() if sach(x)]
    cau = [c for x in cuoi for c in cac_cau(x)]
    # cau hoi that nam o cuoi va co chu de hoi; "Rust va ngon ngu moi?" la tieu de muc → bo
    hoi = [c for i, c in enumerate(cau) if c.rstrip("\"”’)").endswith("?") and c not in cc and i >= len(cau) - 3
           and (i == len(cau) - 1 or re.search(r"\b(không|nhé|chưa|nào|gì|sao|chứ|hay|bao nhiêu)\b", c, re.I))]
    if hoi:
        h = hoi[-1]; i = cau.index(h)
        if len(h) < 40 and i and cau[i - 1] not in cc and len(cau[i - 1]) + len(h) < 125: h = cau[i - 1] + " " + h   # "Ban dong y khong?" can cau truoc moi hieu
        return ket, cat(h, 130), True
    nhan = [c for c in cau if re.search(r"nhắn[^.]{0,20}[\"“]", c, re.I) and c not in cc]
    return ket, cat(nhan[0], 110) if nhan else "", False


def chat_xong(may, cid, hoi, chu, giay, loi=False):
    duong = f"/may/{may}/chat?c={cid}"
    duyet = (hoi or "").startswith("Người dùng vừa bấm ĐỒNG Ý")
    hoi = "việc bạn vừa đồng ý" if duyet else "“" + cat(sach(hoi), 60) + "”"
    if (chu or "").startswith("⏳"): return "⏳ Claude tạm hết lượt", cat(sach(chu).lstrip("⏳ "), 200), duong
    if loi: return "⚠️ Claude dừng giữa chừng", f"Đang làm dở {hoi}.\n👉 Mở ra, nhắn “tiếp” để làm nốt.", duong
    ket, lam, la_hoi = tom_tra_loi(chu)
    gap = bool(viec_gap(chu))
    tieu = "🔴 Claude báo việc gấp" if gap else "💬 Claude hỏi bạn" if la_hoi else "✅ Đã làm việc bạn duyệt" if duyet else f"✅ Claude trả lời xong ({lau(giay)})"
    noi = ket or "Bấm để xem câu trả lời."
    if lam: noi += "\n👉 " + lam
    elif not duyet and not la_hoi: noi += f"\nBạn hỏi: {hoi}"
    return tieu, noi, duong


# ---------- tong ket sang ----------
def tong_ket(ds, hom_qua=None, cho_quyet=0):
    """ds = [(ma may, chi_so | None)]; None = may chua co so hom nay."""
    co = [(m, x) for m, x in ds if x]; thieu = [m for m, x in ds if not x]
    if not co: return "☀️ Sáng nay chưa có số follow", "Các máy chưa quét xong nên chưa tổng kết được.\n👉 Bấm để nhờ Claude kiểm tra.", chat(ds[0][0] if ds else "M1", "kiểm tra quét sáng nay")
    lay = lambda k: sum(x.get(k) or 0 for _, x in co)
    tang, ok, loi = sum(fl_24h.quy(x) or 0 for _, x in co), lay("ok24"), lay("loi24")   # 31/12: quy ve 24 gio
    rieng = " · ".join(f"{m} {dau(fl_24h.quy(x) or 0)}" for m, x in co)
    if hom_qua is None or thieu: dong = [rieng]
    elif tang == hom_qua: dong = [f"Bằng hôm qua ({rieng})"]
    else: dong = [f"{'Nhiều' if tang > hom_qua else 'Ít'} hơn hôm qua {so(abs(tang - hom_qua))} ({rieng})"]
    top = max((dict(x["top_1n"], may=m) for m, x in co if x.get("top_1n")), key=lambda t: t["tang"], default=None)
    if top: dong.append(f"Tăng mạnh nhất: {top['may']} #{top['pid']} {dau(top['tang'])}, đang có {so(top['fl'])}")
    moc = [(g, sum((x.get("qua_moc_1n") or {}).get(str(g), 0) for _, x in co)) for g in (500, 1000, 2000)]
    if any(n for _, n in moc): dong.append("Lên mốc mới: " + ", ".join(f"{n} nick qua {so(g)}" for g, n in moc if n))
    dong.append(f"24 giờ qua đăng {so(ok)} bài" + (f", lỗi {100 * loi / (ok + loi):.0f}%" if ok + loi else ""))
    if thieu: dong.append("Chưa có số của " + ", ".join(thieu))
    if cho_quyet: dong.append(f"👉 {cho_quyet} việc chờ bạn quyết")
    return f"☀️ Sáng nay {dau(tang)} follow", "\n".join(dong), "/can-quyet" if cho_quyet else "/app"


# ---------- su co ----------
LY_DO = (("Mạng /", "mạng chậm hoặc đứt"), ("khoá", "tài khoản bị khóa"), ("lỗi HTTP", "TikTok đang báo lỗi"), ("File video", "tệp video bị mất hoặc dựng lỗi"),
         ("tải video", "không tải được video từ YouTube"), ("Login expired", "nick mất đăng nhập"), ("cấm đăng", "TikTok chặn đăng"),
         ("ký web", "dịch vụ ký bài của app bị lỗi"), ("proxy", "proxy không kết nối được"), ("tunne", "proxy không kết nối được"), ("timed out", "mạng chậm hoặc đứt"))


def ngung_dang(may, giay, cuoi, loi="", tu_go=False):
    """loi = ten nhom loi hay gap; '' = khong co luot dang nao."""
    ly = next((d for k, d in LY_DO if k.lower() in loi.lower()), "lỗi lạ, chưa gặp trước đây") if loi else "đến giờ mà app không đăng, có thể app hoặc lịch bị đứng"
    return (f"🔴 {may} ngừng đăng {lau(giay)}", f"Bài cuối lên lúc {cuoi}. Lý do: {ly}.\n"
            + ("Máy đang tự xử lý, bạn chưa cần làm gì." if tu_go else "👉 Bấm để nhờ Claude xem ngay."), chat(may, f"{may} không đăng được bài, kiểm tra và xử lý giúp"))


def dang_lai(may, giay=0):
    return f"🟢 {may} đã đăng lại được", (f"Ngừng khoảng {lau(giay)}, giờ bài lên bình thường." if giay else "Giờ bài lên bình thường.") + " Bạn không cần làm gì.", "/app"


def cuu_proxy_hong(may, chet, tong):
    """30/12 nguoi dung: "co gi thi thong bao, khong thi tu lam" → chi bao khi may tu cuu 2 lan lien khong duoc."""
    return f"🔴 {may} chưa cứu được proxy YouTube", f"{chet}/{tong} proxy đang bị ghi chết, máy đã tự cứu 2 lần chưa được và sẽ thử tiếp.\n👉 Bấm để hỏi Claude.", chat(may, "Proxy YouTube chết, máy tự cứu không được, xem giúp tôi")


def mat_lien_lac(may):
    return f"🔴 Mất liên lạc với {may}", f"{may} không trả lời khoảng 15 phút nay, có thể mất điện hoặc mất mạng.\n👉 Nhờ người ở gần xem máy còn chạy không.", "/app"


def noi_lai(may): return f"🟢 {may} đã kết nối lại", "Máy trả lời bình thường, bạn không cần làm gì.", "/app"


def bat_lai(may, giay, tu):
    return f"🟢 {may} đã chạy lại", f"Máy tắt khoảng {lau(giay)}, từ {tu}. Có thể do mất điện.\nMáy tự đăng tiếp, nếu vẫn không lên bài bạn sẽ được báo.", "/app"


def app_hong(may, treo):
    ly = "App vẫn mở nhưng không trả lời, có thể bị treo." if treo else "Máy đã tự mở lại nhiều lần mà không được."
    return f"🔴 {may}: app đăng bài bị {'treo' if treo else 'tắt'}", ly + "\n👉 Bấm để nhờ Claude xem ngay.", chat(may, f"app Tiktok Manager ở {may} bị {'treo' if treo else 'tắt'}, kiểm tra và xử lý giúp")


def het_ban_quyen(may, ma):
    return (f"🔴 {may} ngừng đăng: app hết bản quyền", "Lịch đang đứng cho tới khi app được gia hạn.\n👉 Nhờ người bán app gia hạn"
            + (f", gửi họ mã {ma}" if ma else "") + ". Máy tự kiểm tra lại 5 phút một lần, được gia hạn là chạy tiếp.", "/app")


def ban_quyen_lai(may):
    return f"🟢 {may}: app đã nhận hạn mới", "Lịch đăng chạy tiếp, bạn không cần làm gì.\nNếu sau 30 phút vẫn không lên bài bạn sẽ được báo.", "/app"


# ---------- can quyet, nick, viec giao ----------
def can_quyet(may, viec):
    viec = [sach(v) for v in viec]
    if len(viec) == 1: return f"👉 {may} cần bạn quyết 1 việc", cat(viec[0], 170) + "\nBấm để xem và chọn.", "/can-quyet"
    return f"👉 {may} cần bạn quyết {len(viec)} việc", "\n".join("• " + cat(v, 75) for v in viec[:3]) + (f"\nvà {len(viec) - 3} việc khác" if len(viec) > 3 else ""), "/can-quyet"


NICK = {"tut": ("tụt {n} follow", "Từ {qua} còn {fl} follow."), "mat": ("có thể đã mất", "TikTok báo không còn tài khoản này, hôm qua có {fl} follow."),
        "cam": ("bị chặn đăng tạm", "Nick {fl} follow đang bị TikTok không cho đăng."), "dn": ("mất đăng nhập", "Nick {fl} follow cần đăng nhập lại mới đăng tiếp được."),
        "im": ("2 ngày chưa lên bài", "Nick {fl} follow, lịch vẫn bật mà không bài nào lên.")}


def nick_ngon(may, ds):
    """ds = [(pid, kieu, {fl, qua})]"""
    v = lambda k, i, x: NICK[k][i].format(fl=so(x["fl"]), qua=so(x.get("qua", 0)), n=so(x.get("qua", 0) - x["fl"]))
    if len(ds) == 1:
        p, k, x = ds[0]
        return f"⚠️ {may} #{p} {v(k, 0, x)}", v(k, 1, x) + "\nBấm để xem nick.", f"/nick?may={may}&id={p}"
    return (f"⚠️ {may}: {len(ds)} nick tốt gặp chuyện", "\n".join(f"#{p} ({so(x['fl'])} follow) {v(k, 0, x)}" for p, k, x in ds[:4]) + (f"\nvà {len(ds) - 4} nick khác" if len(ds) > 4 else ""),
            chat(may, "kiểm tra các nick " + ", ".join(f"#{p}" for p, _, _ in ds[:8])))


def gemini_xong(ten, dat, tham_khao, khac=""):
    if khac: noi = cat(sach(khac), 170)
    elif dat: noi = f"Có {dat} kênh dùng được.\n👉 Bấm để chọn kênh."
    else: noi = "Chưa có kênh dùng được" + (f", có {tham_khao} kênh để tham khảo" if tham_khao else "") + ".\nThử gõ chủ đề hẹp hơn sẽ dễ ra kênh."
    return f"🎬 Gemini tìm xong “{cat(sach(ten), 40)}”", noi, "/nghien-cuu?muc=gm"


def nang_cap(ten, ap, loi=""):
    ten = f"“{cat(sach(ten), 60)}”"
    if loi: return "⚠️ Chưa " + ("áp được bản nâng cấp" if ap else "quay lại được bản cũ"), f"{ten}\nLý do: {cat(sach(loi), 180)}", "/can-quyet"
    return ("✅ Đã áp dụng bản nâng cấp", f"{ten}\nKhông thích thì mở Cần quyết để quay lại bản cũ.", "/can-quyet") if ap else ("↩️ Đã quay lại bản cũ", ten, "/can-quyet")


def dang_nhap_xong(may, tong, ok, hong):
    thu = tong - ok - hong
    if ok == tong: return f"✅ {may} đăng nhập xong {tong} nick", "Tất cả đều vào được.", "/app"
    ct = [f"{thu} nick máy sẽ tự thử lại"] * bool(thu) + [f"{hong} nick hỏng hẳn"] * bool(hong)
    return (f"{'✅' if ok else '⚠️'} {may} đăng nhập được {ok}/{tong} nick", "Còn lại: " + ", ".join(ct) + "." + ("\n👉 Bấm để hỏi Claude lý do." if hong else ""),
            chat(may, "vì sao có nick hỏng hẳn lúc đăng nhập?") if hong else "/app")


def tin_thu(): return "🔔 Đã bật thông báo", "Từ giờ có việc cần biết là bạn nhận được ngay, mỗi sáng 7h15 có tổng kết.", "/them"
