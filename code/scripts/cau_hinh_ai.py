"""CAU HINH KHOA API CHO GEMINI + YOUTUBE (16/12/2026).

Khoa API luu rieng trong data/bi_mat/api_keys.json (KHONG dong bo GitHub).
Uu tien bien moi truong (GEMINI_API_KEY, YOUTUBE_API_KEY) roi moi doc file.

    py -X utf8 scripts/cau_hinh_ai.py kiem     # kiem tra trang thai khoa + ket noi thu (khong in lo khoa)
    py -X utf8 scripts/cau_hinh_ai.py tao-mau  # tao tep mau data/bi_mat/api_keys.json neu chua co
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

TEP_KHOA = os.path.join(DA, "data", "bi_mat", "api_keys.json")
MAU = {
    "gemini_api_key": "",
    "youtube_api_key": "",
    "gemini_model": "gemini-flash-latest",
    "ghi_chu": "Khong dong bo GitHub. Dan khoa vao day.",
}


# 19/12: goi mien phi: flash-lite ~500 luot/ngay, flash chi ~20 luot/ngay (het tu sang) → lite lam CHINH
# (1 model co dinh → diem cac kenh so sanh duoc voi nhau); flash-latest de cuoi lam du phong
# 21/12: nguoi dung yeu cau Gemini 4. Thu that: 4-helium xem video YouTube duoc, goi mien phi chay (thinh thoang 503 qua tai
# → tu lui 3.5-flash-lite); 4-neon/4-carbon goi mien phi = 0 luot (429 ngay cau dau); 4-argon da tat (404); 4-hydrogen 503 lien tuc.
# → 4-helium goi mien phi CHI 20 luot/ngay (quotaValue 20, do 21/12) → khong lam model chinh (dem can 60-150 luot).
# Dung Gemini 4 cho viec it ma can hieu sau (MODEL_THEO_VIEC); soat hang loat van 3.5-flash-lite (~500 luot/ngay).
# Het 20 luot → gemini_youtube tu ghi het_han_muc trong ngay va lui model sau.
MODEL_CHINH = "gemini-3.5-flash-lite"
MODEL_DU_PHONG = ["gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest"]
MODEL_MAC_DINH_CU = {"gemini-flash-latest"}
MODEL_GEMINI_4 = "gemini-4-helium"
MODEL_THEO_VIEC = {"hieu_chu_de": MODEL_GEMINI_4, "xem_bung_no": MODEL_GEMINI_4, "chat_web": MODEL_GEMINI_4,
                   "xem_lai_dat": MODEL_GEMINI_4}   # gia tri mac dinh cu ghi trong api_keys.json → theo MODEL_CHINH moi
MODEL_DA_TAT = {"gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.5-pro", "gemini-2.0-flash", "gemini-1.5-flash"}


def _sua_model_cu(m: str) -> str:
    """Model Google da tat cho tai khoan moi → tu doi sang model chinh."""
    return MODEL_CHINH if (m in MODEL_DA_TAT or m in MODEL_MAC_DINH_CU) else m


def dam_bao_tep_mau() -> str:
    os.makedirs(os.path.dirname(TEP_KHOA), exist_ok=True)
    if not os.path.exists(TEP_KHOA):
        tam = TEP_KHOA + ".tmp"
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(MAU, f, ensure_ascii=False, indent=2)
        os.replace(tam, TEP_KHOA)
    return TEP_KHOA


def lay_khoa() -> dict:
    dam_bao_tep_mau()
    try:
        with open(TEP_KHOA, encoding="utf-8-sig") as f:
            d = json.load(f) or {}
    except (OSError, ValueError):
        d = {}
    return {
        "gemini_api_key": (os.environ.get("GEMINI_API_KEY") or d.get("gemini_api_key") or "").strip(),
        "youtube_api_key": (os.environ.get("YOUTUBE_API_KEY") or d.get("youtube_api_key") or "").strip(),
        "gemini_model": _sua_model_cu((os.environ.get("GEMINI_MODEL") or d.get("gemini_model") or MODEL_CHINH).strip()),
        # 18/12: Google tat dan model cu (2.5-flash bao 404 "no longer available to new users") → luon co danh sach du phong
        "gemini_model_du_phong": list(d.get("gemini_model_du_phong") or MODEL_DU_PHONG),
        "tep": TEP_KHOA,
    }


def an_khoa(k: str) -> str:
    if not k: return "(chua co)"
    if len(k) <= 8: return "•••"
    return f"•••{k[-4:]}"


def _agy_m2_nhanh(thu_ket_noi: bool = False) -> dict:
    """Doc trang thai agy M2 (nho cache 30 phut de web nhanh)."""
    tep = os.path.join(DA, "data", "antigravity", "trang_thai_m2.json")
    try:
        with open(tep, encoding="utf-8") as f: nho = json.load(f) or {}
    except (OSError, ValueError):
        nho = {}
    if not thu_ket_noi and time.time() - float(nho.get("ts") or 0) < 1800 and nho:
        return {k: nho.get(k) for k in ("co_bin", "da_dang_nhap", "han_con", "loi")}
    try:
        import cum, may_kia
        toi = cum.may_nay()["ma_may"]
        if toi == "M2":
            import antigravity as ag
            return ag.trang_thai_agy(ep_moi=thu_ket_noi)
        _, out = may_kia.chay("M2", "py -X utf8 scripts/antigravity.py trang-thai", cho=15)
        j = json.loads(out[out.find("{"):out.rfind("}") + 1])
        kq = {**j, "ts": time.time()}
        os.makedirs(os.path.dirname(tep), exist_ok=True)
        with open(tep + ".tmp", "w", encoding="utf-8") as f: json.dump(kq, f, ensure_ascii=False, indent=2)
        os.replace(tep + ".tmp", tep)
        return j
    except Exception as e:
        return {"co_bin": None, "da_dang_nhap": False, "loi": f"M2 khong tra loi ({type(e).__name__})"}


def kiem(thu_ket_noi: bool = True) -> dict:
    k = lay_khoa()
    import antigravity as ag
    import gemini_web as gw
    agy_local = ag.trang_thai_agy(ep_moi=thu_ket_noi)
    agy_m2 = agy_local if not os.path.exists(ag.AGY) else agy_local
    try:
        import cum
        if cum.may_nay()["ma_may"] != "M2":
            agy_m2 = _agy_m2_nhanh(thu_ket_noi=thu_ket_noi)
    except Exception:
        pass
    gw_st = gw.trang_thai()
    ra = {
        "tep_khoa": k["tep"],
        "gemini_co": bool(k["gemini_api_key"]),
        "gemini_duoi": an_khoa(k["gemini_api_key"]),
        "gemini_model": k["gemini_model"],
        "youtube_co": bool(k["youtube_api_key"]),
        "youtube_duoi": an_khoa(k["youtube_api_key"]),
        "agy_co": agy_local["co_bin"],
        "agy_path": agy_local["path"],
        "agy_local": agy_local,
        "agy_m2": agy_m2,
        "gemini_web": gw_st,
    }
    if thu_ket_noi and k["gemini_api_key"]:
        # 18/12: GET thong tin model van 200 du model da tat → thu goi that 1 cau ngan
        # 19/12: model chinh hay het han muc ngay (goi mien phi) → thu ca model du phong, cai nao chay la "ket noi duoc"
        ra["gemini_ket_noi"], loi_ds = False, []
        for mod in dict.fromkeys([k["gemini_model"], *k["gemini_model_du_phong"]]):
            try:
                rq = urllib.request.Request(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent",
                    data=json.dumps({"contents": [{"parts": [{"text": "ok"}]}], "generationConfig": {"maxOutputTokens": 5}}).encode(),
                    method="POST", headers={"x-goog-api-key": k["gemini_api_key"], "Content-Type": "application/json"},
                )
                with urllib.request.urlopen(rq, timeout=15) as r:
                    if r.status == 200:
                        ra["gemini_ket_noi"], ra["gemini_model_dang_chay"] = True, mod
                        break
            except Exception as loi:
                loi_ds.append(f"{mod}: {str(loi)[:60]}")
        if loi_ds: ra["gemini_loi"] = "; ".join(loi_ds)[:240]
    if thu_ket_noi and k["youtube_api_key"]:
        try:
            url = f"https://www.googleapis.com/youtube/v3/videos?part=id&id=dQw4w9WgXcQ&key={k['youtube_api_key']}"
            with urllib.request.urlopen(url, timeout=15) as r:
                ra["youtube_ket_noi"] = r.status == 200
        except Exception as loi:
            ra["youtube_ket_noi"] = False
            ra["youtube_loi"] = str(loi)[:120]
    return ra


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["tao-mau"]:
        print("Da tao/co san:", dam_bao_tep_mau())
    else:
        r = kiem(thu_ket_noi="--khong-thu" not in a)
        print(json.dumps(r, ensure_ascii=False, indent=2))
