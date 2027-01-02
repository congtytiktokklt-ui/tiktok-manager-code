"""CHEP SAO LUU CHEO GIUA CAC MAY (22/12/2026, nguoi dung "Cho chep moi dem"): may nao cung chi co 1 o C → hong o la mat ca ban goc lan ban sao.
Moi may tu KEO ban moi nhat cua tung may khac ve %USERPROFILE%\\SaoLuu_MayKhac\\<ma>\\ (qua SSH, chi Tailscale):
  - du_an_<ngay>.zip (sao_luu_tuan.py 03:30)  - TiktokManager-backup-<ngay>.ttmbak (app tu sao luu 03:00 vao C:\\backup)
Chep vao tep .part → so SHA256 voi may kia → khop moi doi ten; giu GIU ban moi nhat moi loai. Khong xoa/sua gi o may kia.
Trong ban sao co mat khau acc: chi nam trong thu muc nguoi dung Windows, khong gui di dau khac.

    py -X utf8 scripts/chep_sao_luu.py          # THU: in se chep gi
    py -X utf8 scripts/chep_sao_luu.py --that
Loi (may kia tat, sai SHA, ban moi nhat cu hon 2 ngay) → ma thoat 1 → web hien o "Nhan vien loi".
"""
import datetime as dt, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import cum, may_kia

DICH = os.path.join(os.path.expandvars("%USERPROFILE%"), "SaoLuu_MayKhac")
GIU = 3
CU_NGAY = 2
MAU = {"du_an": r"du_an_(\d{4}-\d\d-\d\d)\.zip", "app": r"TiktokManager-backup-(\d{4}-\d\d-\d\d)\.ttmbak"}
LENH_XEM = ("@(@{l='du_an';p=\"$env:USERPROFILE\\SaoLuu_TiktokManager\\du_an_*.zip\"},@{l='app';p='C:\\backup\\TiktokManager-backup-*.ttmbak'}) | "
            "% { $l=$_.l; Get-ChildItem $_.p -ErrorAction SilentlyContinue | Sort-Object Name | Select-Object -Last 1 | "
            "% { 'TEP|'+$l+'|'+$_.FullName+'|'+$_.Length+'|'+(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash } }")


def doc_danh_sach(chu):
    """Chu may kia in ra → [{loai, duong, ten, ngay, byte, sha}], bo dong la / ten khong dung mau."""
    ra = []
    for d in chu.splitlines():
        o = d.strip().split("|")
        if len(o) != 5 or o[0] != "TEP" or o[1] not in MAU: continue
        ten = o[2].replace("\\", "/").rsplit("/", 1)[-1]; m = re.fullmatch(MAU[o[1]], ten)
        if not m or not o[3].isdigit() or not re.fullmatch(r"[0-9A-Fa-f]{64}", o[4]): continue
        ra.append({"loai": o[1], "duong": o[2], "ten": ten, "ngay": m.group(1), "byte": int(o[3]), "sha": o[4].lower()})
    return ra


def sha(tep):
    h = hashlib.sha256()
    with open(tep, "rb") as f:
        for k in iter(lambda: f.read(1 << 20), b""): h.update(k)
    return h.hexdigest()


def keo(ma, x, thu_muc):
    toi = os.path.join(thu_muc, x["ten"]); tam = toi + ".part"
    if os.path.exists(toi) and os.path.getsize(toi) == x["byte"] and sha(toi) == x["sha"]: return "đã có"
    if shutil.disk_usage(thu_muc).free < x["byte"] + 20e9: raise RuntimeError("ổ còn dưới 20 GB, không chép")
    # ghi ra tep tam: ssh/scp cua Windows treo khi stdout la pipe (bai hoc 06/12). -l 200000 = 200 Mbps, khong tranh mang voi dang bai
    with tempfile.TemporaryFile() as f:
        r = subprocess.run(["scp", "-q", "-B", "-l", "200000", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=15", "-o", "StrictHostKeyChecking=yes",
                            f"{may_kia.NGUOI_DUNG[ma]}@{may_kia._dia_chi(ma)}:{x['duong'].replace(chr(92), '/')}", tam],
                           stdin=subprocess.DEVNULL, stdout=f, stderr=f, timeout=2700)   # 02/01 nguoi dung duyet toi da 45 phut
        f.seek(0); loi = f.read().decode("utf-8", "replace").strip()
    if r.returncode or not os.path.exists(tam): raise RuntimeError(f"scp lỗi {r.returncode}: {loi[-200:]}")
    if sha(tam) != x["sha"]: os.remove(tam); raise RuntimeError("SHA256 không khớp, đã bỏ bản chép")
    os.replace(tam, toi); return "đã chép, SHA256 khớp"


def don_cu(thu_muc):
    """Giu GIU ban moi nhat moi loai (chi trong SaoLuu_MayKhac)."""
    for mau in ("du_an_*.zip", "TiktokManager-backup-*.ttmbak"):
        for f in sorted(glob.glob(os.path.join(thu_muc, mau)))[:-GIU]: os.remove(f)


def main():
    that = "--that" in sys.argv; hong = 0
    for m in cum.ds_may():
        ma = m["ma"]
        try:
            kq, chu = may_kia.chay(ma, LENH_XEM, cho=300); ds = doc_danh_sach(chu)
            if kq: raise RuntimeError(f"SSH lỗi {kq}: {chu.strip()[-200:]}")
        except Exception as e:
            hong += 1; print(f"{dt.datetime.now():%d/%m %H:%M} {ma}: LỖI không hỏi được — {repr(e)[:250]}"); continue
        for loai in MAU:
            if not any(x["loai"] == loai for x in ds): hong += 1; print(f"{ma}: LỖI không thấy bản sao lưu loại {loai}")
        thu_muc = os.path.join(DICH, ma)
        for x in ds:
            tuoi = (dt.date.today() - dt.date.fromisoformat(x["ngay"])).days
            if tuoi > CU_NGAY: hong += 1; print(f"{ma}: LỖI bản {x['loai']} mới nhất đã cũ {tuoi} ngày")
            if not that: print(f"(THỬ) {ma} {x['ten']} {x['byte'] / 1e6:.0f} MB → {thu_muc}"); continue
            os.makedirs(thu_muc, exist_ok=True); t0 = dt.datetime.now()
            try: print(f"{t0:%d/%m %H:%M} {ma} {x['ten']} {x['byte'] / 1e6:.0f} MB: {keo(ma, x, thu_muc)} ({(dt.datetime.now() - t0).seconds}s)")
            except Exception as e: hong += 1; print(f"{t0:%d/%m %H:%M} {ma} {x['ten']}: LỖI {repr(e)[:250]}")
        if that and os.path.isdir(thu_muc): don_cu(thu_muc)
    return 1 if hong else 0


if __name__ == "__main__": sys.exit(main())
