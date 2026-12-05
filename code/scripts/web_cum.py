"""TRANG "CA CUM" (06/12/2026) — 1 trang chung cho moi may NGANG HANG: so lieu tung may + cong ca cum,
viec can ban quyet cua MOI may, bao cao hom nay cua MOI may, bai hoc moi cua MOI may.

Dung o 2 noi (cung 1 ham ve):
  - web 8686 cua bat ky may nao: http://<may>:8686/ca-cum  (hoi /api/tom-tat cua tung may luc mo trang)
  - web Cloudflare chung: trang goc index.html (xuat_web_tinh.py gom zip trang cua tung may vao may/<ma>/)
Chi doc. Moi may tu tom tat phan cua minh (tom_tat_may_nay), khong may nao doc file cua may khac.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cum  # noqa: E402
import web_bang as wb  # noqa: E402

KHONG_LA_BAO_CAO = ("Sổ tay", "Nhật ký", "Bài học")


def tom_tat_may_nay() -> dict:
    """Phan cua MAY NAY cho trang ca cum (JSON, khong mat khau, da an email/token)."""
    hn = dt.date.today()
    bc = [{"nhom": n, "ten": wb.ten_bao_cao(r), "rel": r, "tinh": wb.link_xem_tinh(r),
           "luc": dt.datetime.fromtimestamp(m).strftime("%H:%M")}
          for n, r, m in wb.ds_bao_cao() if dt.date.fromtimestamp(m) == hn and n not in KHONG_LA_BAO_CAO]
    phan = wb.chia_muc(wb.doc("tasks/lessons.md"))
    bai_hoc = [wb.an_nhay_cam(t) for t, _ in phan[1:]][-3:][::-1]
    cho = {k: {"viec": wb.an_nhay_cam(str(v.get("viec", k))), "de_xuat": wb.an_nhay_cam(str(v.get("de_xuat", ""))), "tu_ngay": v.get("tu_ngay", "")}
           for k, v in (wb.jdoc("data/cho_duyet.json", {}) or {}).items()}
    return {"may": cum.tong_quan_may_nay(), "cho_duyet": cho, "bao_cao_hom_nay": bc, "bai_hoc_moi": bai_hoc,
            "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}


def _so(x):
    return x if isinstance(x, (int, float)) else 0


def trang_ca_cum(ds: list[dict], tinh: bool) -> bytes:
    """ds: [{"ma", "dia_chi", "song": bool, "tt": tom_tat|None, "anh_cu": "giờ ảnh chụp" nếu dùng bản nhớ}].
    tinh=True: link tuong doi may/<ma>/...; False: link http://<dia_chi>/..."""
    e = wb.e

    def goc(x):
        return f"may/{x['ma']}/" if tinh else (f"http://{x['dia_chi']}/" if x.get("dia_chi") else "/")

    def link_bc(x, b):
        return goc(x) + b["tinh"] if tinh else goc(x) + "xem?f=" + quote(b["rel"])

    tong = {"nick_doc": 0, "bat_lich": 0, "tong_fl": 0, "tang_fl_1n": 0, "ok24": 0, "loi24": 0, "du_gio_hang": 0, "du_cr": 0}
    hang, cq, bc, bh = [], [], [], []
    pbs = {(x.get("tt") or {}).get("may", {}).get("phien_ban_code") for x in ds if x.get("tt")}
    for x in ds:
        tt = x.get("tt") or {}; m = tt.get("may") or {}; cs = m.get("chi_so") or {}
        for k in tong: tong[k] += _so(cs.get(k))
        if not tt:
            tinh_trang = '<span class="nhan do">tắt / chưa có số</span>'
        elif not x.get("song"):
            tinh_trang = f'<span class="nhan vang">đang tắt</span><small>số lúc {e(x.get("anh_cu") or tt.get("luc", "?"))}</small>'
        else:
            tinh_trang = f'<span class="nhan xanh">đang chạy</span><small>số lúc {e(tt.get("luc", "?"))}</small>'
        code = (f'<span class="nhan {"vang" if len(pbs) > 1 else "xanh"}">{"lệch" if len(pbs) > 1 else "khớp"}</span><small>{e(m.get("phien_ban_code", "?"))}</small>') if m else ""
        hang.append(f'<tr><td><a href="{goc(x)}{"index.html" if tinh else ""}"><b>{e(x["ma"])}</b> {e(m.get("ten", ""))}</a></td><td>{tinh_trang}</td><td>{code}</td>'
                    f'<td>{cs.get("nick_doc", "—")}</td><td>{cs.get("bat_lich", "—")}</td>'
                    f'<td>{cs.get("tong_fl", "—")}<small>+{cs.get("tang_fl_1n", "—")} hôm qua</small></td>'
                    f'<td>{cs.get("ok24", "—")} / <span style="color:var(--do)">{cs.get("loi24", "—")}</span></td>'
                    f'<td>{cs.get("du_gio_hang", "—")} / {cs.get("du_cr", "—")}</td></tr>')
        for k, v in (tt.get("cho_duyet") or {}).items():
            cq.append(f'<div class="viec"><b>[{e(x["ma"])}] {e(v.get("viec", k))}</b><small>Đề xuất: {e(v.get("de_xuat", ""))} · từ {e(v.get("tu_ngay", ""))}</small></div>')
        for b in tt.get("bao_cao_hom_nay") or []:
            bc.append(f'<a class="the-link" href="{link_bc(x, b)}">📄 [{e(x["ma"])}] {e(b.get("ten"))}<small>{e(b.get("nhom"))} · {e(b.get("luc", ""))}</small></a>')
        for t in tt.get("bai_hoc_moi") or []:
            bh.append(f'<div class="li">[{e(x["ma"])}] {wb._inline(t)}</div>')
    th = "<thead><tr><th>Máy</th><th>Tình trạng</th><th>Code</th><th>Nick</th><th>Bật lịch</th><th>Follower</th><th>Đăng 24h ok/lỗi</th><th>Đủ giỏ / CR</th></tr></thead>"
    cong = (f'<tr><td><b>CẢ CỤM</b></td><td></td><td></td><td><b>{tong["nick_doc"]}</b></td><td><b>{tong["bat_lich"]}</b></td>'
            f'<td><b>{tong["tong_fl"]}</b><small>+{tong["tang_fl_1n"]}</small></td><td><b>{tong["ok24"]} / {tong["loi24"]}</b></td>'
            f'<td><b>{tong["du_gio_hang"]} / {tong["du_cr"]}</b></td></tr>') if len(ds) > 1 else ""
    nut = "".join(f'<a class="the-link" href="{goc(x)}{"index.html" if tinh else ""}">🖥 Mở bảng của {e(x["ma"])}<small>đủ tab: tổng quan, video, hôm nay, báo cáo, nhật ký, bài học</small></a>' for x in ds)
    than = f"""<header><div class="dau"><b>🏢 Công ty TikTok · Cả cụm ({len(ds)} máy)</b><small>cập nhật {dt.datetime.now().strftime("%H:%M %d/%m")}</small></div>
<nav>{thanh_may(ds, tinh, "")}</nav></header>
<main>
<div class="khoi"><h2>🖥 Các máy <small>(ngang hàng, mỗi máy nuôi nick riêng)</small></h2><div class="cuon"><table>{th}<tbody>{"".join(hang)}{cong}</tbody></table></div>
<small class="mo">Bấm tên máy để xem đủ bảng của máy đó. "lệch" = hai máy đang chạy hai bản code khác nhau (tự khớp lại sau lần gộp kho chung buổi sáng).</small></div>
<div class="khoi"><h2>🙋 Cần bạn quyết <span class="dem">{len(cq)}</span></h2>{"".join(cq) or '<div class="trong">Không máy nào cần bạn quyết 🎉</div>'}</div>
<div class="khoi"><h2>📄 Báo cáo hôm nay (mọi máy)</h2><div class="luoi-link">{"".join(bc) or '<div class="trong">Chưa có báo cáo hôm nay</div>'}</div></div>
<div class="khoi"><h2>💡 Bài học mới (mọi máy học của nhau)</h2>{"".join(bh) or '<div class="trong">Chưa có</div>'}</div>
<div class="khoi"><h2>Bảng từng máy</h2><div class="luoi-link">{nut}</div></div>
</main><script>setTimeout(()=>location.reload(),300000)</script>"""
    return wb.trang(than, "Công ty TikTok · Cả cụm")


