"""Laya chạy trên CPU, nhận trang Phase 1 khi luật chữ chưa khớp.

Model nằm ở bản đã tải trong C:\\code\\laya-test. Không tải GPU.
"""

from __future__ import annotations

import os
import sys
import threading
import time
import warnings
from pathlib import Path

from tool_profile.nhan_trang import Trang, ghep_nhan, phan_loai

_SITE_MAC_DINH = Path(r"C:\code\laya-test\.venv\Lib\site-packages")

CAU_HOI = {
    "buoc": {
        "type": "choice",
        "instructions": (
            "Which step is this web page in the Microsoft add-recovery-email flow? "
            "Use only the visible heading and buttons."
        ),
        "criteria": {
            "bao_ve": "Let's protect your account. Add another way to verify. Alternate email. Next.",
            "them_mail": "Add an email address. A box for the email that receives security codes. Next.",
            "nhap_ma": "Enter your code. A field for the security code sent to an email.",
            "xac_nhan": "Is your security info still accurate? Buttons Looks good and Update now.",
            "xong": "Outlook inbox showing that Microsoft account security info was added or changed.",
            "hop_thu": "Outlook inbox with New mail and a message list, and no security dialog.",
            "smvmail": "smvmail.com temporary inbox or its homepage.",
            "can_dang_nhap": "Microsoft sign-in asking for an email address or a password.",
            "khac": "Any other page.",
        },
    }
}


class NhanLaya:
    def __init__(self) -> None:
        self._agent = None
        self._lock = threading.Lock()
        self._cache: dict[tuple[str, str, str], tuple[str | None, float]] = {}
        self.hong = ""
        self.giay = 0.0

    @property
    def san_sang(self) -> bool:
        return self._agent is not None

    def tai(self) -> bool:
        os.environ.setdefault("USE_TF", "0")
        # Bản CPU đang gắn nhiệt độ ngoài khoảng cho phép. Laya vẫn chạy, số tin cậy chỉ là tương đối.
        warnings.filterwarnings(
            "ignore",
            message=r"laya: this checkpoint ships invalid temperatures",
            category=RuntimeWarning,
        )
        try:
            _bao_dam_laya()
            import laya

            bat_dau = time.perf_counter()
            self._agent = laya.load("convaiinnovations/laya", device="cpu")
            self.giay = time.perf_counter() - bat_dau
            self.hong = ""
            return True
        except Exception as exc:
            self._agent = None
            self.hong = str(exc)
            return False

    def hoi(self, trang: Trang, cau_hoi: dict | None = None, ten_bo: str = "phase1") -> tuple[str | None, float]:
        if self._agent is None:
            return None, 0.0
        cau = CAU_HOI if cau_hoi is None else cau_hoi
        khoa = (ten_bo, trang.title, trang.url[:180], trang.text[:400])
        with self._lock:
            if khoa in self._cache:
                return self._cache[khoa]
            try:
                ket = self._agent.predict(
                    {"title": trang.title, "url": trang.url[:180], "text": trang.text[:1000]},
                    cau,
                )
            except Exception as exc:
                self.hong = str(exc)
                self._agent = None
                return None, 0.0
            tra = (ket.get("answers") or {}).get("buoc") or {}
            xac_suat = tra.get("probabilities")
            if isinstance(xac_suat, dict) and xac_suat:
                cap = chon_ro({str(khoa_chon): float(diem) for khoa_chon, diem in xac_suat.items()})
            else:
                lua = tra.get("choice")
                tin = tra.get("answer_confidence")
                if not isinstance(tin, (int, float)):
                    tin = tra.get("confidence") or 0
                cap = (None, float(tin)) if not lua or lua == "khac" else (str(lua), float(tin))
            self._cache[khoa] = cap
            return cap


def chon_ro(xac_suat: dict[str, float], san: float = 0.25, lech: float = 1.5) -> tuple[str | None, float]:
    """Lấy nhãn đứng đầu khi nó đủ cao và cách nhãn thứ hai rõ ràng."""
    if not xac_suat:
        return None, 0.0
    xep = sorted(xac_suat.items(), key=lambda muc: muc[1], reverse=True)
    lua, tin = xep[0]
    tin = float(tin)
    if lua == "khac" or tin < san:
        return None, tin
    hai = float(xep[1][1]) if len(xep) > 1 else 0.0
    if hai and tin < hai * lech:
        return None, tin
    return str(lua), tin


def nhan_buoc(trang: Trang, bo: NhanLaya | None) -> tuple[str, str]:
    luat = phan_loai(trang)
    if bo is None or not bo.san_sang:
        return luat, ""
    lua, tin = bo.hoi(trang)
    chot = ghep_nhan(luat, lua, tin, trang)
    if not lua:
        ghi = "Laya: không rõ"
    else:
        ghi = f"Laya: {lua} ({tin:.2f})"
        if chot != lua:
            ghi += f", dùng {chot}"
    return chot, ghi


def _bao_dam_laya() -> None:
    try:
        import laya  # noqa: F401
        return
    except ImportError:
        pass
    thu_muc = os.environ.get("LAYA_SITE")
    ung_vien = [Path(thu_muc)] if thu_muc else []
    ung_vien.append(_SITE_MAC_DINH)
    for thu in ung_vien:
        if thu.is_dir() and str(thu) not in sys.path:
            sys.path.append(str(thu))
    import laya  # noqa: F401
