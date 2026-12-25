"""TAB "VIDEO & VIEW" cho web bang dieu khien (06/12/2026) — chi DOC, khong ghi gi.

Nguon (deu la file/DB co san, khong goi TikTok):
  - post_history (DB app, doc) → so bai dang OK / loi theo NGAY (gio VN) + ly do loi hay gap
  - data/luot_xem/<ddmm>.jsonl moi nhat (do_luot_xem.py, tu doc qua check_post) → view tung video

Quy tac: video moi dang < 24 gio CHUA du view → danh dau "chua du", khong tinh vao ket luan.
Nick khong doc duoc (loi) ghi ro, khong tinh la 0 view.
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import json
import os
import statistics
import sys

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
sys.path.insert(0, S)

VN = dt.timezone(dt.timedelta(hours=7))


def _e(s) -> str:
    import html
    return html.escape(str(s), quote=True)


def _tep_view_moi_nhat() -> str | None:
    ds = glob.glob(os.path.join(DA, "data", "luot_xem", "*.jsonl"))
    return max(ds, key=os.path.getmtime) if ds else None


def _doc_view(tep: str):
    """→ (so nick doc duoc, so nick loi, [(pid, video dict)])"""
    moi = {}   # moi nick lay dong doc duoc moi nhat (do lai sau khi loi → dong cu bo qua)
    with open(tep, encoding="utf-8") as f:
        for d in f:
            d = d.strip()
            if not d: continue
            try: x = json.loads(d)
            except ValueError: continue
            if x.get("ok") or x.get("pid") not in moi: moi[x.get("pid")] = x
    ok = sum(1 for x in moi.values() if x.get("ok")); loi = len(moi) - ok
    vs = [(p, v) for p, x in moi.items() if x.get("ok") for v in x.get("video", []) if not v.get("isDelete")]
    return ok, loi, vs


def _bai_dang_theo_ngay(so_ngay: int = 10) -> list[tuple[str, int, int]]:
    import db_app
    c = db_app.ket_noi()
    kq = collections.defaultdict(lambda: [0, 0])
    # 22/12: loc theo ngay (truoc lay 12.000 dong cuoi → ngay dau bi cat, 16/12 hien 728 bai thay vi 1.617)
    tu = (dt.datetime.now(VN).replace(hour=0, minute=0, second=0, microsecond=0) - dt.timedelta(days=so_ngay - 1)).astimezone(dt.timezone.utc)
    for posted_at, result in c.execute("select posted_at, result from post_history where posted_at>=?", (tu.strftime("%Y-%m-%dT%H:%M"),)):
        try: t = dt.datetime.fromisoformat(posted_at.replace("Z", "+00:00")).astimezone(VN)
        except (ValueError, AttributeError): continue
        kq[t.strftime("%Y-%m-%d")][0 if result == "success" else 1] += 1
    ngay = sorted(kq)[-so_ngay:]
    return [(d, kq[d][0], kq[d][1]) for d in ngay]


def _loi_hay_gap() -> list[tuple[str, int]]:
    import db_app
    c = db_app.ket_noi()
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")
    dem = collections.Counter()
    for (er,) in c.execute("select error from post_history where result!='success' and posted_at>=?", (since,)):
        dem[(er or "(không ghi lý do)").strip()[:90]] += 1
    return dem.most_common()


def _bang(th: list[str], hang: list[list[str]]) -> str:
    h = "".join(f"<th>{t}</th>" for t in th)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in hang)
    return f'<div class="cuon"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def _so(n: float) -> str:
    return f"{n:,.0f}".replace(",", ".")


def _co_som_html(theo_nick) -> str:
    """Nick co >=2 video bi co va >=80% video (>=6h tuoi) bi co — cung luat voi soi_0view.py (CO SOM)."""
    ds = sorted((p, len(a), sum(1 for v in a if v.get("shadow") == "yes")) for p, a in theo_nick.items())
    ds = [(p, n, y) for p, n, y in ds if y >= 2 and y / n >= 0.8]
    if not ds: return "<div class='trong'>Không có nick nào dính cờ sớm</div>"
    return (f"<h3>Nick dính cờ sớm: {len(ds)} nick <small>(≥2 video bị cờ, ≥80% video bị cờ)</small></h3><div class='li'>"
            + ", ".join(f"#{p} ({y}/{n})" for p, n, y in ds[:60]) + "</div>")


def tab_video() -> str:
    ra = []
    # ---- 1. bai dang theo ngay ----
    try:
        bd = _bai_dang_theo_ngay()
        hang = []
        for d, ok, loi in reversed(bd):
            tong = ok + loi
            ty = round(100 * loi / tong, 1) if tong else 0
            mau = "do" if ty >= 15 else "vang" if ty >= 8 else "xanh"
            hang.append([d[8:] + "/" + d[5:7], _so(ok), _so(loi), f'<span class="nhan {mau}">{ty}% lỗi</span>'])
        # 06/12: doi loi ky thuat sang loi de hieu + gop dong trung
        import web_tong_quan as _w
        gap = "".join(f"<div class='li'>{_e(t)} — <b>{n}</b> lần</div>" for t, n in _w.gom_loi(_loi_hay_gap())[:5]) or "<div class='trong'>Không có lỗi 3 ngày qua</div>"
        ra.append('<div class="khoi"><h2>📤 Bài đăng mỗi ngày <small>(giờ VN, từ lịch sử đăng của app)</small></h2>'
                  + _bang(["Ngày", "Đăng OK", "Lỗi", "Tỷ lệ"], hang)
                  + f"<h3>Lỗi hay gặp 3 ngày qua</h3>{gap}</div>")
    except Exception as ex:
        ra.append(f'<div class="khoi">Không đọc được lịch sử đăng: {_e(ex)}</div>')

    # ---- 2. view tung ngay dang ----
    tep = _tep_view_moi_nhat()
    if not tep:
        ra.append('<div class="khoi"><h2>👁 View</h2><div class="trong">Chưa có file đo lượt xem</div></div>')
        return "".join(ra)
    luc = dt.datetime.fromtimestamp(os.path.getmtime(tep))
    gio_cu = (dt.datetime.now() - luc).total_seconds() / 3600
    ok_nick, loi_nick, vs = _doc_view(tep)
    tong_nick = ok_nick + loi_nick
    canh = (f'<div class="viec"><b>Đo lúc {luc:%H:%M %d/%m} ({gio_cu:.0f} giờ trước)</b>'
            f'<small>Đọc được {ok_nick}/{tong_nick} nick; <b>{loi_nick} nick không đọc được</b> (không tính là 0 view, chỉ là CHƯA BIẾT). '
            f'Mỗi nick lấy tối đa 30 video mới nhất.</small></div>')
    # 22/12: tu 21/12 TikTok khong tra co "bop" → khong co co KHAC sach. Duoi nua so video co co thi ghi "chưa rõ", khong ghi 0%.
    co_co = sum(1 for _, v in vs if v.get("shadow") in ("yes", "no")); ro_bop = bool(vs) and co_co >= 0.5 * len(vs)
    theo_ngay = collections.defaultdict(list)
    for pid, v in vs:
        t = dt.datetime.fromtimestamp(v["createTime"], VN)
        theo_ngay[t.strftime("%Y-%m-%d")].append(v)
    hang = []
    for d in sorted(theo_ngay)[-9:][::-1]:
        a = theo_ngay[d]
        if len(a) < 20: continue   # ngay le vai video cu → khong co y nghia
        pl = [v["play"] for v in a]
        da_du = (dt.datetime.fromtimestamp(max(v["createTime"] for v in a), VN) < dt.datetime.fromtimestamp(luc.timestamp(), VN) - dt.timedelta(hours=24))
        z = sum(1 for p in pl if p == 0); k1 = sum(1 for p in pl if p >= 1000); k10 = sum(1 for p in pl if p >= 10000)
        bop = sum(1 for v in a if v.get("shadow") == "yes")
        chua = "" if da_du else ' <span class="nhan xam">chưa đủ 24h</span>'
        hang.append([d[8:] + "/" + d[5:7] + chua, _so(len(a)), _so(statistics.median(pl)), _so(sum(pl)),
                     f"{100 * z / len(a):.1f}% ({z})", f"{100 * k1 / len(a):.1f}%", str(k10), f"{100 * bop / len(a):.1f}%" if ro_bop else "chưa rõ"])
    COT = ["Ngày đăng", "Video đo", "View trung vị", "Tổng view", "0 view", "≥1k view", "≥10k", "Bị bóp"]
    if not ro_bop: COT = COT[:-1]; hang = [h[:-1] for h in hang]   # 25/12: TikTok khong cho doc co → bo cot "chưa rõ"
    ra.append('<div class="khoi"><h2>👁 View theo ngày đăng <small>(video mới nhất của mỗi nick)</small></h2>' + canh
              + _bang(COT, hang[:4]) + (f'<details><summary>Xem {len(hang) - 4} ngày trước đó</summary>{_bang(COT, hang[4:])}</details>' if len(hang) > 4 else "")
              + '<small class="mo">0 view cao bất thường = nghi bị bóp hoặc trùng video. Ngày "chưa đủ 24h" đừng so với ngày khác.</small></div>')

    # ---- 2b. theo TUOI video luc do (so sanh cong bang: video moi dang chua du view) ----
    t0 = luc.timestamp(); nhom = collections.OrderedDict((k, []) for k in ["< 12 giờ", "12–24 giờ", "1–2 ngày", "2–4 ngày", "4–7 ngày", "> 7 ngày"])
    for _, v in vs:
        h = (t0 - v["createTime"]) / 3600
        nhom["< 12 giờ" if h < 12 else "12–24 giờ" if h < 24 else "1–2 ngày" if h < 48 else "2–4 ngày" if h < 96 else "4–7 ngày" if h < 168 else "> 7 ngày"].append(v["play"])
    hang = [[k, _so(len(a)), _so(statistics.median(a)), f"{100 * sum(1 for p in a if p == 0) / len(a):.1f}%", f"{100 * sum(1 for p in a if p >= 1000) / len(a):.1f}%"]
            for k, a in nhom.items() if a]
    ra.append('<div class="khoi"><h2>⏱ View theo tuổi video lúc đo <small>(so sánh công bằng)</small></h2>'
              + _bang(["Tuổi video", "Số video", "View trung vị", "0 view", "≥1k view"], hang)
              + '<small class="mo">Video càng cũ càng nhiều view là bình thường. Chỉ so các ngày với nhau khi cùng nhóm tuổi.</small></div>')

    # ---- 2c. nick MOI (it video) vs nick lau nam: phat hien lo nick moi bi han che (06/12: lo id>=348 83-100% 0 view, ca fleet ~2-3%) ----
    theo_nick = collections.defaultdict(list)
    for p, v in vs: theo_nick[p].append(v)
    moi_n = {p: a for p, a in theo_nick.items() if len(a) <= 6}
    lau_n = {p: a for p, a in theo_nick.items() if len(a) > 6}
    def _tk(d):
        a = [v for x in d.values() for v in x if t0 - v["createTime"] >= 86400]
        if not a: return ("0", "—", "—", "—")
        return (str(len(d)), _so(len(a)), f"{100 * sum(1 for v in a if v['play'] == 0) / len(a):.1f}%", f"{100 * sum(1 for v in a if v.get('shadow') == 'yes') / len(a):.1f}%" if ro_bop else "chưa rõ")
    ra.append('<div class="khoi"><h2>🆕 Nick mới vs nick lâu năm <small>(chỉ video ≥24h)</small></h2>'
              + _bang(["Nhóm", "Số nick", "Video", "0 view", "Bị bóp"][:5 if ro_bop else 4], [[t, *_tk(n)][:5 if ro_bop else 4] for t, n in (("Nick mới (≤6 video)", moi_n), ("Nick lâu (>6 video)", lau_n))])
              + '<small class="mo">Nếu nick mới ~100% 0 view/bị bóp còn nick lâu chỉ vài % → vấn đề nằm ở LÔ nick mới (acc/proxy/Chrome), không phải cả hệ thống. '
                'Máy dò "jail" cần ≥3 video ≥48h mới báo nên nick mới bị phát hiện chậm 1–2 ngày.</small></div>')

    # ---- 2d. SHADOWBAN (co "shadow" cua check_post = TikTok khong day len FYP) ----
    theo_nick_goc = collections.defaultdict(list)
    for p, v in vs:
        if t0 - v["createTime"] >= 6 * 3600: theo_nick_goc[p].append(v)
    yes = [(p, v) for p, v in vs if v.get("shadow") == "yes"]
    nick_yes = {p for p, _ in yes}
    pl_y = [v["play"] for _, v in yes]
    def _bk(lo, hi):
        a = [v for _, v in vs if lo <= v["duration"] / 1000 < hi]
        return [f"{lo}–{hi if hi < 9999 else '∞'} giây", _so(len(a)), f"{100 * sum(1 for v in a if v.get('shadow') == 'yes') / len(a):.1f}%" if a else "—"]
    if not ro_bop: ra.append('<div class="khoi"><h2>🚫 Bị bóp (không lên xu hướng)</h2><div class="viec"><b>Chưa rõ</b>'
                             f'<small>TikTok không cho đọc dấu hiệu này nữa: chỉ {_so(co_co)}/{_so(len(vs))} video có. Máy tạm dựa vào số nick toàn 0 view.</small></div></div>')
    else: ra.append('<div class="khoi"><h2>🚫 Shadowban (không lên FYP)</h2>'
              f'<div class="viec"><b>{_so(len(yes))} / {_so(len(vs))} video đang bị cờ ({100 * len(yes) / max(1, len(vs)):.1f}%)</b>'
              f'<small>{len(nick_yes)}/{ok_nick} nick có ít nhất 1 video bị cờ · video bị cờ view trung vị {_so(statistics.median(pl_y) if pl_y else 0)} · '
              f'chỉ {sum(1 for x in pl_y if x >= 1000)} video bị cờ vẫn ≥1k view. Cờ đã gắn thì KHÔNG tự gỡ (7 lần đo: 0 video gỡ được).</small></div>'
              + _bang(["Độ dài video", "Số video", "Bị cờ"], [_bk(0, 30), _bk(30, 60), _bk(60, 180), _bk(180, 99999)])
              + _co_som_html(theo_nick_goc)
              + '<small class="mo">Cờ gắn rất sớm (cả video mới đăng <6 giờ), nên "video 3 hết cờ" là thật, không phải chưa kịp gắn. '
                'Lô nick mới có thể bị cờ HÀNG LOẠT trong một khoảng thời gian rồi hết cùng lúc.</small></div>')

    # ---- 3. top video + nick ----
    ra.append('<div class="khoi"><a href="/app">🏆 Video nhiều lượt xem nhất nằm ở trang Hôm nay ›</a></div>')

    tong_nick_view = collections.defaultdict(lambda: [0, 0, 0])
    for p, v in vs:
        r = tong_nick_view[p]; r[0] += 1; r[1] += v["play"]; r[2] += 1 if v["play"] == 0 else 0
    chet = [(p, r) for p, r in tong_nick_view.items() if r[0] >= 4 and r[2] == r[0]]
    if chet:
        ra.append('<div class="khoi"><h2>🧊 Nick toàn video 0 view <small>(≥4 video đo được)</small></h2><div class="li">'
                  + ", ".join(f"#{p} ({r[0]} video)" for p, r in sorted(chet)[:40]) + "</div></div>")
    return "".join(ra)


if __name__ == "__main__":
    import re
    t = tab_video()
    print(re.sub(r"<[^>]+>", " ", t)[:3000])