def thanh_may(ds: list[dict], tinh: bool, dang_xem: str, tu_trang_may=False) -> str:
    """Dai nut chuyen may. tinh + tu_trang_may: dang o may/<ma>/index.html → link '../../index.html', '../M2/index.html'."""
    e = wb.e
    if tinh:
        len_goc = "../../" if tu_trang_may else ""
        lk_cum = len_goc + "index.html"
        lk = lambda x: (f"../{x['ma']}/index.html" if tu_trang_may else f"may/{x['ma']}/index.html")
    else:
        lk_cum = "/ca-cum"
        lk = lambda x: f"http://{x['dia_chi']}/" if x.get("dia_chi") else "/"
    ra = [f'<a href="{lk_cum}" class="{"on" if not dang_xem else ""}">🏢 Cả cụm</a>']
    ra += [f'<a href="{lk(x)}" class="{"on" if x["ma"] == dang_xem else ""}">🖥 {e(x["ma"])}</a>' for x in ds]
    return "".join(ra)


def ds_song(cho=8) -> list[dict]:
    """Trang ca cum ban SONG (web 8686): hoi /api/tom-tat tung may luc mo trang."""
    toi = cum.may_nay()["ma_may"]; ra = []
    ds = cum.ds_may(ca_may_nay=True) or [{"ma": toi, "dia_chi": ""}]
    for m in ds:
        if m.get("ma") == toi:
            ra.append({"ma": toi, "dia_chi": m.get("dia_chi"), "song": True, "tt": tom_tat_may_nay()}); continue
        try: tt = json.loads(cum._lay(m["dia_chi"], "/api/tom-tat", cho))
        except Exception:
            tt = None
            mm = cum.hoi_may(m, cho)   # may chua co code moi: van co so lieu /api/may
            if mm: tt = {"may": mm, "luc": mm.get("luc")}
        ra.append({"ma": m.get("ma"), "dia_chi": m.get("dia_chi"), "song": tt is not None, "tt": tt})
    return ra
