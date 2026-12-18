"""Nen ban sao moi, kiem tra khoi phuc. Khong xoa du lieu cu."""
import datetime as dt
import os
import shutil
import zipfile
from pathlib import Path
from functools import lru_cache

DATA = Path(__file__).resolve().parents[1]/"data"


def sao_kenh(tep, pid):
    tep = Path(tep)
    goc = tep.parent/"sao_luu"/"kenh"
    goc.mkdir(parents=True, exist_ok=True)
    ten = f"{dt.datetime.now():%Y%m%d_%H%M%S_%f}_{int(pid)}.zip"
    dich = goc/ten
    cu = tep.read_bytes()
    with zipfile.ZipFile(dich,"x",zipfile.ZIP_DEFLATED) as z:
        z.writestr(tep.name,cu)
    with zipfile.ZipFile(dich,"r") as z:
        if z.read(tep.name) != cu:
            raise ValueError("Bản sao kênh không khớp")
    return dich


def sao_code(moc, ds):
    # Chi dung cho ban sao code, doc lai xac nhan TRUOC khi thay tep dang chay.
    tep = Path(moc).with_suffix(".zip")
    tep.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(tep, "x", zipfile.ZIP_DEFLATED) as z:
        for nguon, ten in ds:
            z.write(nguon,ten)
    with zipfile.ZipFile(tep,"r") as z:
        for nguon,ten in ds:
            if z.read(ten) != Path(nguon).read_bytes():
                raise ValueError("Bản sao không khớp, giữ nguyên tệp đang chạy")
    return str(tep)


@lru_cache(maxsize=1)
def do_kho(gio):
    # Moi gio mot lan, chi dem trong thu muc du an. Khong di vao bo nho trinh duyet.
    tong = sao = so = 0
    for r, ds, fs in os.walk(DATA):
        ds[:] = [x for x in ds if not os.path.islink(os.path.join(r,x)) and
                 not getattr(os.path,"isjunction",os.path.islink)(os.path.join(r,x))]
        for ten in fs:
            p = Path(r)/ten
            try:
                if p.is_symlink():
                    continue
                n = p.stat().st_size
            except OSError:
                continue
            tong += n
            so += 1
            if p.relative_to(DATA).parts[0].startswith("sao_luu") or ten.startswith("kenh_youtube_truoc_"):
                sao += n
    return dict(mb=round(tong/1048576), sao=round(sao/1048576), tep=so,
                trong=round(shutil.disk_usage(DATA).free/1073741824,1), luc=gio)


def hien_tai():
    return do_kho(dt.datetime.now().strftime("%d/%m %Hh"))
