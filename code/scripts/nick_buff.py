"""NICK BUFF (26/12/2026, nguoi dung: "5 nick mới 10k fl là buff nên để riêng ra đỡ nhầm vào những nick khác").
Nick nam trong folder ten co chu "buff" = follow mua, khong phai tu tang → bo khoi MOI so chung (tong follow, top tang, moc 1k/10k, chu de, thi nghiem).
Them / bot nick: chi can chuyen folder trong app, khong sua code. CHI DOC DB.

    py -X utf8 scripts/nick_buff.py      # in danh sach
"""
import json, os, sys, threading, time
from contextlib import closing
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
TEP = os.path.join(DA, "data", "nick_buff.json")   # ban luu de dung khi app dang khoa DB: khong co thi so follow nhay +56.000 gia
_nho = {"luc": 0.0, "ds": None}; _khoa = threading.Lock()


def tu_db(c) -> frozenset:
    return frozenset(p for p, ten in c.execute("select p.id, f.name from profiles p join folders f on f.id=p.folder_id where p.deleted_at is null") if "buff" in (ten or "").casefold())


def ds(giu: float = 60) -> frozenset:
    """Tap pid nick buff cua may nay (nho `giu` giay)."""
    with _khoa:
        if _nho["ds"] is not None and time.time() - _nho["luc"] < giu: return _nho["ds"]
        try:
            import db_app
            with closing(db_app.ket_noi()) as c: moi = tu_db(c)
        except Exception:
            if _nho["ds"] is not None: return _nho["ds"]
            try:
                with open(TEP, encoding="utf-8") as f: return frozenset(int(x) for x in json.load(f))
            except (OSError, ValueError, TypeError): return frozenset()
        if moi != _nho["ds"]:
            try:
                tam = f"{TEP}.{os.getpid()}.tam"
                with open(tam, "w", encoding="utf-8") as f: json.dump(sorted(moi), f)
                os.replace(tam, TEP)
            except OSError: pass
        _nho.update(ds=moi, luc=time.time())
        return moi


def bo(d: dict, buff=None) -> dict:
    """{pid: ...} bo nick buff."""
    b = ds() if buff is None else buff
    return {p: v for p, v in d.items() if p not in b} if b else d


if __name__ == "__main__":
    print(f"{len(ds())} nick buff:", sorted(ds()))
