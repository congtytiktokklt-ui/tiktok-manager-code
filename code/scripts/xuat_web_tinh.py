"""XUAT WEB BANG DIEU KHIEN LEN CLOUDFLARE PAGES (04/12/2026) — xem tu dau cung duoc, co MAT KHAU.

06/12: WEB CHUNG CHO MOI MAY (ngang hang). 1 link Cloudflare cho ca cum:
  index.html          trang "Ca cum" (web_cum.py): so tung may + cong, can quyet / bao cao / bai hoc cua MOI may
  may/<ma>/...        bang day du cua tung may — CHINH MAY DO tu ve (/api/web-tinh tren web 8686 cua no)
  May dang tat → dung ban nho lan cuoi (data/web_tinh/nho/<ma>.zip), ghi "số lúc ...".
Ai day: viec chung "day_web" → may DAU TIEN dang song CO THE DAY (da bat data/cloudflare.json + dang nhap wrangler)
  theo thu tu cum (cum.phu_trach). May do tat → may sau (neu da cai Cloudflare) tu day thay. Cloudflare thay CA trang
  moi lan day nen chi 1 may day 1 luc.
  py -X utf8 scripts/xuat_web_tinh.py --zip-may-nay <tep.zip>   (web 8686 goi) ve trang may nay vao 1 zip

Cach lam: dung chinh code web_bang.py ve ra file HTML tinh (index.html + xem/*.html) vao data/web_tinh/public,
kem functions/_middleware.js (hoi mat khau, mat khau luu o Cloudflare — KHONG nam trong code/may nay).
Thieu mat khau tren Cloudflare → web tra loi 503, KHONG lo du lieu (khoa an toan).
Khong co API cum, khong co file lo_*.json / da_ban: chi nhung trang web 8686 dang hien (da an email/mat khau).

Chay:
  py -X utf8 scripts/xuat_web_tinh.py              THU: chi tao file trong data/web_tinh (mo public/index.html xem)
  py -X utf8 scripts/xuat_web_tinh.py --that       tao file + day len Cloudflare (can da cai, xem duoi)
  py -X utf8 scripts/xuat_web_tinh.py --tu-dong    goi tu cong_ty.py moi gio: chi day khi bat + du gian cach

Cai lan dau (lam 1 lan, xem tai_lieu/cong_ty/web_cloudflare.md):
  1. npx wrangler login                                   (mo trinh duyet, ban tu dang nhap Cloudflare)
  2. py -X utf8 scripts/xuat_web_tinh.py --tao-du-an       (tao du an Pages ten trong data/cloudflare.json)
  3. npx wrangler pages secret put MAT_KHAU --project-name <ten>   (ban tu go mat khau xem web)
  4. py -X utf8 scripts/xuat_web_tinh.py --that            → in ra link https://<ten>.pages.dev
Cau hinh data/cloudflare.json: {"du_an": "...", "bat": true/false (tu day moi gio?), "phut_giua_2_lan": 120,
  "mat_khau": true/false}  — 04/12 nguoi dung chon false: KHONG hoi mat khau, ai co link deu xem duoc (bo buoc 3).
(Cloudflare mien phi 500 lan day/thang → mac dinh 2 tieng/lan ≈ 360 lan.)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_bang as wb  # noqa: E402

DA = wb.DA
GOC = os.path.join(DA, "data", "web_tinh")
RA = os.path.join(GOC, "public")
TEP_CH = os.path.join(DA, "data", "cloudflare.json")
TEP_LOG = os.path.join(DA, "data", "web_tinh", "lan_day.json")
CH_MAC = {"du_an": "cong-ty-tiktok-m1", "bat": False, "phut_giua_2_lan": 120, "mat_khau": True}
NHO = os.path.join(GOC, "nho")   # ban nho trang tung may (dung khi may do tat)

MIDDLEWARE = r"""// Hoi mat khau truoc khi xem (Basic Auth). Mat khau = bien MAT_KHAU dat tren Cloudflare.
// Chua dat MAT_KHAU → 503 (khoa an toan, khong lo du lieu).
export async function onRequest(ctx) {
  const mk = ctx.env.MAT_KHAU;
  if (!mk) return new Response("Chua dat mat khau (MAT_KHAU) tren Cloudflare - web dang khoa.", { status: 503 });
  const h = ctx.request.headers.get("Authorization") || "";
  if (h.startsWith("Basic ")) {
    let giai = "";
    try { giai = atob(h.slice(6)); } catch (e) {}
    const nhap = giai.slice(giai.indexOf(":") + 1);
    const a = new TextEncoder().encode(nhap), b = new TextEncoder().encode(mk);
    let khac = a.length ^ b.length;
    for (let i = 0; i < Math.max(a.length, b.length); i++) khac |= (a[i] || 0) ^ (b[i] || 0);
    if (khac === 0) {
      const r = await ctx.next();
      const r2 = new Response(r.body, r);
      r2.headers.set("Cache-Control", "no-store");
      r2.headers.set("X-Robots-Tag", "noindex, nofollow");
      return r2;
    }
  }
  return new Response("Can mat khau de xem bang dieu khien.", {
    status: 401, headers: { "WWW-Authenticate": 'Basic realm="Cong ty TikTok", charset="UTF-8"' } });
}
"""
HEADERS = "/*\n  X-Robots-Tag: noindex, nofollow\n  Cache-Control: no-store\n  Referrer-Policy: no-referrer\n"
ROBOTS = "User-agent: *\nDisallow: /\n"


def cau_hinh() -> dict:
    try:
        with open(TEP_CH, encoding="utf-8") as f: return {**CH_MAC, **json.load(f)}
    except (OSError, ValueError): return dict(CH_MAC)


def ghi(rel: str, noi_dung) -> None:
    p = os.path.join(GOC, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f: f.write(noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode("utf-8"))


def ve_may_nay(thu_muc: str) -> int:
    """Ve bang day du cua MAY NAY (link tuong doi) vao thu_muc + _tom_tat.json. Tra ve so file."""
    import web_cum

    def ghi_vao(rel, nd):
        p = os.path.join(thu_muc, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(nd if isinstance(nd, bytes) else nd.encode("utf-8"))
    wb.CHE_DO_TINH[0] = True
    try:
        ghi_vao("index.html", wb.trang_chinh()); n = 1
        for _, rel, _ in wb.ds_bao_cao():
            b = wb.trang_xem(rel)
            if b: ghi_vao(wb.link_xem(rel), b); n += 1
        if os.path.exists(wb.BANG):
            with open(wb.BANG, "rb") as f: ghi_vao("bang.html", f.read()); n += 1
        ghi_vao("_tom_tat.json", json.dumps(web_cum.tom_tat_may_nay(), ensure_ascii=False))
    finally:
        wb.CHE_DO_TINH[0] = False
    return n


def zip_may_nay(ra: str) -> int:
    """Cho /api/web-tinh: ve trang may nay vao 1 zip."""
    import tempfile, zipfile
    with tempfile.TemporaryDirectory() as tm:
        n = ve_may_nay(tm)
        tam = ra + ".tam"; os.makedirs(os.path.dirname(ra), exist_ok=True)
        with zipfile.ZipFile(tam, "w", zipfile.ZIP_DEFLATED) as z:
            for r, _, ds in os.walk(tm):
                for t in ds: f = os.path.join(r, t); z.write(f, os.path.relpath(f, tm).replace("\\", "/"))
        os.replace(tam, ra)
    return n


def _giai_zip(du_lieu: bytes, dich: str) -> dict:
    """Giai zip trang 1 may vao dich (chi nhan .html/.json, khong cho thoat ra ngoai). Tra ve _tom_tat.json."""
    import io, zipfile
    z = zipfile.ZipFile(io.BytesIO(du_lieu)); goc = os.path.realpath(dich)
    for ten in z.namelist():
        if ten.endswith("/") or not ten.endswith((".html", ".json")): continue
        p = os.path.realpath(os.path.join(dich, ten))
        if not p.startswith(goc + os.sep): continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(z.read(ten))
    try: return json.loads(z.read("_tom_tat.json"))
    except (KeyError, ValueError): return {}


def tao_file() -> int:
    """Ve lai toan bo web CHUNG vao data/web_tinh/public. Tra ve so may co trang."""
    import cum
    import web_cum
    if os.path.isdir(RA):   # xoa ruot, giu thu muc (co the dang mo xem)
        for x in os.listdir(RA):
            p = os.path.join(RA, x)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(NHO, exist_ok=True)
    toi = cum.may_nay()["ma_may"]; ds_ve = []
    for m in cum.ds_may(ca_may_nay=True) or [{"ma": toi, "dia_chi": ""}]:
        ma = m.get("ma"); dich = os.path.join(RA, "may", ma); x = {"ma": ma, "dia_chi": m.get("dia_chi"), "song": True, "tt": None}
        if ma == toi:
            ve_may_nay(dich)
            with open(os.path.join(dich, "_tom_tat.json"), encoding="utf-8") as f: x["tt"] = json.load(f)
        else:
            nho = os.path.join(NHO, ma + ".zip")
            try:
                du_lieu = cum._lay(m["dia_chi"], "/api/web-tinh", cho=300)
                with open(nho + ".tam", "wb") as f: f.write(du_lieu)
                os.replace(nho + ".tam", nho)
                x["tt"] = _giai_zip(du_lieu, dich)
                print(f"  {ma}: lấy trang mới")
            except Exception as loi:
                x["song"] = cum.hoi_may(m) is not None
                if os.path.exists(nho):
                    with open(nho, "rb") as f: x["tt"] = _giai_zip(f.read(), dich)
                    x["anh_cu"] = time.strftime("%H:%M %d/%m", time.localtime(os.path.getmtime(nho)))
                    print(f"  {ma}: không lấy được ({type(loi).__name__}) → dùng bản nhớ {x['anh_cu']}")
                else:
                    mm = cum.hoi_may(m)   # may chua co code moi (chua co /api/web-tinh): it nhat co so lieu
                    if mm: x["tt"] = {"may": mm, "luc": mm.get("luc")}
                    print(f"  {ma}: không lấy được trang ({type(loi).__name__}), chưa có bản nhớ" + (" → chỉ có số liệu" if mm else ""))
        ds_ve.append(x)
    ghi("public/index.html", web_cum.trang_ca_cum(ds_ve, tinh=True))
    ghi("public/_headers", HEADERS); ghi("public/robots.txt", ROBOTS)
    mw = os.path.join(GOC, "functions", "_middleware.js")
    if cau_hinh().get("mat_khau", True): ghi("functions/_middleware.js", MIDDLEWARE)
    elif os.path.exists(mw): os.remove(mw)   # 04/12: nguoi dung chon KHONG mat khau → web mo cong khai (van noindex)
    return len(ds_ve)


def wrangler(*lenh: str, nhap: str | None = None, timeout: int = 600) -> subprocess.CompletedProcess:
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    return subprocess.run([npx, "--yes", "wrangler@4", *lenh], cwd=GOC, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, input=nhap, creationflags=0x08000000)


def da_co_mat_khau(du_an: str) -> bool | None:
    """True/False neu doc duoc danh sach bien bi mat cua du an; None neu khong doc duoc (chua login...)."""
    r = wrangler("pages", "secret", "list", "--project-name", du_an, timeout=180)
    if r.returncode != 0: return None
    return "MAT_KHAU" in r.stdout


def day_len(ch: dict) -> int:
    co = da_co_mat_khau(ch["du_an"]) if ch.get("mat_khau", True) else True
    if co is None:
        print("Không đọc được dự án trên Cloudflare. Đã chạy 'npx wrangler login' và '--tao-du-an' chưa?"); return 2
    if not co:
        print(f"Dự án {ch['du_an']} CHƯA có mật khẩu → KHÔNG đẩy (để khỏi lộ). Chạy:\n"
              f"  npx wrangler pages secret put MAT_KHAU --project-name {ch['du_an']}"); return 3
    r = wrangler("pages", "deploy", "public", "--project-name", ch["du_an"], "--branch", "main",
                 "--commit-dirty=true", "--commit-message", time.strftime("bang %d/%m %H:%M"))
    ra = (r.stdout or "") + (r.stderr or "")
    link = re.findall(r"https://[\w.-]+\.pages\.dev", ra)
    if r.returncode != 0:
        dang_nhap = bool(re.search(r"(?i)not logged in|authenticat|wrangler login|CLOUDFLARE_API_TOKEN", ra))
        ghi("lan_day.json", json.dumps({"luc": time.time(), "ok": not dang_nhap, "loi": ra[-300:]}))   # loi dang nhap → bao "khong day duoc", may sau lam thay
        print("Đẩy LỖI:\n" + ra[-1500:]); return 1
    ghi("lan_day.json", json.dumps({"luc": time.time(), "link": link[-1] if link else "", "ok": True}))
    print(f"Đã đẩy lên Cloudflare. Xem: https://{ch['du_an']}.pages.dev  (bản này: {link[-1] if link else '?'})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--that", action="store_true", help="day len Cloudflare")
    ap.add_argument("--tu-dong", action="store_true", help="goi tu cong_ty.py: chi day khi bat + du gian cach")
    ap.add_argument("--tao-du-an", action="store_true", help="tao du an Cloudflare Pages (lan dau)")
    ap.add_argument("--zip-may-nay", help="chi ve trang may nay vao tep zip nay (web 8686 goi)")
    a = ap.parse_args()
    if a.zip_may_nay:
        n = zip_may_nay(a.zip_may_nay); print(f"Đã vẽ {n} trang vào {a.zip_may_nay}"); return 0
    ch = cau_hinh()
    if not os.path.exists(TEP_CH):
        with open(TEP_CH, "w", encoding="utf-8") as f: json.dump(ch, f, ensure_ascii=False, indent=1)
    if a.tao_du_an:
        os.makedirs(GOC, exist_ok=True)
        r = wrangler("pages", "project", "create", ch["du_an"], "--production-branch", "main", timeout=180)
        print((r.stdout or "") + (r.stderr or "")); return r.returncode
    if a.tu_dong:
        if not ch.get("bat"): return 0
        try:
            import cum   # 06/12: may dau tien dang song CO THE DAY moi day (may do tat → may sau tu day thay)
            ai = cum.ai_phu_trach("day_web", "co_the_day_web")
            if ai != cum.may_nay()["ma_may"]: return 0
        except Exception as loi: print(f"[!] không hỏi được cụm ({loi}) → vẫn đẩy")
        try:
            with open(TEP_LOG, encoding="utf-8") as f: cuoi = json.load(f).get("luc", 0)
        except (OSError, ValueError): cuoi = 0
        if time.time() - cuoi < ch.get("phut_giua_2_lan", 120) * 60 - 300: return 0
    n = tao_file()
    print(f"Đã tạo web chung {n} máy trong {RA}")
    if a.that or a.tu_dong: return day_len(ch)
    print("(chạy THỬ — thêm --that để đẩy lên Cloudflare)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
