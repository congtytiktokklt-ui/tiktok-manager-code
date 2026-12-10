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
