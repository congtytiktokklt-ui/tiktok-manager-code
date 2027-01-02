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
# 02/01 nguoi dung duyet: trong data/tam (do tam dung video) bo am thanh tho va tep tren 20 MB, van giu chu va so lieu (M2 phinh 14,7 GB)
BO_DUOI_TAM = (".wav", ".s16", ".f32", ".raw", ".pcm")
TAM_TOI_DA = 20_000_000
GIU_DUOI_TAM = (".txt", ".json", ".jsonl", ".csv", ".tsv", ".md", ".log", ".srt", ".vtt", ".ass", ".db", ".py")


def bo_tep(p):
    """Tep nay co bo khoi ban sao luu khong."""
    t = p.lower()
    if t.endswith(BO_DUOI): return True
    if not t.startswith(TAM.lower() + os.sep): return False
    if t.endswith(BO_DUOI_TAM): return True
    try: return not t.endswith(GIU_DUOI_TAM) and os.path.getsize(p) > TAM_TOI_DA
    except OSError: return False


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
