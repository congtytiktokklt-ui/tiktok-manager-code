"""GHI JSON BEN (30/12/2026). Windows: tep dich dang bi chuong trinh khac mo → os.replace bao WinError 5/32.
Dem 30/12 tu_khoa_tim_kenh.json bi giu it nhat luc 18:32:42 va 18:33:28 → 2 buoc tim kenh chet. Cho toi `cho` giay roi moi bao loi."""
import json, os, threading, time


def ghi_json(tep: str, d, cho: float = 120.0) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(tep)), exist_ok=True)
    tam = f"{tep}.{os.getpid()}.{threading.get_ident()}.tmp"   # ten rieng: 2 tien trinh khong de nhau
    try:
        with open(tam, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
        het, nghi = time.monotonic() + cho, 0.05
        while True:
            try: os.replace(tam, tep); return
            except PermissionError:
                if time.monotonic() >= het: raise
                time.sleep(nghi); nghi = min(nghi * 2, 2.0)
    finally:
        if os.path.exists(tam): os.remove(tam)
