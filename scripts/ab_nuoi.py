"""A/B test NUOI profile (30/11/2026): kiem chung "nuoi profile" (luot web truoc khi login) co dang khong.
Nguoi dung 30/11 chot: tu toi uu, chia doi lo moi de so sanh.

Nhom A = NUOI (luot Google/bao/shop/YouTube + TikTok khach truoc khi dang nhap).
Nhom B = KHONG NUOI (tao xong dang nhap thang).
Chia theo id: tu BAT_DAU_ID tro di, id CHAN = A (nuoi), id LE = B (khong nuoi)
  -> moi lo ~50/50, cung thoi diem tao nen so sanh cong bang.
Profile id < BAT_DAU_ID: NGOAI thi nghiem (lo 348-397 da nuoi het truoc khi chot) -> nuoi binh thuong.

Ghi: data/ab_nuoi.json. Chi phan nhom + ghi file, KHONG mo trinh duyet, KHONG dang nhap.
"""
import json, os, sys, datetime as dt

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phan_lo
TEP = os.path.join(DA, "data", "ab_nuoi.json")
BAT_DAU_ID = 398   # lo 348-397 (30/11) da nuoi het -> ngoai thi nghiem; thi nghiem bat dau tu id 398


def doc():
    if os.path.exists(TEP):
        return json.load(open(TEP, encoding="utf-8"))
    return {
        "bat_dau_id": BAT_DAU_ID,
        "bat_dau_ngay": dt.date.today().isoformat(),
        "mo_ta": "A=nuoi, B=khong nuoi; chia id chan/le tu bat_dau_id. Ngoai = id < bat_dau_id (nuoi binh thuong).",
        "nhom": {"A": [], "B": []},
        "ngoai": [],
    }


def nhom_cua(pid):
    """Tra ve 'A' (nuoi), 'B' (khong nuoi), hoac None (ngoai thi nghiem)."""
    pid = int(pid)
    if pid < BAT_DAU_ID:
        return None
    # 04/12: chi nhom TEST (30%) vao A/B nuoi; production (70%) -> None = nuoi binh thuong (ngach manh).
    if not phan_lo.la_test(pid):
        return None
    return "A" if pid % 2 == 0 else "B"


def chia(ids):
    """Phan nhom danh sach id moi (chua nuoi) + ghi file.
    Tra ve (can_nuoi, nhomB):
      - can_nuoi = nhom A + profile ngoai thi nghiem  (deu NUOI nhu cu)
      - nhomB    = nhom B                               (KHONG nuoi)"""
    c = doc()
    A = set(c["nhom"]["A"]); B = set(c["nhom"]["B"]); ngoai = set(c.get("ngoai", []))
    can_nuoi, nhomB = [], []
    for pid in ids:
        pid = int(pid)
        g = nhom_cua(pid)
        if g == "B":
            B.add(pid); nhomB.append(pid)
        elif g == "A":
            A.add(pid); can_nuoi.append(pid)
        else:
            ngoai.add(pid); can_nuoi.append(pid)
    c["nhom"]["A"] = sorted(A)
    c["nhom"]["B"] = sorted(B)
    c["ngoai"] = sorted(ngoai)
    c["cap_nhat"] = dt.datetime.now().isoformat(timespec="seconds")
    os.makedirs(os.path.dirname(TEP), exist_ok=True)
    json.dump(c, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return can_nuoi, nhomB


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        test = [int(x) for x in sys.argv[1].replace(" ", "").split(",") if x]
        a, b = chia(test)
        print("can_nuoi (A + ngoai):", a)
        print("nhomB (khong nuoi):", b)
    print("Cau hinh hien tai:", json.dumps(doc(), ensure_ascii=False, indent=2))
