"""NICK NAM IM (26/12/2026, phien san loi NM01): nick da dang nhap, da gan kenh, lich TAT, chua len bai nao va khong con hen bat.
Truoc day `gan_kenh_canh_bao` chi duoc ghi, khong ai doc lai → 54 nick ca 2 may nam im, cu nhat tu 09/12, khong canh bao.

    py -X utf8 scripts/nick_nam_im.py                       # chi xem: bao nhieu nick, vi sao
    py -X utf8 scripts/nick_nam_im.py --that                # thu tai lai, dat thi HEN bat (hen_bat_lich.py bat va kiem trung kenh nhu moi nick)
    py -X utf8 scripts/nick_nam_im.py --cho-cu 2026-12-01   # nguoi dung cho phep cuu ca nick nhan tu ngay nay
    py -X utf8 scripts/nick_nam_im.py --cho-doi-kenh        # nguoi dung cho phep doi kenh nick co kenh qua it video (nick chua dang bai nao)

Mac dinh chi cuu nick nhan tu 26/12 (dung quy trinh nick moi da duyet). Nick cu hon va viec doi kenh phai co phep: data/nick_moi/nam_im.json.
nick_moi.py goi cuu() moi luot nhap nick. YouTube chan 3 lan lien → dung, luot sau thu tiep. Khong mo profile, khong dang bai."""
from __future__ import annotations

import collections, datetime as dt, glob, json, os, re, subprocess, sys
from contextlib import closing
from urllib.parse import unquote
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
import db_app, so_an_toan  # noqa: E402
SO = os.path.join(DA, "data", "nick_moi", "trang_thai.json"); PHEP = os.path.join(DA, "data", "nick_moi", "nam_im.json")
TOI_DA, IT_NHAT = 25, 30
VI = {"tai": "YouTube chặn lúc tải thử", "it_video": "kênh nguồn còn quá ít video", "khac": "chưa rõ, máy sẽ thử tải lại", "dang_nhap_hong": "mất đăng nhập"}


def phep() -> dict: return {"tu_ngay": "2026-12-26", "doi_kenh": False, **(so_an_toan.doc(PHEP, {}) or {})}


def danh_sach(c=None) -> list[dict]:
    """[{pid, loai, cho: so video cho, kenh, ngay: ngay nhan}] tren may nay, nhan som nhat truoc."""
    import hen_bat_lich
    if c is None:
        with closing(db_app.ket_noi()) as c: return danh_sach(c)
    hen = {int(p) for h in hen_bat_lich.doc() if not h.get("xong") for p in h["pids"] if str(p) not in h.get("can_xem", {})}
    so = so_an_toan.doc(SO, {})
    ds = c.execute("""select p.id, s.youtube_url, (select count(*) from channel_videos v where v.profile_id=p.id and v.auto=0 and v.status='pending')
        from profiles p join profile_schedules s on s.profile_id=p.id
        where p.deleted_at is null and s.enabled=0 and coalesce(s.youtube_url,'')<>'' and coalesce(p.cookie,'')<>''
        and not exists(select 1 from post_history h where h.profile_id=p.id and h.result='success')""").fetchall()
    ds = [x for x in ds if x[0] not in hen and str(x[0]) in so]   # chi nick di qua duong nhap nick; nick ngoai so co the la nguoi dung co y tat
    loai = hen_bat_lich.con_hop_le([x[0] for x in ds]) if ds else {}
    ra = []
    for p, u, n in ds:
        if p in loai: continue
        x = so[str(p)]; ra.append({"pid": p, "kenh": u, "cho": n, "ngay": str(x.get("dang_nhap_luc") or x.get("nhan_luc") or "")[:10],
                                   "loai": "it_video" if n < IT_NHAT else "tai" if "thu tai" in str(x.get("loi") or "") else "khac"})
    return sorted(ra, key=lambda x: (x["ngay"], x["pid"]))


def dem_web() -> dict:
    ds = danh_sach(); return {"so": len(ds), "vi": [[VI[k], n] for k, n in collections.Counter(x["loai"] for x in ds).most_common()]}


def _ke_hoach(pid: int, kenh: str) -> str | None:
    """Thu muc gan_kenh moi nhat co ke hoach dung nick + dung kenh dang o trong app."""
    k = unquote(kenh).lower()
    for f in sorted(glob.glob(os.path.join(DA, "data", "gan_kenh", "*", "ke_hoach.json")), key=os.path.getmtime, reverse=True):
        try:
            with open(f, encoding="utf-8") as g: gan = json.load(g).get("gan") or []
        except (OSError, ValueError): continue
        if any(x.get("pid") == pid and x.get("handle") and unquote(x["handle"]).lower() in k for x in gan): return os.path.dirname(f)
    return None


def bi_chan(loi: str) -> bool: return "not a bot" in loi or "confirm you" in loi


