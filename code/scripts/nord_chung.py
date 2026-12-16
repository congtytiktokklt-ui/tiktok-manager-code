"""Doc server Nord cac may khac da tung dung (data/server_may_khac.json, do trao_doi_may.py ghi).
Dung chung cho tao_lo_3acc / doi_server_chan_ip / rai_proxy_*: KHONG chon trung server voi may khac
(trung server = trung IP ra ngoai → TikTok de lien ket acc).
"""
from __future__ import annotations

import json
import os

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
TEP = os.path.join(DA, "data", "server_may_khac.json")


def host_may_khac() -> set[str]:
    """Tap hostname server Nord cac may khac da dung + LUAT CHIA (16/12, xem `CamDung`).
    Loi doc file → van chan theo luat chia (truoc 16/12: tra rong im lang → 2 may chon trung)."""
    dt = host_dien_thoai()
    try:
        with open(TEP, encoding="utf-8") as f:
            d = json.load(f)
        return CamDung({str(h).strip().lower() for ds in d.values() for h in ds if h} | dt)
    except (OSError, ValueError, AttributeError) as loi:
        import sys
        print(f"[nord] CANH BAO: khong doc duoc {os.path.basename(TEP)} ({type(loi).__name__}) — chi con luat chia chan/le", file=sys.stderr)
        return CamDung(dt)


def host_dien_thoai() -> set[str]:
    """16/12: server Nord dien thoai (boxphone) MAY NAY dang/da dung — PC khong duoc chon trung IP voi dien thoai.
    (Server dien thoai may khac da nam trong server_may_khac.json qua /api/nord-server.)"""
    try:
        import cum
        return cum.host_nord_dien_thoai()
    except Exception as loi:
        import sys
        print(f"[nord] CANH BAO: khong doc duoc server dien thoai ({type(loi).__name__})", file=sys.stderr)
        return set()


# ---- 16/12 audit: CHIA server Nord co dinh theo may ----
# Truoc: 2 may cung chon trong 30 server it tai nhat/thanh pho, chi biet server may kia qua file cap nhat 10 phut/lan
# → tao nick cung luc la trung (63 host trung M1-M2 ngay 10/12). Nay: so cua server (us1234 → 1234) chia so may,
# may thu i (xep theo ma: M1=0, M2=1) CHI duoc chon server co so % so_may == i. Hai may khong the chon trung, khong can dong bo.
# Server KHONG co so trong ten → coi nhu ai cung dung duoc (chi chan theo danh sach).
_PHAN: tuple | None = None


def phan_may() -> tuple[int, int]:
    """(chi so may nay, so may trong cum). Loi doc cum → (0, 1) = khong chia."""
    global _PHAN
    if _PHAN is None:
        try:
            import cum
            ds = sorted({m["ma"] for m in cum.ds_may(ca_may_nay=True)} | {cum.may_nay()["ma_may"]})
            _PHAN = (ds.index(cum.may_nay()["ma_may"]), len(ds))
        except Exception:
            _PHAN = (0, 1)
    return _PHAN


def cua_may_khac(host: str) -> bool:
    """True neu server nay thuoc phan cua may khac (theo luat chia)."""
    import re
    i, n = phan_may()
    m = re.search(r"(\d+)$", str(host or "").strip().lower().split(".")[0])   # us1234 / ca-us95 / socks-us75 → so cuoi
    return bool(m) and n > 1 and int(m.group(1)) % n != i


_DIP: dict = {}


def la_dip(h) -> bool:
    """16/12: server nhom "Dedicated IP" chi nhan nguoi mua IP rieng → 407/Proxy die voi moi acc thuong.
    App nord_servers tra ca nhom nay (load ~0 nen dung dau) → #524 #581 doi sang us10450/us10592 hong. Moi script
    loc qua CamDung (host_may_khac) nen tu bo. Khong lay duoc danh sach Nord → coi nhu khong phai (co canh bao)."""
    import re
    h = str(h).strip().lower()
    m = re.match(r"([a-z]{2})\d+\.", h)
    cid = MA_NUOC.get(m.group(1).upper()) if m else None
    if not cid: return False
    if cid not in _DIP:
        ds = server_day_du_nuoc(cid)
        if not ds: return False
        _DIP[cid] = {x["hostname"].lower().replace(".nordvpn.com", ".proxy.nordvpn.com") for x in ds
                     if any((g or {}).get("title") == "Dedicated IP" for g in x.get("groups") or [])}
    return h.replace(".proxy.nordvpn.com", ".nordvpn.com").replace(".nordvpn.com", ".proxy.nordvpn.com") in _DIP[cid]


