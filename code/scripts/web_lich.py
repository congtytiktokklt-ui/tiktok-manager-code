"""TRANG "LICH TU DONG" (22/12/2026, nguoi dung "cap nhat cai lich tu dong") — chi DOC.
Truoc: bang ngang kho xem tren dien thoai, ten task tho khong dau, viec AI lay tu anh chup lich_ai.json ngay 11/12 (4 viec hen da qua van hien nhu dang bat).
Nay: moi thu lay tu nguon that — gio + ten + mo ta: scripts/tac_vu_cum.json; ket qua: task Windows; viec AI: tac_vu_ai/tac_vu_ai.json + tep ket qua.
Them task moi → chi can them 'hien' + 'mo_ta' vao tac_vu_cum.json.
"""
from __future__ import annotations

import datetime as dt
import glob
import html
import json
import os
import re

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
CHUA_CHAY, DANG_CHAY, BI_CAT, NHUONG, BO_LUOT = 267011, 267009, 267014, 9, 2147946720   # BO_LUOT: luot truoc con chay nen bo luot nay
RIENG = {"video hot 2312": ("Thử đăng video hot nhất kênh", "Thí nghiệm: tải sẵn video nhiều view nhất của kênh nguồn"),
         "tai san nick manh": ("Tải sẵn video cho nick mạnh", "Tải trước giờ đăng để không lỡ bài"),
         "tai truoc video 2312": ("Thử tải trước video", "Thí nghiệm: tải trước so với để app tự tải"),
         "clip dai 2312": ("Thử clip trên 15 giây", "Thí nghiệm: nick mạnh chỉ đăng clip dài hơn 15 giây"),
         "card do hoa 2512": ("Bật card đồ hoạ", "Chờ lúc rảnh để app dùng card đồ hoạ"),
         "duong ham web": ("Đường ra Internet của web", "Luôn bật"),   # task khong nam trong tac_vu_cum.json
         "theo doi proxy ytb": ("Theo dõi proxy YouTube", "Ghi lại proxy nào hay hỏng"),
         "canh beta 9h40": ("Chăm sóc nick beta", "Xem tiền, bài bị loại, bài bị gỡ, view tụt, bài chờ bị trùng"),
         "beta bai dai": ("Đăng bài dài cho nick beta", "Nick beta đăng video trên 1 phút"), "beta bai dai mai": ("Đăng bài dài cho nick beta (ngày mai)", "Nick beta đăng video trên 1 phút"),
         "diem x do lai 2612": ("Đo lại điểm vượt trội", "Thí nghiệm: xem video vượt trội trên YouTube có lên trên TikTok không"),
         "theo doi 203": ("Theo dõi nick #203", "Theo dõi riêng một nick")}
NHOM = [("lap", "🔁 Lặp lại trong ngày"), ("dem", "🌙 Đêm và sáng sớm"), ("sang", "☀️ Buổi sáng"), ("chieu", "🌤 Chiều và tối"),
        ("tuan", "📅 Hằng tuần"), ("luon", "🔌 Luôn bật"), ("khac", "🧪 Thí nghiệm và việc riêng")]


THU = {"Monday": "T2", "Tuesday": "T3", "Wednesday": "T4", "Thursday": "T5", "Friday": "T6", "Saturday": "T7"}


def e(s) -> str: return html.escape(str(s), quote=True)


