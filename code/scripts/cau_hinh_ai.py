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
    "gemini_model": "gemini-2.5-flash",
    "ghi_chu": "Khong dong bo GitHub. Dan khoa vao day.",
}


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
        "gemini_model": (os.environ.get("GEMINI_MODEL") or d.get("gemini_model") or "gemini-2.5-flash").strip(),
        "tep": TEP_KHOA,
    }


def an_khoa(k: str) -> str:
    if not k: return "(chua co)"
    if len(k) <= 8: return "•••"
    return f"•••{k[-4:]}"


def kiem(thu_ket_noi: bool = True) -> dict:
    k = lay_khoa()
    import antigravity as ag
    co_agy = os.path.exists(ag.AGY)
    ra = {
        "tep_khoa": k["tep"],
        "gemini_co": bool(k["gemini_api_key"]),
        "gemini_duoi": an_khoa(k["gemini_api_key"]),
        "gemini_model": k["gemini_model"],
        "youtube_co": bool(k["youtube_api_key"]),
        "youtube_duoi": an_khoa(k["youtube_api_key"]),
        "agy_co": co_agy,
        "agy_path": ag.AGY,
    }
    if thu_ket_noi and k["gemini_api_key"]:
        try:
            rq = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{k['gemini_model']}",
                headers={"x-goog-api-key": k["gemini_api_key"]},
            )
            with urllib.request.urlopen(rq, timeout=15) as r:
                ra["gemini_ket_noi"] = r.status == 200
        except Exception as loi:
            ra["gemini_ket_noi"] = False
            ra["gemini_loi"] = str(loi)[:120]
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
