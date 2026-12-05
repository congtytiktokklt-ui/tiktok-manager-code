"""XUAT WEB BANG DIEU KHIEN LEN CLOUDFLARE PAGES (04/12/2026) — xem tu dau cung duoc, co MAT KHAU.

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


def tao_file() -> int:
    """Ve lai toan bo web vao data/web_tinh. Tra ve so file."""
    if os.path.isdir(RA):   # xoa ruot, giu thu muc (co the dang mo xem)
        for x in os.listdir(RA):
            p = os.path.join(RA, x)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    wb.CHE_DO_TINH[0] = True
    try:
        ghi("public/index.html", wb.trang_chinh())
        n = 1
        for _, rel, _ in wb.ds_bao_cao():
            b = wb.trang_xem(rel)
            if b: ghi("public/" + wb.link_xem(rel), b); n += 1
        if os.path.exists(wb.BANG):
            with open(wb.BANG, "rb") as f: ghi("public/bang.html", f.read()); n += 1
    finally:
        wb.CHE_DO_TINH[0] = False
    ghi("public/_headers", HEADERS); ghi("public/robots.txt", ROBOTS)
    mw = os.path.join(GOC, "functions", "_middleware.js")
    if cau_hinh().get("mat_khau", True): ghi("functions/_middleware.js", MIDDLEWARE)
    elif os.path.exists(mw): os.remove(mw)   # 04/12: nguoi dung chon KHONG mat khau → web mo cong khai (van noindex)
    return n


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
        print("Đẩy LỖI:\n" + ra[-1500:]); return 1
    ghi("lan_day.json", json.dumps({"luc": time.time(), "link": link[-1] if link else ""}))
    print(f"Đã đẩy lên Cloudflare. Xem: https://{ch['du_an']}.pages.dev  (bản này: {link[-1] if link else '?'})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--that", action="store_true", help="day len Cloudflare")
    ap.add_argument("--tu-dong", action="store_true", help="goi tu cong_ty.py: chi day khi bat + du gian cach")
    ap.add_argument("--tao-du-an", action="store_true", help="tao du an Cloudflare Pages (lan dau)")
    a = ap.parse_args()
    ch = cau_hinh()
    if not os.path.exists(TEP_CH):
        with open(TEP_CH, "w", encoding="utf-8") as f: json.dump(ch, f, ensure_ascii=False, indent=1)
    if a.tao_du_an:
        os.makedirs(GOC, exist_ok=True)
        r = wrangler("pages", "project", "create", ch["du_an"], "--production-branch", "main", timeout=180)
        print((r.stdout or "") + (r.stderr or "")); return r.returncode
    if a.tu_dong:
        try:
            import cum
            if not cum.la_may_chinh(): return 0
        except Exception: pass
        if not ch.get("bat"): return 0
        try:
            with open(TEP_LOG, encoding="utf-8") as f: cuoi = json.load(f).get("luc", 0)
        except (OSError, ValueError): cuoi = 0
        if time.time() - cuoi < ch.get("phut_giua_2_lan", 120) * 60 - 300: return 0
    n = tao_file()
    print(f"Đã tạo {n} trang trong {RA}")
    if a.that or a.tu_dong: return day_len(ch)
    print("(chạy THỬ — thêm --that để đẩy lên Cloudflare)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
