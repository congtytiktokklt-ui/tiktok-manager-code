"""Don cac tep da duyet. Mac dinh chi dem. --nen tao ZIP, --that --goi TEN.zip kiem lai truoc khi bo ban roi."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import time
import zipfile

GOC = Path(__file__).resolve().parents[1]
MAU = re.compile(r"kenh_youtube_truoc_doi_[0-9]+_[0-9]{4}_[0-9]{4}\.json")
GOI = re.compile(r"cu_[0-9]{8}_[0-9]{12}\.zip")


def dung_cho(p, goc):
    # Khong di qua junction, lien ket hay tep ngoai thu muc du an.
    if not p.is_relative_to(goc) or ".." in p.parts:
        return False
    return all(not x.is_symlink() and not getattr(x,"is_junction",lambda:False)()
               for x in (p,*p.parents) if x.is_relative_to(goc)) and p.resolve()==p


def kenh_cu(goc):
    return sorted(p for p in (goc/"data").glob("kenh_youtube_truoc_doi_*.json")
                  if MAU.fullmatch(p.name) and dung_cho(p,goc) and p.is_file())


def thu_muc_goi(goc):
    d=goc/"data"/"sao_luu"/"kenh"
    if not dung_cho(d,goc):
        raise ValueError("Đường lưu không hợp lệ")
    return d


def kiem_goi(goc,ten,bo=False):
    if not GOI.fullmatch(ten):
        raise ValueError("Sai tên gói")
    tep=thu_muc_goi(goc)/ten
    if not dung_cho(tep,goc):
        raise ValueError("Sai đường dẫn")
    with zipfile.ZipFile(tep) as z:
        ds=z.namelist()
        if not ds or len(set(ds))!=len(ds) or not all(MAU.fullmatch(t) for t in ds):
            raise ValueError("Gói có tệp không hợp lệ")
        def khop(t):
            p=goc/"data"/t
            return (dung_cho(p,goc) and p.is_file() and z.getinfo(t).file_size==p.stat().st_size
                    and p.read_bytes()==z.read(t))
        if z.testzip() is not None:
            raise ValueError("Gói nén hỏng, dừng dọn")
        con=[t for t in ds if (goc/"data"/t).exists()]
        if not all(khop(t) for t in con):
            raise ValueError("Bản rời và bản nén khác nhau, dừng dọn")
        if bo:
            for t in con:
                if not khop(t):
                    raise ValueError("Tệp đã thay đổi")
                (goc/"data"/t).unlink()
        return len(ds),sum(x.file_size for x in z.infolist()),tep.stat().st_size


def nen(goc):
    ds=kenh_cu(goc)
    if not ds:
        return None
    d=thu_muc_goi(goc)
    d.mkdir(parents=True,exist_ok=True)
    tep=d/dt.datetime.now().strftime("cu_%Y%m%d_%H%M%S%f.zip")
    with zipfile.ZipFile(tep,"x",zipfile.ZIP_DEFLATED) as z:
        for p in ds:
            z.write(p,p.name)
    kiem_goi(goc,tep.name)
    return tep.name


def dang_dung():
    try:
        r=subprocess.run(["powershell","-NoProfile","-NonInteractive","-Command",
            """$ErrorActionPreference='Stop'; $t=Get-CimInstance Win32_Process -Filter "Name like 'py%'"; if($t | Where-Object {$_.CommandLine -match 'doi_hang_loat' -or !$_.CommandLine}){'ban'}else{'ranh'}"""],
            capture_output=True,timeout=25,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        return r.returncode!=0 or r.stdout.strip()!=b"ranh"
    except (OSError,subprocess.SubprocessError):
        return True


def db_cu(goc):
    d=goc/"data"/"db_doi_hang_loat"
    if not dung_cho(d,goc) or not d.is_dir():
        return []
    ds=list(d.iterdir())
    if not ds or not all(p.name in ("profiles.db","profiles.db-wal","profiles.db-shm")
            and dung_cho(p,goc) and p.is_file() and time.time()-max(p.stat().st_mtime,p.stat().st_ctime)>86400 for p in ds):
        return []
    import db_app
    if Path(db_app.DB).resolve().parent==d or dang_dung():
        return []
    return ds


def tep_tam(goc,that=False):
    ds=[p for d in (goc,goc/"scripts",goc/"tool_profile")
        for p in (d/"__pycache__").glob("*.pyc")
        if dung_cho(p,goc) and p.is_file() and re.fullmatch(r".+\.cpython-\d+(?:\.opt-\d+)?\.pyc",p.name)]
    db=db_cu(goc)
    n=0
    for p in ds+db:
        if p in db and that and p not in db_cu(goc):
            continue
        if dung_cho(p,goc) and p.is_file():
            size=p.stat().st_size
            if that:
                p.unlink()
            n+=size
    return dict(pyc=len(ds),db=len(db),byte=n)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    k=ap.add_mutually_exclusive_group()
    k.add_argument("--nen",action="store_true")
    k.add_argument("--that",action="store_true")
    ap.add_argument("--goi")
    a=ap.parse_args()
    ten=nen(GOC) if a.nen else a.goi
    kq=dict(goi=ten,that=a.that)
    if ten:
        kq["so"],kq["goc"],kq["nen"]=kiem_goi(GOC,ten,a.that)
    else:
        ds=kenh_cu(GOC)
        kq.update(so=len(ds),goc=sum(p.stat().st_size for p in ds))
    kq["tam"]=tep_tam(GOC,a.that)
    print(json.dumps(kq))
