"""LINH GAC NHAN VIEN AI + LENH CU CHAY NGAM (08/12/2026) — canh_app.py goi MOI GIO, khong ton model.

Vi sao: toi 07/12 nhan vien AI (scheduled tasks Claude) het han muc → ngung tu 17:20 toi sang 08/12, khong ai biet
toi khi nguoi dung thay. PID 17072 (chuoi lenh nen cua phien 06/12) chay ngam 2 ngay, suyt doi kenh theo ke hoach cu.

Kiem:
  1. Moi nhan vien AI trong tac_vu_ai/tac_vu_ai.json co "tep_ket_qua" + "han": qua han ma CHUA co tep hom nay
     → viec "ai_ngung" (loai quyet) trong data/cho_duyet.json, hien len web. Task "mot" chi kiem o may dang phu trach.
     bao-cao-tuan chi kiem Chu nhat. Co lai tep → tu bo viec (cho_duyet xong).
  2. Tien trinh Python chay tu thu muc tam cua phien Claude (scratchpad) > 24 gio → viec "lenh_cu_chay_ngam"
     (KHONG tu giet: nguoi dung cho phep moi dung). Het tien trinh → tu bo viec.
Doi danh sach → day web ngay (link_web --day).

    py -X utf8 scripts/canh_ai.py          # in ket qua + cap nhat cho_duyet
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import subprocess
import sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import cho_duyet as cd  # noqa: E402

GIO_TRE = 0   # phut cho them sau "han" (han da tinh rong)


def task_thieu(bay_gio: dt.datetime | None = None) -> list[str]:
    """Ten nhan vien AI qua han hom nay ma chua co tep ket qua."""
    bg = bay_gio or dt.datetime.now()
    try:
        with open(os.path.join(DA, "tac_vu_ai", "tac_vu_ai.json"), encoding="utf-8") as f: ds = json.load(f).get("ds", [])
    except (OSError, ValueError): return []
    ma_may, thieu = None, []
    for t in ds:
        tep, han = t.get("tep_ket_qua"), t.get("han")
        if not tep or not han or t.get("tam_dung"): continue   # 11/12: task da gop/tam dung → khong bao thieu
        if t["taskId"] == "bao-cao-tuan" and bg.weekday() != 6: continue
        h, m = map(int, han.split(":"))
        if bg < bg.replace(hour=h, minute=m, second=0) + dt.timedelta(minutes=GIO_TRE): continue
        p = os.path.join(DA, tep.format(ddmm=bg.strftime("%d%m"), iso=bg.date().isoformat()))
        if os.path.exists(p): continue
        if t.get("may") == "mot":   # viec chung: chi may dang phu trach phai co tep
            try:
                import cum
                ma_may = ma_may or cum.may_nay()["ma_may"]
                if cum.ai_phu_trach(t.get("viec", "")) != ma_may: continue
            except Exception: continue
        if t.get("may") == "dien_thoai":   # 08/12: chi may cam dien thoai (khoa hoi suc) moi phai co tep
            try:
                import web_dien_thoai
                if not web_dien_thoai.co_dien_thoai(): continue
            except Exception: continue
        thieu.append(t.get("title") or t["taskId"])
    return thieu


def lenh_cu() -> list[str]:
    """Tien trinh python chay script trong thu muc tam cua phien Claude, tuoi > 24 gio."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | Where-Object { $_.CommandLine -match 'Temp.claude' -and "
          "$_.CreationDate -lt (Get-Date).AddHours(-24) } | ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId, $_.CreationDate.ToString('dd/MM HH:mm'), "
          "(($_.CommandLine -split '[\\\\/]')[-1]).Trim('\" ') }")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60,
                           encoding="utf-8", errors="replace", creationflags=0x08000000)
        return [x.strip() for x in (r.stdout or "").splitlines() if x.strip()]
    except Exception: return []


