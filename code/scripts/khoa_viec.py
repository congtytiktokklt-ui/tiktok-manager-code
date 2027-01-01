"""06/12/2026 SO GIU VIEC giua cac phien AI (nguoi dung: "nhieu phien lam viec loi").
Nguyen nhan: nhieu phien Claude chay song song cung sua lich/kenh/ho so/code -> de len nhau
(vd de xuat doi kenh 42 nick lap sang 06/12, chieu thi 37 kenh da bi phien khac gan cho nick 467-553).
Luat: phien nao sap GHI vao app (lich, kenh, ho so, folder, dang nhap) hoac sua code dung chung -> GIU truoc, xong THA.
Giu tu het han sau `--gio` (mac dinh 3) gio -> phien chet giua chung khong khoa mai. Tu kiem + web hien cho giu qua han.

    py -X utf8 scripts/khoa_viec.py                         # xem ai dang giu gi
    py -X utf8 scripts/khoa_viec.py giu <ten_phien> <viec> [--nick 6,8,14] [--file scripts/web_bang.py] [--gio 3]
    py -X utf8 scripts/khoa_viec.py tha <ten_phien> [<viec>]
    Trong code: from khoa_viec import giu, tha, ai_giu
Giu bi tu choi (thoat ma 2) neu nick/file da co phien khac giu -> phai cho, hoac hoi nguoi dung.
"""
import json, os, sys, time
from datetime import datetime, timedelta
from contextlib import contextmanager
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
TEP = os.path.join(DA, "data", "khoa_viec.json")


@contextmanager
def _khoa_so():
    """Giu ca buoc doc, kiem tra va ghi. Hai cua so khong duoc cung nhan mot viec."""
    import msvcrt
    with open(TEP + ".lock", "a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def _doc():
    try:
        with open(TEP, encoding="utf-8") as f:
            ds = json.load(f)
        if not isinstance(ds, list): raise ValueError("khong phai danh sach")
    except FileNotFoundError:
        ds = []
    except ValueError as loi:   # 26/12: mat dien luc ghi → tep hong; de rieng, coi nhu trong, khong lam dung moi script
        os.replace(TEP, TEP + ".hong"); print(f"⚠ Sổ giữ chỗ hỏng ({loi}) → để riêng, bắt đầu sổ mới", file=sys.stderr); ds = []
    bay = datetime.now().isoformat(timespec="seconds")
    return [x for x in ds if x.get("het", "") > bay]   # bo cho giu da het han


def _ghi(ds):
    tam = TEP + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(ds, f, ensure_ascii=False, indent=1); f.flush(); os.fsync(f.fileno())
    for lan in range(40):   # 01/01: script khac dang doc so → Windows bao Access denied, lam dung ca luot tai_san; cho roi thu lai (nhu so_an_toan.ghi)
        try: os.replace(tam, TEP); return
        except PermissionError:
            if lan == 39: raise
            time.sleep(.05)


def ai_giu(nick=(), file=()):
    """Danh sach cho giu dang chong voi cac nick/file nay."""
    nick, file = set(map(int, nick)), {f.replace("\\", "/") for f in file}
    return [x for x in _doc() if nick & set(x.get("nick", [])) or file & set(x.get("file", []))]


@_khoa_so()
def giu(phien, viec, nick=(), file=(), gio=3.0):
    """True = giu duoc. False = phien khac dang giu (in ra ai)."""
    ds = _doc()
    chong = [x for x in ai_giu(nick, file) if x["phien"] != phien]
    if chong:
        for x in chong: print(f"⛔ Đang bị giữ bởi phiên '{x['phien']}' ({x['viec']}) tới {x['het'][11:16]}")
        return False
    ds = [x for x in ds if not (x["phien"] == phien and x["viec"] == viec)]
    bay = datetime.now()
    ds.append({"phien": phien, "viec": viec, "nick": sorted(set(map(int, nick))), "file": sorted({f.replace("\\", "/") for f in file}),
               "tu": bay.isoformat(timespec="seconds"), "het": (bay + timedelta(hours=gio)).isoformat(timespec="seconds")})
    _ghi(ds); return True


@_khoa_so()
def tha(phien, viec=None):
    ds = _doc(); con = [x for x in ds if not (x["phien"] == phien and (viec is None or x["viec"] == viec))]
    _ghi(con); return len(ds) - len(con)


def _ds_so(s): return [int(x) for x in s.split(",") if x.strip()] if s else []


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    def lay(k):
        return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else ""
    if not a:
        ds = _doc()
        if not ds: print("Không phiên nào đang giữ việc.")
        for x in ds:
            print(f"- {x['phien']}: {x['viec']} | nick {x['nick'] or '-'} | file {x['file'] or '-'} | {x['tu'][11:16]}→{x['het'][11:16]}")
    elif a[0] == "giu" and len(a) >= 3:
        ok = giu(a[1], a[2], _ds_so(lay("--nick")), [f for f in lay("--file").split(",") if f], float(lay("--gio") or 3))
        print("✅ đã giữ" if ok else "❌ chưa giữ được — chờ phiên kia xong hoặc hỏi người dùng"); sys.exit(0 if ok else 2)
    elif a[0] == "tha" and len(a) >= 2:
        print("đã thả", tha(a[1], a[2] if len(a) > 2 else None), "chỗ giữ")
    else: sys.exit(__doc__)