def _doc(rel, mac):
    try:
        with open(os.path.join(DA, rel), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def mau_task() -> dict: return {t["ten"]: t for t in _doc("scripts/tac_vu_cum.json", {}).get("ds", []) if t.get("ten")}


def ten_hien() -> dict:
    """{ten task Windows: ten de doc} — dung chung cho moi trang web."""
    return {**{k: v[0] for k, v in RIENG.items()}, **{k: t.get("hien") or k for k, t in mau_task().items()}}


def _cong(hhmm: str, phut: int) -> str: return (dt.datetime.strptime(hhmm, "%H:%M") + dt.timedelta(minutes=phut)).strftime("%H:%M")


def gio_chay(t: dict, so_may: int) -> tuple[str, str, str]:
    """(nhom, chu gio, khoa xep) cua 1 task theo tac_vu_cum.json; lech gio giua cac may tinh nhu vao_cum.py."""
    if t.get("web"): return "luon", "", ""
    lech = t.get("lech_may", t.get("lech_phu", 0)) * max(so_may - 1, 0); n = t.get("moi_phut")
    if t.get("kieu") == "lap" and n: lech %= n
    ds = t["gio"] if isinstance(t["gio"], list) else [t["gio"]]; ds = [_cong(g, lech) for g in ds]
    if t.get("kieu") == "lap":
        nhip = f"{n} phút" if n < 60 else ("mỗi giờ" if n == 60 else f"{n // 60} giờ")
        h = t.get("trong_gio"); khung = f"{int(ds[0][:2])}–{min(24, int(ds[0][:2]) + h)}h" if h else "cả ngày"
        return "lap", f"{nhip}\n{khung}", f"{n:05d}"
    if t.get("kieu") == "tuan": return "tuan", ("CN" if t.get("thu", "Sunday") == "Sunday" else THU.get(t["thu"], t["thu"])) + "\n" + ds[0], ds[0]
    h = int(ds[0][:2]); return ("dem" if h < 7 else "sang" if h < 12 else "chieu"), "\n".join(ds), ds[0]


def so_that(ten: str, bay_gio: dt.datetime) -> str:
    """22/12: ket qua THAT cua viec (doc tep no ghi ra), vi ma thoat 0 chi noi la script chay het."""
    if ten == "nick moi moi gio":
        ds = [x.get("trang_thai") for x in _doc("data/nick_moi/trang_thai.json", {}).values()]
        n = {k: ds.count(k) for k in ("dang_nhap_ok", "cho_thu_lai", "can_nguoi_xem")}
        chu = [f"{n[k]} nick {c}" for k, c in (("dang_nhap_ok", "đang gắn kênh"), ("cho_thu_lai", "chờ đăng nhập lại"), ("can_nguoi_xem", "đăng nhập hỏng hẳn")) if n[k]]
        return "Còn " + ", ".join(chu) if chu else ""
    if ten == "dang bu bai loi":
        d = _doc(f"data/dang_bu/{bay_gio:%d%m}.json", {})
        return f"Hôm nay bù được {sum(1 for x in d.values() if x.get('ket_qua') == 'success')}/{len(d)} bài" if d else ""
    if ten == "cuu proxy ytb":
        try:
            with open(os.path.join(DA, "data/canh_app/log.txt"), encoding="utf-8", errors="replace") as f: dong = [x for x in f if "Hồi sinh proxy YouTube: chết" in x]
            so = re.findall(r"\d+", dong[-1].split("chết", 1)[1].split("·")[0]); return f"Lần gỡ {dong[-1][6:11]}: hỏng {so[0]} còn {so[-2]}, tổng {so[-1]} proxy"
        except (OSError, IndexError): return ""
    return ""


def trang_thai(t: dict, kieu: str, bay_gio: dt.datetime) -> tuple[str, str, str]:
    """(muc: ok|chay|cho|canh|loi, nhan ngan, cau giai thich khi can de y) cua 1 task Windows {cuoi, kq, tt, toi}."""
    kq, tt = t.get("kq", -1), t.get("tt", "")
    if tt == "Disabled": return "cho", "tạm tắt", ""
    if tt == "Running" or kq == DANG_CHAY: return "chay", "đang chạy", ""
    if kq == CHUA_CHAY or not t.get("cuoi"): return "cho", "chưa tới lần đầu", ""
    if kq == NHUONG: return "ok", "máy kia làm", ""
    if kq == BI_CAT: return "canh", "bị cắt", "Lần cuối chạy quá giờ nên bị dừng giữa chừng"
    if kq not in (0, BO_LUOT): return "loi", "lỗi", f"Lần cuối kết thúc lỗi (mã {kq})"
    tre = {"ngay": 26, "tuan": 24 * 8}.get(kieu)
    if tre:
        try:
            if (bay_gio - dt.datetime.strptime(t["cuoi"][:16], "%Y-%m-%d %H:%M")).total_seconds() > tre * 3600: return "canh", "trễ", "Quá giờ mà chưa thấy chạy lại"
        except ValueError: pass
    return "ok", "ổn", ""


def viec_ai(bay_gio: dt.datetime, ma_may: str, phu_trach) -> tuple[list[dict], int]:
    """(viec AI dang bat, so viec AI da tat). Ket qua = tep bao cao hom nay da co chua. phu_trach(viec) → ma may lam viec chung."""
    ds, tat = [], 0
    for x in _doc("tac_vu_ai/tac_vu_ai.json", {}).get("ds", []):
        if x.get("tam_dung"): tat += 1; continue
        phut, gio = x["cron"].split()[:2]; luc = f"{int(gio):02d}:{int(phut):02d}"
        ten = (x.get("title") or x["taskId"]).split("】")[-1].split("(")[0].strip()
        lam = phu_trach(x["viec"]) if x.get("may") == "mot" and x.get("viec") else ma_may
        ra = {"ten": ten, "gio": luc, "mo_ta": "", "muc": "ok", "nhan": "", "cau": ""}
        if lam != ma_may: ds.append({**ra, "nhan": f"{lam} làm", "mo_ta": f"Việc chung, {lam} làm cho cả hai máy"}); continue
        tep = glob.glob(os.path.join(DA, (x.get("tep_ket_qua") or "").replace("{ddmm}", bay_gio.strftime("%d%m")))) if x.get("tep_ket_qua") else []
        if tep: ra["nhan"] = "xong " + dt.datetime.fromtimestamp(os.path.getmtime(tep[0])).strftime("%H:%M")
        elif bay_gio.strftime("%H:%M") < (x.get("han") or _cong(luc, 150)): ra.update(muc="cho", nhan="chưa tới" if bay_gio.strftime("%H:%M") < luc else "đang chờ kết quả")
        else: ra.update(muc="canh", nhan="chưa có", cau="Quá hạn mà chưa có kết quả hôm nay (AI hết lượt hoặc app Claude đang tắt)")
        ds.append(ra)
    return sorted(ds, key=lambda x: x["gio"]), tat


def gom(tasks: list[dict], so_may: int, bay_gio: dt.datetime, web_song: bool = True) -> list[dict]:
    """Ghep task Windows that voi mau → danh sach dong de ve. Task trong mau ma may khong co → 'chua cai'."""
    mau, ra, co = mau_task(), [], set()
    for t in tasks:
        ten = t["ten"].replace("TiktokManager - ", ""); co.add(ten); m = mau.get(ten)
        if m: nhom, gio, khoa = gio_chay(m, so_may); hien, mo_ta, kieu = m.get("hien") or ten, m.get("mo_ta", ""), m.get("kieu", "")
        else:
            hien, mo_ta = RIENG.get(ten, (ten, "")); kieu, khoa = "", t.get("toi") or "9"
            nhom, gio = ("luon", "") if ten == "duong ham web" else ("khac", (t.get("toi") or "")[11:16])
        if nhom == "luon" and ten == "web bang dieu khien" and web_song: muc, nhan, cau = "chay", "đang chạy", ""
        else: muc, nhan, cau = trang_thai(t, kieu, bay_gio)
        ra.append(dict(nhom=nhom, gio=gio, khoa=khoa, ten=hien, mo_ta=mo_ta, muc=muc, nhan=nhan, cau=cau, cuoi=t.get("cuoi", ""), toi=t.get("toi", ""), so=so_that(ten, bay_gio)))
    for ten in (mau.keys() - co) if tasks else ():
        nhom, gio, khoa = gio_chay(mau[ten], so_may)
        ra.append(dict(nhom=nhom, gio=gio, khoa=khoa, ten=mau[ten].get("hien") or ten, mo_ta=mau[ten].get("mo_ta", ""), muc="loi", nhan="chưa cài",
                       cau="Máy này chưa có việc này", cuoi="", toi=""))
    return ra


CSS = """<style>.lt .khoi{padding:14px 14px 6px}.lt h2{font-size:16px;margin:0 0 6px}.lt .v{display:grid;grid-template-columns:62px 1fr auto;gap:10px;padding:9px 0;border-top:1px solid var(--vien);align-items:start}
.lt .v:first-of-type{border-top:0}.lt .g{font-variant-numeric:tabular-nums;font-weight:600;font-size:14px;line-height:1.35;white-space:pre-line}.lt .g.nho-g{font-size:12.5px}.lt .t b{display:block;font-size:15px;line-height:1.35}
.lt .t small{display:block;color:var(--mo);font-size:13px;line-height:1.4}.lt .t .cau{color:#92400e}.lt .t .so{color:inherit}.lt .n{text-align:right;font-size:12.5px;color:var(--mo);white-space:nowrap}.lt .n .nhan{display:inline-block;margin-bottom:2px}
.lt .tong{font-size:17px;font-weight:700;margin:0 0 4px}.lt .tong+p{margin:0 0 8px;color:var(--mo);font-size:14px}</style>"""
MAU_NHAN = {"ok": "xanh", "chay": "xanh-d", "cho": "xam", "canh": "vang", "loi": "do"}


def _dong(x: dict, gio_dep) -> str:
    luc = "" if x["nhom"] == "luon" or not x.get("cuoi") else f'<br>{e(gio_dep(x["cuoi"]))}'
    return (f'<div class="v"><div class="g{" nho-g" if x["nhom"] == "lap" else ""}">{e(x["gio"])}</div><div class="t"><b>{e(x["ten"])}</b><small>{e(x["mo_ta"])}</small>'
            + (f'<small class="so">{e(x["so"])}</small>' if x.get("so") else "")
            + (f'<small class="cau">{e(x["cau"])}{". Chạy lại " + e(gio_dep(x["toi"])) if x.get("toi") else ""}</small>' if x["cau"] else "")
            + f'</div><div class="n"><span class="nhan {MAU_NHAN[x["muc"]]}">{e(x["nhan"])}</span>{luc}</div></div>')


def ve(ds: list[dict], ai: list[dict], ai_tat: int, bay_gio: dt.datetime, gio_dep) -> str:
    ai = [{**x, "nhom": "ai", "cuoi": "", "toi": ""} for x in ai]
    if not ds: return CSS + '<div class="lt"><div class="khoi">Chưa đọc được việc máy từ Windows. Tải lại trang sau ít phút.</div></div>'
    xau = [x for x in ds + ai if x["muc"] in ("canh", "loi")]; nay = bay_gio.strftime("%Y-%m-%d %H:%M")
    sap = sorted((x for x in ds if x.get("toi", "") > nay and x["nhom"] != "lap"), key=lambda x: x["toi"])[:3]
    tong = len(ds) + len(ai)
    ra = [f'<div class="khoi"><p class="tong">{"✅ Cả " + str(tong) + " việc đều ổn" if not xau else f"⚠️ {len(xau)} trong {tong} việc cần để ý"}</p>'
          + (f'<p>Sắp chạy: {" · ".join(e(x["ten"]) + " " + e(gio_dep(x["toi"])) for x in sap)}</p>' if sap else "") + "".join(_dong(x, gio_dep) for x in xau) + "</div>"]
    if ai: ra.append('<div class="khoi"><h2>🤖 AI làm</h2>' + "".join(_dong(x, gio_dep) for x in ai)
                     + (f'<p class="gt">{ai_tat} việc AI cũ đã tắt để tiết kiệm lượt, phần lớn đã giao cho máy tự làm.</p>' if ai_tat else "") + "</div>")
    for k, ten in NHOM:
        nhom = sorted((x for x in ds if x["nhom"] == k), key=lambda x: (x["khoa"], x["ten"]))
        if nhom: ra.append(f'<div class="khoi"><h2>{ten}</h2>' + "".join(_dong(x, gio_dep) for x in nhom) + "</div>")
    return CSS + f'<div class="lt">{"".join(ra)}<small class="mo">Giờ bên trái là giờ hẹn, giờ bên phải là lần chạy gần nhất.</small></div>'