class CamDung(set):
    """Tap server KHONG duoc chon: host trong tap + host thuoc phan may khac. `h in dung` tu ap luat chia.
    Phep | & - tren CamDung tra ve CamDung (giu luat khi script gop them host may nay)."""
    def __contains__(self, h):
        return set.__contains__(self, h) or set.__contains__(self, str(h).strip().lower()) or cua_may_khac(h) or la_dip(h)
    def __or__(self, k): return CamDung(set(self) | set(k))
    __ror__ = __or__
    def __sub__(self, k): return CamDung(set(self) - set(k))


_DAY_DU: list | None = None


def server_us_day_du(city: str, dung: set, load_max: int = 50) -> list[str]:
    """14/12: nord_servers cua app chi tra 30 server it tai nhat/thanh pho → 47 nick M2 trung M1 bao 'het server trong'
    trong khi Nord con ~765 server US online trong. Hoi thang API cong khai cua Nord (chi doc, 1 lan/tien trinh)
    → hostname *.proxy.nordvpn.com cua thanh pho, online, load <= load_max, chua dung; it tai truoc."""
    global _DAY_DU
    ds = server_day_du_nuoc(228)
    if ds: _DAY_DU = ds
    return _loc(ds, city, dung, load_max)


_THEO_NUOC: dict = {}
MA_NUOC = {"US": 228, "FR": 74, "GB": 227, "UK": 227}


def server_day_du_nuoc(country_id: int) -> list:
    """16/12: danh sach day du server 1 nuoc (API cong khai Nord, 1 lan/tien trinh). Loi → [] nhung KHONG nho (lan sau hoi lai)
    va bao ra stderr (truoc: nho [] im lang → bao 'het server' moi thanh pho)."""
    if country_id in _THEO_NUOC: return _THEO_NUOC[country_id]
    import sys, urllib.request
    u = (f"https://api.nordvpn.com/v1/servers?limit=10000&filters[country_id]={country_id}&fields[servers.hostname]"
         "&fields[servers.load]&fields[servers.status]&fields[servers.locations.country.city.name]&fields[servers.groups.title]")
    try:
        ds = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))
    except Exception as loi:
        print(f"[nord] CANH BAO: khong lay duoc danh sach day du server nuoc {country_id} ({type(loi).__name__})", file=sys.stderr)
        return []
    _THEO_NUOC[country_id] = ds
    return ds


def server_day_du(nuoc: str, city: str, dung: set, load_max: int = 50) -> list[str]:
    """Nhu server_us_day_du cho FR/GB/US (16/12: rai_proxy_dn/fr truoc chi co 30 server/thanh pho)."""
    return _loc(server_day_du_nuoc(MA_NUOC[nuoc.upper()]), city, dung, load_max)


def _loc(ds: list, city: str, dung: set, load_max: int) -> list[str]:
    import re
    ra = []
    for s in sorted(ds, key=lambda s: s.get("load", 999)):
        try: tp = s["locations"][0]["country"]["city"]["name"]
        except (KeyError, IndexError, TypeError): continue
        h = s["hostname"].replace(".nordvpn.com", ".proxy.nordvpn.com") if ".proxy." not in s["hostname"] else s["hostname"]
        # 16/12 M2: nhom "Dedicated IP" (load 0, ~690 server My) chi nhan nguoi mua IP rieng → 407 voi MOI acc (ca acc M1).
        # Ban 14/12 chon load thap nhat nen vo trung het → 260 nick M2 hong. Bo han.
        if any((g or {}).get("title") == "Dedicated IP" for g in s.get("groups") or []): continue
        if not re.match(r"[a-z]{2}\d+\.proxy\.nordvpn\.com$", h): continue   # 16/12: bo socks-/ca-us (khong phai proxy https thuong)
        if tp == city and s.get("status") == "online" and s.get("load", 999) <= load_max and h not in dung:
            ra.append(h)
    return ra