def _lap_ke_hoach(c, pid: int, kenh: str) -> str | None:
    """Nick khong con ke hoach cu (da doi kenh, lo lam tay): lap ke hoach tu chinh lich dang luu trong app, khong doi gi trong lich."""
    m = re.search(r"youtube\.com/(?:channel/)?(@[^/?]+|UC[\w-]+)", kenh or ""); r = c.execute("select time_slots, content_type from profile_schedules where profile_id=?", (pid,)).fetchone()
    if not m or not r or not json.loads(r[0] or "[]"): return None
    t = os.path.join(DA, "data", "gan_kenh", f"cuu_{dt.datetime.now():%d%m}_{pid}"); os.makedirs(t, exist_ok=True)
    so_an_toan.ghi(os.path.join(t, "ke_hoach.json"), {"gan": [{"pid": pid, "handle": unquote(m[1]), "kenh": kenh, "gio": json.loads(r[0]), "chia": r[1] == "both"}], "thieu_kenh": [], "bo": {}})
    so_an_toan.ghi(os.path.join(t, "ket_qua.json"), {"bat": [], "hen_bat": [], "de_tat": {}, "bo": {}, "thieu_kenh": []})   # co ket qua = khong phai luot do dang
    return t


def thu_tai(c, pid: int) -> tuple[bool, str]:
    import ap_dung_2411 as ad
    """Thu toi da 5 video dau: video rieng tu / da xoa thi thu cai sau (app cung tu qua), YouTube chan thi dung ngay."""
    rows, _ = ad.hang_doi(c, pid); loi = "không có video chờ"
    for r in rows[:5]:
        try: ok, loi = ad.thu_tai(r[2])
        except subprocess.TimeoutExpired: return False, "tải thử quá lâu"
        if ok or bi_chan(loi): return ok, loi
    return False, loi


def cuu(that=False, thu=thu_tai) -> dict:
    """→ {hen: [pid], con: [pid chua duoc], cho_phep: [pid cu can nguoi dung cho], doi: [pid da doi kenh]}."""
    import hen_bat_lich
    q = phep(); kq = {"hen": [], "con": [], "cho_phep": [], "doi": []}; nhom = collections.defaultdict(list); chan = 0
    with closing(db_app.ket_noi()) as c:
        for x in danh_sach(c):
            p = x["pid"]
            if x["ngay"] < q["tu_ngay"] or (x["loai"] == "it_video" and not q["doi_kenh"]): kq["cho_phep"].append(p); continue
            if len(kq["hen"]) + len(kq["doi"]) >= TOI_DA or chan >= 3: kq["con"].append(p); continue
            if not that: print(f"#{p}: sẽ {'đổi kênh' if x['loai'] == 'it_video' else 'thử tải lại'} ({VI[x['loai']]}, {x['cho']} video chờ)"); continue
            if x["loai"] == "it_video":
                r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(p), "--that", "--ly-do", "nick mới chưa đăng, kênh quá ít video (người dùng cho)"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
                kq["doi" if "Đã ghi sổ" in r.stdout else "con"].append(p); print(f"#{p}: đổi kênh →", (r.stdout.strip().splitlines() or ["?"])[-1][:150]); continue
            ok, loi = thu(c, p); chan = 0 if ok else chan + bi_chan(loi)
            t = (_ke_hoach(p, x["kenh"]) or _lap_ke_hoach(c, p, x["kenh"])) if ok else None
            if not t: kq["con"].append(p); print(f"#{p}: chưa được — {loi[:90] if not ok else 'không thấy kế hoạch gắn kênh'}"); continue
            tep = os.path.join(t, "trang_thai.json"); d = so_an_toan.doc(tep, {}); r = d.setdefault(str(p), {})
            r.update(luu="ok", canh=[], bat="de_tat", thu={**(r.get("thu") or {}), "ok": True, "loi": ""}, cuu_luc=dt.datetime.now().isoformat(timespec="minutes")); r.pop("loi", None)
            so_an_toan.ghi(tep, d); nhom[t].append(p); kq["hen"].append(p)
    for t, ds in nhom.items(): hen_bat_lich.them(t, ds, 0)
    if that: print(f"{dt.datetime.now():%d/%m %H:%M} nick nằm im: hẹn bật {len(kq['hen'])}, đổi kênh {len(kq['doi'])}, chưa được {len(kq['con'])}, chờ người dùng cho phép {len(kq['cho_phep'])}")
    return kq


def main() -> int:
    a = sys.argv[1:]
    if "--cho-cu" in a or "--cho-doi-kenh" in a:
        q = phep()
        if "--cho-cu" in a: q["tu_ngay"] = dt.date.fromisoformat(a[a.index("--cho-cu") + 1]).isoformat()
        if "--cho-doi-kenh" in a: q["doi_kenh"] = True
        so_an_toan.ghi(PHEP, q); print("Đã ghi phép:", q); return 0
    ds = danh_sach(); print(f"{len(ds)} nick nằm im:", dict(collections.Counter(VI[x["loai"]] for x in ds)), "| từ", ds[0]["ngay"] if ds else "-")
    print([(x["pid"], x["loai"], x["cho"], x["ngay"]) for x in ds]); kq = cuu("--that" in a); print(kq); return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    sys.exit(main())
