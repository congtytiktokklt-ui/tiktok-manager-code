"""CHAY LENH O MAY KHAC TRONG CUM QUA SSH (06/12/2026) — de 1 phien Claude biet va lam viec tren CA 2 may.

    py -X utf8 scripts/may_kia.py                         # may nay la ai + thu SSH toi moi may khac
    py -X utf8 scripts/may_kia.py nhanh                   # doc so song song, khong chay lenh SSH
    py -X utf8 scripts/may_kia.py M1 "py -X utf8 scripts/cong_ty.py"     # chay lenh trong thu muc du an cua M1
    py -X utf8 scripts/may_kia.py M2 "Get-Content data/cong_ty/tom_tat.md -Encoding utf8"

- Phien Claude co the dang chay TREN MAY KIA (app Claude → chon moi truong SSH): "may nay" = data/may.json cua may
  ma phien dang chay, KHONG phai may ban dang ngoi. Script nay doc may.json de noi ro.
- Lenh chay bang PowerShell o may kia (dung -EncodedCommand → khong vo dau ngoac kep, du shell SSH may do la cmd hay PowerShell),
  dung o thu muc du an. In ra UTF-8.
- Dang nhap bang khoa ~/.ssh/id_ed25519 cua may nay (06/12 da cai 2 chieu M1 <-> M2, chi Tailscale).
  Them may moi: them ten dang nhap Windows vao NGUOI_DUNG duoi + dan khoa cong khai vao administrators_authorized_keys may do.
- CHI la duong ong: lenh GHI (tat/bat lich, doi kenh, xoa...) van theo luat CLAUDE.md — hoi nguoi dung truoc, chay THU truoc.
"""
from __future__ import annotations

import base64
import http.client
import json
import time
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
S = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S, os.path.dirname(S)]
import cum  # noqa: E402

NGUOI_DUNG = {"M1": "gleee", "M2": "8"}     # ten dang nhap Windows tung may
THU_MUC = r"C:\code\du-an-tool-profile v2"   # thu muc du an (giong nhau o moi may)


def _dia_chi(ma: str) -> str:
    for m in cum.ds_may(ca_may_nay=True):
        if m.get("ma") == ma: return (m.get("dia_chi") or "").split(":")[0]
    raise SystemExit(f"Không có máy {ma} trong data/cum.json")


def chay(ma: str, lenh: str, cho: int = 600) -> tuple[int, str]:
    """Chay `lenh` (PowerShell) o thu muc du an cua may `ma`. → (ma thoat, chu in ra)."""
    from tool_profile.bao_ve_kenh import kieu_tu_dong   # 26/12: chot chan phien AI tu chay khong theo duoc sang may kia → cam han
    if kieu_tu_dong(): raise SystemExit("MÁY TỰ CHẠY không được chạy lệnh ở máy kia. Đưa vào Cần quyết rồi dừng.")
    if ma not in NGUOI_DUNG: raise SystemExit(f"Chưa biết tên đăng nhập của {ma} (thêm vào NGUOI_DUNG trong scripts/may_kia.py)")
    ps = ("$ProgressPreference='SilentlyContinue'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; $OutputEncoding=[Text.Encoding]::UTF8; "
          f"Set-Location -LiteralPath '{THU_MUC}' -ErrorAction Stop; "
          f"if ((Get-Content -LiteralPath 'data/may.json' -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop).ma_may -ne '{ma}') "
          "{ Write-Output 'Sai ma may, da dung'; exit 72 }; "
          + lenh)
    ma_hoa = base64.b64encode(ps.encode("utf-16-le")).decode()
    # 06/12: ssh.exe cua Windows TREO khi stdout la pipe (gap khi phien dang chay qua SSH, vd M1 goi tiep sang M2)
    # → ghi ra tep tam roi doc lai
    import tempfile
    with tempfile.TemporaryFile() as fo, tempfile.TemporaryFile() as fe:
        r = subprocess.run(["ssh", "-n", "-o", "LogLevel=ERROR", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
                            "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3",
                            "-o", "StrictHostKeyChecking=yes",
                            f"{NGUOI_DUNG[ma]}@{_dia_chi(ma)}", f"powershell -NoProfile -NonInteractive -EncodedCommand {ma_hoa}"],
                           stdin=subprocess.DEVNULL, stdout=fo, stderr=fe, timeout=cho)
        fo.seek(0); fe.seek(0)
        ra = fo.read().decode("utf-8", "replace")
        loi = fe.read().decode("utf-8", "replace")
    if r.returncode != 0 and "CLIXML" not in loi: ra += loi   # chi in loi khi that su loi (bo nhieu "Preparing modules")
    return r.returncode, ra


def doc_nhanh(m):
    # Chi doc. Khong bao gio tu lap lai lenh SSH khi mat phan hoi.
    ma = m["ma"]
    t = time.monotonic()
    try:
        dc = "127.0.0.1:8686" if ma==cum.may_nay()["ma_may"] else m["dia_chi"]
        d = json.loads(cum._lay(dc, "/app/api/live", 9))
        if d["may"]["ma_may"] != ma:
            return dict(may=ma,loi="Sai máy")
        q = d["dieu_hanh"]
        s = q["su_co"]
        return dict(may=ma,ms=round((time.monotonic()-t)*1000),luc=d["luc_live"],
                    ban=d["may"].get("phien_ban_code"),quy_tac=q.get("quy_tac"),
                    lich=q["bat"],mot=q.get("mot"),theo_gio=s["gan"],gan_nhat=s["cuoi"],
                    giu_bu=s["cho"],quet=q["ngay"],doc=q["da_do"],dang_chat=d.get("chat_chay"))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,EOFError,http.client.HTTPException) as e:
        return dict(may=ma,loi=type(e).__name__)


def nhanh():
    ds=cum.ds_may(ca_may_nay=True)
    with ThreadPoolExecutor(max_workers=4) as nhom:
        kq=list(nhom.map(doc_nhanh,ds))
    if len(kq)<2 or not all(isinstance(x.get("quy_tac"),dict) and x["quy_tac"] and
                            all(isinstance(v,str) and v for v in x["quy_tac"].values()) for x in kq):
        lech=None
    else:
        ten=set().union(*(x["quy_tac"] for x in kq))
        lech=sorted(k for k in ten if len({x["quy_tac"].get(k) for x in kq})>1)
    for x in kq:
        x.pop("quy_tac",None)
    return dict(may=kq,khac_quy_tac=lech)


def main() -> None:
    toi = cum.may_nay()
    if sys.argv[1:]==["nhanh"]:
        print(json.dumps(nhanh(),ensure_ascii=False))
        return
    if len(sys.argv) >= 3:
        kq, ra = chay(sys.argv[1], sys.argv[2])
        print(ra, end="")
        sys.exit(kq)
    print(f"Phiên này đang chạy TRÊN máy {toi['ma_may']} ({toi.get('ten', '')}) — số liệu/đường dẫn đọc được là của máy này.")
    for m in cum.ds_may():
        try:
            kq, ra = chay(m["ma"], "(Get-Content data/may.json -Raw | ConvertFrom-Json).ma_may; hostname", cho=90)
            print(f"  {m['ma']}: SSH {'OK' if kq == 0 else 'LỖI'} — {' / '.join(ra.split())}")
        except Exception as loi:
            print(f"  {m['ma']}: SSH LỖI — {type(loi).__name__}")
    print('Chạy lệnh ở máy kia: py -X utf8 scripts/may_kia.py <mã> "<lệnh PowerShell>"; số cả cụm: py -X utf8 scripts/cum.py')


if __name__ == "__main__":
    main()
