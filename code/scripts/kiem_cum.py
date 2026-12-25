"""Kiem tra dau ra cua tung may va so sanh lich su cum. Chi doc so tong hop."""
from __future__ import annotations

import datetime as dt
import json
import statistics
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
XONG_1_LAN = {"card do hoa 2512"}   # viec chay 1 lan da xong, ket qua cu khong phai loi dang xay ra


def doc(tep):
    try:
        x = tep.read_text(encoding="utf-8-sig")
        d = json.loads(x)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def so_tac_vu(ds, mau):
    ten = {t["ten"] for t in mau if isinstance(t, dict) and t.get("ten")}
    neu = {t["ten"]: t.get("ket_qua") for t in ds if isinstance(t, dict) and t.get("ten")}
    loi = [k for k, v in neu.items() if str(v).startswith(("LỖI", "dừng giữa chừng"))]
    chua = sorted(ten - neu.keys()) if neu else []
    return dict(doc=len(neu), mau=len(ten), thieu=chua, loi=loi,
                dung=sum(v == "tạm tắt" for v in neu.values()))


def nhuong(t, mau, goc):
    # Ma 1 cung duoc dung cho loi that. Can dong cuoi va gio log khop lan chay.
    if t.get("ket_qua") != "LỖI 1" or mau.get("may") != "mot" or not mau.get("viec"):
        return False
    try:
        tep = goc / mau["log"]
        luc = dt.datetime.fromisoformat(t["lan_cuoi"])
        if not 0 <= (dt.datetime.fromtimestamp(tep.stat().st_mtime) - luc).total_seconds() <= 180:
            return False
        with tep.open("rb") as f:
            f.seek(max(0, tep.stat().st_size - 2048))
            dong = f.read().decode("utf-8", "replace").strip().splitlines()[-1]
        return dong.startswith("KHONG ") and f" {mau['viec']}: " in dong and "bỏ qua" in dong
    except (ValueError, OSError, TypeError, KeyError, IndexError):
        return False


def tinh(ds, luc, goc=GOC):
    ngay = luc.date()
    mau = doc(goc / "scripts/tac_vu_cum.json").get("ds") or []
    theo_ten = {x["ten"]:x for x in mau}
    bo = [x["ten"] for x in ds if nhuong(x, theo_ten.get(x.get("ten"), {}), goc)]
    k = so_tac_vu([dict(x, ket_qua="máy khác phụ trách") if x.get("ten") in bo else x for x in ds], mau)
    k["nhuong"] = bo
    k["luc"] = luc.strftime("%Y-%m-%d %H:%M")
    tep = goc / "data/kho_video" / f"studio_{ngay:%d%m}.jsonl"
    nick, bai = set(), set()
    hong = 0
    try:
        if dt.date.fromtimestamp(tep.stat().st_mtime) == ngay:
            with tep.open(encoding="utf-8-sig") as fp:
                for dong in fp:
                    if not dong.strip():
                        continue
                    try:
                        x = json.loads(dong)
                        if not isinstance(x, dict) or "loi" in x or not x.get("aweme") or not x.get("pid"):
                            hong += 1
                            continue
                        nick.add(x["pid"])
                        bai.add(x["aweme"])
                    except (TypeError, ValueError):
                        hong += 1
    except OSError:
        pass
    k["studio"] = dict(nick=len(nick), bai=len(bai), hong=hong) if bai or hong else None
    k["thieu_studio"] = luc.hour >= 12 and not bai
    tim = doc(goc / "data/gan_kenh/lan_tim.json")
    if tim.get("xong"):
        k["kho"] = dict(luc=tim["xong"][:16], gan_duoc=tim.get("gan_duoc"), muc=tim.get("muc"),
                        moi=tim.get("moi"), roi_kho=tim.get("roi_kho"),
                        loi=sum(x.get("ma") != 0 for x in tim.get("buoc", [])))
    hoi = doc(goc / "data/nghien_cuu/cau_hoi.json").get("cau_hoi")
    if isinstance(hoi, dict):
        k["cho"] = sum(isinstance(x, dict) and x.get("trang_thai") == "cho" for x in hoi.values())
    return k


def hien_tai(goc=GOC):
    d = doc(goc / "data/cong_ty/so_lieu.json")
    try:
        luc = dt.datetime.fromisoformat(d["luc"])
    except (KeyError, TypeError, ValueError):
        return {}
    k = tinh(d.get("nhan_vien") or [], luc, goc)
    # Tac vu thu ky 60 phut/lan. Cho them 30 phut de tranh bao nham khi may ban.
    # 26/12: bang mau vua doi SAU luc chup danh sach task → viec chua thay la viec moi cai, khong phai thieu
    try:
        if (goc / "scripts/tac_vu_cum.json").stat().st_mtime > luc.timestamp(): k["moi_cai"], k["thieu"] = k["thieu"], []
    except OSError: pass
    k["loi"] = [t for t in k["loi"] if t not in XONG_1_LAN]
    cach = (dt.datetime.now(tz=luc.tzinfo) - luc).total_seconds()
    k["cu"] = cach > 5400 or cach < -300
    return k


def xu_huong(ds, ngay):
    # Dung dung bay ngay lich truoc moc. Khong ghep ngay thieu hoac thay bang 0.
    ket = {}
    for x in ds:
        if not isinstance(x, dict) or not x.get("ma"):
            continue
        try:
            moc = dt.date.fromisoformat(x.get("ngay"))
        except (TypeError, ValueError):
            continue
        if 0 <= (ngay - moc).days <= 7:
            ket.setdefault(x["ma"], {})[moc] = x
    ra = {}
    for ma, nhom in ket.items():
        hom = nhom.get(ngay)
        if not hom:
            ra[ma] = None
            continue
        cu = [x for n, x in nhom.items() if n < ngay]
        tb = {}
        for ten in ("tang_fl_tb_nick", "ty_loi"):
            so = [x[ten] for x in cu if type(x.get(ten)) in (float, int)]
            tb[ten] = dict(ngay=len(so), tb=round(statistics.mean(so), 3) if so else None)
        ra[ma] = {k: hom.get(k) for k in ("ngay", "nick_doc", "bat_lich", "tang_fl_tb_nick", "ty_loi", "tang", "mau", "kiem")}
        ra[ma]["truoc"] = tb
    return ra


def ca_cum(goc=GOC):
    ds = []
    try:
        with (goc / "data/cum/lich_su_cum.jsonl").open(encoding="utf-8-sig") as f:
            for dong in f:
                try:
                    ds.append(json.loads(dong))
                except ValueError:
                    continue
    except OSError:
        pass
    ra = xu_huong(ds, dt.date.today())
    for x in doc(goc / "data/cum.json").get("may", []):
        if isinstance(x, dict) and x.get("ma"):
            ra.setdefault(x["ma"], None)
    return ra


if __name__ == "__main__":
    print(json.dumps(dict(may=hien_tai(), cum=ca_cum()), ensure_ascii=False))