def cap_nhat(ma: str, ds: list[str], viec: str, de_xuat: str) -> bool:
    """Ghi/bo 1 viec trong cho_duyet. Tra ve True neu danh sach doi."""
    d = cd.doc(); cu = d.get(ma)
    if ds:
        noi = viec + ": " + "; ".join(ds)
        if cu and cu.get("viec") == noi: return False
        d[ma] = {**(cu or {}), "viec": noi, "de_xuat": de_xuat, "loai": "quyet",
                 "tu_ngay": (cu or {}).get("tu_ngay") or dt.date.today().isoformat(), "da_nhac_qua_han": False}
        cd.ghi(d); return True
    if cu:
        d.pop(ma)
        with open(cd.TEP_XONG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ma": ma, "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ket_qua": "tu het (canh_ai)", **cu}, ensure_ascii=False) + "\n")
        cd.ghi(d); return True
    return False


def gemini_tre() -> list[str]:
    """Kiem xem gemini_youtube dem co bi bo sot > 28h khi da co khoa API hoac agy CLI khong."""
    try:
        import cau_hinh_ai
        k = cau_hinh_ai.kiem(thu_ket_noi=False)
        if not (k.get("gemini_co") or k.get("agy_co")):
            return []
        log_p = os.path.join(DA, "data", "gemini_yt", "log.jsonl")
        if not os.path.exists(log_p):
            return ["Chưa chạy lần nào dù đã có Gemini/agy"]
        import time
        gio_cu = (time.time() - os.path.getmtime(log_p)) / 3600
        if gio_cu > 28:
            return [f"Quá {gio_cu:.0f} giờ chưa chạy Gemini YouTube"]
    except Exception:
        pass
    return []


def gemini_hong(gio: int = 24) -> list[str]:
    """18/12: 17/12 Gemini hong 330/376 lan ma web khong bao (log van moi nen gemini_tre khong bat).
    Bao khi trong `gio` gio qua co cau dao, hoac >=20 lan goi ma ti le thanh cong < 20%."""
    try:
        log_p = os.path.join(DA, "data", "gemini_yt", "log.jsonl")
        moc = (dt.datetime.now() - dt.timedelta(hours=gio)).isoformat(timespec="seconds")
        dong = []
        with open(log_p, encoding="utf-8") as f:
            for l in f:
                try: r = json.loads(l)
                except ValueError: continue
                # 02/01: dong "youtube_api" la tra so lieu YouTube, khong phai Gemini → truoc bao nham "Gemini hong: HTTP 403"
                if str(r.get("luc", "")) >= moc and not str(r.get("viec", "")).startswith("test") and r.get("nguon") != "youtube_api":
                    dong.append(r)
        dong = dong[-30:]   # chi xet 30 lan goi gan nhat → sua xong la het bao ngay
        # 19/12: 5 lan gan nhat deu ok (bo qua lan hong trung gian khi lui model) → da het hong, khong treo bao vi cau dao cu
        cuoi = [r for r in dong if r.get("nguon") == "cau_dao" or r.get("ok") is True][-5:]
        if len(cuoi) >= 5 and all(r.get("ok") is True for r in cuoi):
            return []
        ok = sum(1 for r in dong if r.get("ok") is True)
        dao = sum(1 for r in dong if r.get("nguon") == "cau_dao")
        loi = collections.Counter(" ".join(str(r.get("loi") or r.get("nguon")).split())[:70] for r in dong if r.get("ok") is not True)
        if dao or (len(dong) >= 10 and ok / len(dong) < 0.2):
            hay = loi.most_common(1)[0][0] if loi else "?"
            return [f"lỗi hay gặp {gio}h qua: {hay}"]   # giu chu on dinh de khong ghi lai moi gio
    except OSError:
        pass
    return []


def main() -> int:
    thieu = task_thieu(); cu = lenh_cu(); gm = gemini_tre()
    doi_gh = cap_nhat("gemini_hong", gemini_hong(), "Gemini xem video đang hỏng (kênh mới bị hoãn, không duyệt bừa)",
                      "Nhắn Claude 'kiểm Gemini' — xem khoá API / model / hạn mức.")
    doi = cap_nhat("ai_ngung", thieu, "Nhân viên AI KHÔNG chạy hôm nay (quá giờ chưa có báo cáo)",
                   "Mở app Claude máy này xem tác vụ (hết hạn mức / app tắt / máy ngủ). Nhắn Claude 'chạy bù nhân viên AI' để làm bù.")
    doi |= cap_nhat("lenh_cu_chay_ngam", [f"PID {x}" for x in cu], "Lệnh nền của phiên Claude cũ còn chạy > 24 giờ",
                    "Nhắn Claude 'kiểm lệnh chạy ngầm' — Claude đọc lệnh đó làm gì rồi xin bạn cho dừng (không tự dừng).")
    if gm:
        d = cd.doc(); cu_gm = d.get("gemini_yt_tre")
        noi = "Gemini + YouTube đêm chưa chạy: " + "; ".join(gm)
        if not cu_gm or cu_gm.get("viec") != noi:
            d["gemini_yt_tre"] = {"viec": noi, "de_xuat": "Kiểm tra task 'antigravity dem 22h30' hoặc hạn mức Gemini.", "loai": "theo_doi",
                                  "tu_ngay": dt.date.today().isoformat(), "da_nhac_qua_han": False}
            cd.ghi(d); doi = True
    elif cd.doc().get("gemini_yt_tre"):
        # 19/12: truoc day bao "chua chay" xong khong bao gio tu xoa → chay lai roi thi bo
        d = cd.doc(); cu_gm = d.pop("gemini_yt_tre")
        with open(cd.TEP_XONG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ma": "gemini_yt_tre", "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ket_qua": "tu het (canh_ai)", **cu_gm}, ensure_ascii=False) + "\n")
        cd.ghi(d); doi = True
    print(f"AI thiếu: {thieu or 'không'} · lệnh cũ chạy ngầm: {cu or 'không'} · Gemini trễ: {gm or 'không'}")
    doi |= doi_gh
    if doi: cd.day_web()
    return 0


if __name__ == "__main__":
    sys.exit(main())
