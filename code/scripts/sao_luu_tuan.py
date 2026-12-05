"""SAO LUU thu muc du an — HANG NGAY 03:30 tu 04/12 (truoc la Chu nhat; Windows task van ten "sao luu CN 3h30").

    py -X utf8 -u scripts/sao_luu_tuan.py

Nen data/, tasks/, scripts/, tai_lieu/, cac file .py/.md o goc → %USERPROFILE%\\SaoLuu_TiktokManager\\du_an_<yyyy-mm-dd>.zip
Giu 14 ban moi nhat (~2 tuan, ~9 MB/ban). KHONG gui len mang (trong data co mat khau acc).
May chi co 1 o C: → ban nay chong XOA NHAM / HONG FILE, khong chong hong o. Bao cao thang nhac chep ra USB.
Khong dung toi app / profiles.db (app tu sao luu rieng; luat vang 5: khong bam backup trong app khi lich chay).
"""
import datetime as dt, glob, os, sys, zipfile
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
DICH = os.path.join(os.path.expandvars("%USERPROFILE%"), "SaoLuu_TiktokManager"); os.makedirs(DICH, exist_ok=True)
GIU = 14
THU_MUC = ("data", "tasks", "scripts", "tai_lieu")
BO = ("__pycache__",)

tep = os.path.join(DICH, f"du_an_{dt.date.today():%Y-%m-%d}.zip")
n = 0
with zipfile.ZipFile(tep + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
    for ten in os.listdir(DA):
        p = os.path.join(DA, ten)
        if os.path.isfile(p) and ten.endswith((".py", ".md", ".txt", ".json")):
            z.write(p, ten); n += 1
    for td in THU_MUC:
        for goc, dirs, files in os.walk(os.path.join(DA, td)):
            dirs[:] = [d for d in dirs if d not in BO]
            for f in files:
                p = os.path.join(goc, f)
                try: z.write(p, os.path.relpath(p, DA)); n += 1
                except (PermissionError, OSError) as e: print("bo qua", p, e)
os.replace(tep + ".tmp", tep)
cu = sorted(glob.glob(os.path.join(DICH, "du_an_*.zip")))
for f in cu[:-GIU]: os.remove(f)
print(f"{dt.datetime.now():%d/%m %H:%M} XONG: {n} file → {tep} ({os.path.getsize(tep) / 1e6:.1f} MB); giữ {min(len(cu), GIU)} bản")
