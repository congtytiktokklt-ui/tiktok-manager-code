# -*- coding: utf-8 -*-
"""THU NGACH XAY NHA (25/12/2026, nguoi dung: "duyet het mien la lam ngon"). doi_kenh_tu_dong.doi() hoi tep nay truoc khi doi kenh.

Chi nick M2 von DA den luot doi kenh theo luat (chet view >= 7 ngay) → khong nick nao bi dung them vi thi nghiem.
T: sang kenh THO THAT DANG LAM VIEC (thach cao, trat tuong, xay gach, be tong, ong nuoc...) — kieu cua nick thang o M1;
   mo hinh mini, tong hop, nguoi noi truoc may thi khong len nen khong dua vao KENH.
C: doi kenh theo luat thuong, tranh chu de nha cua. Cung ngay, cung luat → chi khac ngach. So: data/thi_nghiem_xay_nha_2512.json (web tu so).
Du MOI_NHOM hoac qua NHAN_DEN thi thoi nhan, luat doi kenh lai nhu cu.   py -X utf8 scripts/thu_xay_nha.py  # xem
"""
import datetime as dt, json, os, re, sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
TEP = os.path.join(DA, "data", "thi_nghiem_xay_nha_2512.json")
TEN, MAY, MOI_NHOM = "xay_nha_2512", "M2", 15
NHAN_DEN, SO_NGAY = dt.date(2026, 12, 30), dt.date(2027, 1, 7)
CHU_DE = "nha cua - xay dung"
# Gemini da xem 2 video that tung kenh 25/12: canh lam that, khong nguoi noi truoc may
KENH = ["@CraftManship-s8j", "@Reidstonemasonry", "@FinerFinishconcrete", "@NickPaves", "@titaniumwaterutilities4212", "@FloorDayByDay",
        "@SolariTrick", "@huscroftflooring8192", "@diyalik", "@Oxford-k4p"]
RE_GIA = re.compile(r"domino|science project|\bmini\b|animation|\bAI\b|lego|adamrose|roblox", re.I)   # do choi, mo hinh, tong hop: nick M1 dung kieu nay khong len


def doc() -> dict:
    try:
        with open(TEP, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


def dang_nhan() -> bool:
    import cum
    return cum.may_nay()["ma_may"] == MAY and dt.date.today() <= NHAN_DEN and doc().get("trang_thai", "dang_chay") == "dang_chay"


def chia(pid: int, chu_de_cu: str) -> tuple[str | None, list[str]]:
    """→ ("T", kenh thu lan luot) | ("C", []) | (None, []) = ngoai thi nghiem."""
    if not dang_nhan() or chu_de_cu == CHU_DE: return None, []
    from thi_nghiem import nhom
    nick = doc().get("nick") or []; n = nhom(TEN, pid)
    if any(x["pid"] == pid for x in nick) or sum(x["nhom"] == n for x in nick) >= MOI_NHOM: return None, []
    if n == "C": return "C", []
    import kho_kenh
    kho = kho_kenh.da_duyet()   # chua nick nao cua ca cum dung
    con = {(k.get("handle") or "").lower() for k in kho}
    ds = [h for h in KENH if h.lower() in con]
    xem = kho_kenh.doc_json("gemini_yt/da_xem.json", {}) or {}   # het danh sach → kenh xay nha moi tim dem, Gemini may nay da xem va cho dat
    ds += [k["handle"] for k in kho if (k.get("handle") or "").strip("@ ") and k["handle"] not in KENH and k.get("chu_de") == CHU_DE and k.get("ngach_nho") == "xay nha / cong truong"
           and (xem.get(k["cid"]) or {}).get("dat") is True and not RE_GIA.search(" ".join(k.get("mau") or []))]
    ds = ds[:4]
    return ("T", ds) if ds else (None, [])


def ghi(pid: int, n: str, kenh: str) -> None:
    d = doc() or {"ten": "Nick chết lượt xem chuyển sang ngách xây nhà (T) so với chuyển sang ngách khác (C)", "bat_dau": f"{dt.date.today()}",
                  "so_ket_qua": f"{SO_NGAY}", "trang_thai": "dang_chay", "cach_so": "+fl/ngày và tỷ lệ nick tăng từ ngày đổi kênh, T so với C",
                  "hoan_tac": "không cần: nick đã tới lượt đổi kênh theo luật", "nguoi_dung": "25/12 'duyệt hết miễn là làm ngon'", "nick": []}
    d["nick"].append({"pid": pid, "nhom": n, "vao": f"{dt.date.today()}", "kenh": kenh})
    with open(TEP + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(TEP + ".tmp", TEP)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import kho_kenh
    k = {(x.get("handle") or "").lower(): x for x in kho_kenh.da_duyet()}
    nick = doc().get("nick") or []
    print("đang nhận:", dang_nhan(), "| T", sum(x["nhom"] == "T" for x in nick), "C", sum(x["nhom"] == "C" for x in nick), f"/ {MOI_NHOM}")
    for h in KENH: print(h, "còn dùng được" if h.lower() in k else "KHÔNG còn trong kho", {a: k.get(h.lower(), {}).get(a) for a in ("sub", "trung_vi_chung", "en", "hindi", "chu_de")})
