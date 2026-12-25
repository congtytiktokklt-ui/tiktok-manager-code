"""Doc / ghi so JSON khong mat du lieu (26/12: nhieu script ghi thang, mat dien dung luc la hong, roi doc hong lai tra rong va ghi de).
    doc(tep, mac_dinh)  tep chua co → mac_dinh; tep dang bi ghi → cho; tep HONG → bao loi (SoHong), KHONG tra rong
    ghi(tep, d)         ghi tep tam rieng, day xuong dia, roi doi ten"""
from __future__ import annotations

import json, os, time


class SoHong(ValueError): pass


def doc(tep, mac_dinh):
    for lan in range(20):
        try:
            with open(tep, encoding="utf-8-sig") as f: return json.load(f)
        except FileNotFoundError: return mac_dinh
        except PermissionError:   # Windows: tep dang duoc thay
            if lan == 19: raise
            time.sleep(.05)
        except ValueError as loi: raise SoHong(f"Sổ hỏng, dừng để không ghi đè: {tep} ({loi})") from loi


def ghi(tep, d, indent=1):
    tam = f"{tep}.{os.getpid()}.tam"
    try:
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=indent); f.flush(); os.fsync(f.fileno())
        for lan in range(40):
            try: os.replace(tam, tep); return
            except PermissionError:
                if lan == 39: raise
                time.sleep(.05)
    finally:
        if os.path.exists(tam): os.remove(tam)
