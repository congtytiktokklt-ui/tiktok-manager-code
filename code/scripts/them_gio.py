# -*- coding: utf-8 -*-
"""THEM KHUNG GIO DANG cho nick DANG CO lich (08/12/2026, nguoi dung duyet tang bai/ngay).
Cung rang buoc voi xep_gio.xep(): cung server >= 60' (19/12, truoc 20'), cung thanh pho >= 5', lich chia phan KHONG phai 'short'
chiem 25' (19/12, xep_gio.chiem_25), bai_moi_phut, khung 3 phut.
Diem = he so gio (xep_gio.he_so_gio) - phat tai. Khung moi cach moi khung cua chinh nick >= 0,6 x 1440/tong phut.

    import them_gio; them_gio.du_lieu() -> (host, cu); them_gio.them(pid, co, tong, host, cu) -> ["HH:MM", ...] moi
"""
import json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app, xep_gio


def du_lieu():
    c = db_app.ket_noi()
    host = {r[0]: (r[1] or "").split(".")[0] for r in c.execute("select id, proxy_host from profiles")}
    # 19/12: co 'chiem 25 phut' chi khi chia phan + khong phai lich 'short' (xep_gio.chiem_25) — truoc tinh MOI lich → het khung gio
    cu = [(pid, [int(x[:2]) * 60 + int(x[3:]) for x in json.loads(ts or "[]")], xep_gio.chiem_25(sp, ct))
          for pid, ts, sp, ct in c.execute("select s.profile_id, s.time_slots, s.split_enabled, s.content_type from profile_schedules s "
                                           "join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null")]
    return host, cu


def nguon_san():
    """Nick lay video tai san (local). 30/12 do 4 ngay: bai dang tre so voi khung p95 8,6-8,9 phut, bang lich 'short' (8,2-9,2) → khong can chiem 25'."""
    return {p for (p,) in db_app.ket_noi().execute("select profile_id from profile_schedules where video_source='local'")}


_city = None
def _thanh_pho():
    global _city
    if _city is None:
        _city = {}
        for ct, lst in json.load(open(os.path.join(DA, "data", "nord_thanh_pho_us.json"), encoding="utf-8")).items():
            for s in lst: _city[s["hostname"].split(".")[0]] = ct
        try: _city.update(json.load(open(os.path.join(DA, "data", "sheet_tt_us", "nord_host_city.json"), encoding="utf-8")))
        except OSError: pass
    return _city


def them(pid, co, tong, host, cu, hs=None, noi=None):
    """Them khung cho nick `pid` dang co `co` len `tong` bai/ngay. Cap nhat `cu` tai cho (de goi lien nhieu nick khong dung nhau).
    noi (30/12, nguoi dung duyet, chi nhom thu data/dieu_tiet/noi_khung.json) = tap nguon_san(): cac nick do khong tinh 25',
    cung thanh pho cach 3' thay 5'. Cung server van >= 60'."""
    ct_phut = 5 if noi is None else 3
    phut = lambda s: int(s[:2]) * 60 + int(s[3:])
    co_p = [phut(s) for s in co]
    cach = int(0.6 * 1440 / tong)
    city = _thanh_pho()
    hs = hs or xep_gio.he_so_gio()[0]
    BMP = xep_gio.bai_moi_phut()
    chia = {e[0]: bool(e[2]) for e in cu if len(e) > 2}
    info = lambda q: (host.get(q), city.get(host.get(q)), 25 if chia.get(q) and q not in (noi or ()) else 0)
    dem = [0] * 1440; lq = []
    me = info(pid)
    for e in cu:
        q = e[0]
        for x in e[1]:
            dem[x % 1440] += 1
            if q != pid:
                o = info(q)
                if (me[0] and o[0] == me[0]) or (me[1] and o[1] == me[1]): lq.append((x, o))
    if not any(e[0] == pid for e in cu):
        for x in co_p: dem[x] += 1

    def can(a, b):
        sv = a[0] and a[0] == b[0]; ct = a[1] and a[1] == b[1]
        # 19/12: cung server >= 60' nhu xep_gio.xep (luat 16/12: 2 nick chung 1 server Nord), truoc day o day con 20'
        return max(60 if sv else 0, ct_phut if ct else 0, a[2] if (sv or ct) else 0)

    def hop_le(x):
        if dem[x] >= BMP: return False
        for y, o in lq:
            d = (y - x) % 1440
            if d < can(me, o) or (1440 - d) < can(o, me): return False
        if any(min((x - y) % 1440, (y - x) % 1440) < cach for y in co_p): return False
        return all(dem[w % 1440] + dem[(w + 1) % 1440] + dem[(w + 2) % 1440] + 1 <= max(6, 3 * BMP) for w in range(x - 2, x + 1))

    moi = []
    for _ in range(max(0, tong - len(co))):
        tot, xt = None, None
        for x in range(1440):
            if not hop_le(x): continue
            diem = hs[xep_gio.gio_et_cua_phut_vn(x)] - xep_gio.PHAT_TAI * sum(dem[(x + i) % 1440] for i in range(-7, 8))
            if tot is None or diem > tot: tot, xt = diem, x
        if xt is None: break
        co_p.append(xt); dem[xt] += 1; moi.append(f"{xt // 60:02d}:{xt % 60:02d}")
    # cap nhat cu cho lan goi sau
    for i, e in enumerate(cu):
        if e[0] == pid: cu[i] = (pid, co_p[:], e[2] if len(e) > 2 else False); break
    else: cu.append((pid, co_p[:], False))
    return moi
