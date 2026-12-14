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
    """Tap hostname server Nord cac may khac da dung. Loi/doc khong duoc → rong (khong chan viec tao profile)."""
    try:
        with open(TEP, encoding="utf-8") as f:
            d = json.load(f)
        return {str(h).strip().lower() for ds in d.values() for h in ds if h}
    except (OSError, ValueError, AttributeError):
        return set()


_DAY_DU: list | None = None


def server_us_day_du(city: str, dung: set, load_max: int = 50) -> list[str]:
    """14/12: nord_servers cua app chi tra 30 server it tai nhat/thanh pho → 47 nick M2 trung M1 bao 'het server trong'
    trong khi Nord con ~765 server US online trong. Hoi thang API cong khai cua Nord (chi doc, 1 lan/tien trinh)
    → hostname *.proxy.nordvpn.com cua thanh pho, online, load <= load_max, chua dung; it tai truoc."""
    global _DAY_DU
    if _DAY_DU is None:
        import urllib.request
        u = ("https://api.nordvpn.com/v1/servers?limit=10000&filters[country_id]=228&fields[servers.hostname]"
             "&fields[servers.load]&fields[servers.status]&fields[servers.locations.country.city.name]")
        try:
            _DAY_DU = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))
        except Exception:
            _DAY_DU = []
    ra = []
    for s in sorted(_DAY_DU, key=lambda s: s.get("load", 999)):
        try: tp = s["locations"][0]["country"]["city"]["name"]
        except (KeyError, IndexError, TypeError): continue
        h = s["hostname"].replace(".nordvpn.com", ".proxy.nordvpn.com") if ".proxy." not in s["hostname"] else s["hostname"]
        if tp == city and s.get("status") == "online" and s.get("load", 999) <= load_max and h not in dung:
            ra.append(h)
    return ra
