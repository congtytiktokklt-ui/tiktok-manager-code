"""SAO LUU thu muc du an — HANG NGAY 03:30 tu 04/12 (truoc la Chu nhat; Windows task van ten "sao luu CN 3h30").

    py -X utf8 -u scripts/sao_luu_tuan.py

Nen data/, tasks/, scripts/, tai_lieu/, cac file .py/.md o goc → %USERPROFILE%\\SaoLuu_TiktokManager\\du_an_<yyyy-mm-dd>.zip
Giu 7 ban moi nhat (29/12 nguoi dung cho bot, truoc la 14). KHONG gui len mang (trong data co mat khau acc).
May chi co 1 o C: → ban nay chong XOA NHAM / HONG FILE; hong o thi lay ban may kia keo ve luc 04:00 (chep_sao_luu.py).
Khong dung toi app / profiles.db (app tu sao luu rieng; luat vang 5: khong bam backup trong app khi lich chay).
"""
import datetime as dt, glob, os, sys, zipfile
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
DICH = os.path.join(os.path.expandvars("%USERPROFILE%"), "SaoLuu_TiktokManager")
GIU = 7
THU_MUC = ("data", "tasks", "scripts", "tai_lieu")
BO = ("__pycache__",)
BO_DUOI = (".mp4", ".webm", ".mkv", ".part", ".ytdl")   # 22/12: video tam AI xem, tai lai duoc
BO_DUONG = (os.path.join(DA, "data", "kho_chung", "git"), os.path.join(DA, "data", "sao_luu_code"))   # 29/12: sao_luu_code = ban sao cua code (lich su da co o kho chung), nen lai moi dem ton 111 MB/ban.   # 22/12: ban sao GitHub, tai lai duoc (55 MB/ban)
TAM = os.path.join(DA, "data", "tam")
BO_DUOI_TAM = (".wav", ".s16")   # 31/12: am thanh tho khi dung video, chi bo trong data/tam (M1 phinh 722 MB → tren 2 GB, may kia chep qua 25 phut bi cat)


def bo_tep(p):
    """Tep nay co bo khoi ban sao luu khong."""
    t = p.lower()
    return t.endswith(BO_DUOI) or (t.endswith(BO_DUOI_TAM) and t.startswith(TAM.lower() + os.sep))


def main():
    os.makedirs(DICH, exist_ok=True)
    tep = os.path.join(DICH, f"du_an_{dt.date.today():%Y-%m-%d}.zip")
    n = 0
    with zipfile.ZipFile(tep + ".tmp", "w", zipfile.ZIP_DEFLATED) as z:
        for ten in os.listdir(DA):
            p = os.path.join(DA, ten)
            if os.path.isfile(p) and ten.endswith((".py", ".md", ".txt", ".json")):
                z.write(p, ten); n += 1
        for td in THU_MUC:
            for goc, dirs, files in os.walk(os.path.join(DA, td)):
                dirs[:] = [d for d in dirs if d not in BO and os.path.join(goc, d) not in BO_DUONG]
                for f in files:
                    p = os.path.join(goc, f)
                    if bo_tep(p): continue
                    try: z.write(p, os.path.relpath(p, DA)); n += 1
                    except (PermissionError, OSError) as e: print("bo qua", p, e)
    os.replace(tep + ".tmp", tep)
    cu = sorted(glob.glob(os.path.join(DICH, "du_an_*.zip")))
    for f in cu[:-GIU]: os.remove(f)
    print(f"{dt.datetime.now():%d/%m %H:%M} XONG: {n} file → {tep} ({os.path.getsize(tep) / 1e6:.1f} MB); giữ {min(len(cu), GIU)} bản")


if __name__ == "__main__": main()
