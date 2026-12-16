"""Dem theo nick, chi dung lan doc hop le. Khong mo profile."""
import datetime as dt
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def hop_le(x):
    fl = x.get("fl")
    ten = str(x.get("uid_db") or "").casefold()
    return (type(fl) is int and 0 <= fl < 1000000 and x.get("code") in (0, "0", None)
            and (not ten or ten == str(x.get("uid") or "").casefold()))


def doc(tep, kieu, ds=None):
    co, tot, hong = set(), set(), 0
    if tep.is_file():
        with tep.open(encoding="utf-8-sig") as f:
            for dong in f:
                if not dong.strip():
                    continue
                try:
                    x = json.loads(dong)
                    p = int(x["pid"])
                except (ValueError, KeyError, TypeError):
                    hong += 1
                    continue
                if ds is not None and p not in ds:
                    continue
                co.add(p)
                if kieu == "fl":
                    ok = hop_le(x) and (ds is None or str(x.get("uid_db") or "").casefold() == ds[p])
                else:
                    ok = x.get("ok") is True and isinstance(x.get("video"), list)
                if ok:
                    tot.add(p)
    return dict(doc=len(tot), loi=len(co - tot), thieu=len(ds.keys() - co) if ds is not None else None,
                can=len(ds) if ds is not None else None, hong=hong, co_tep=tep.is_file())


def so(ngay=None):
    ngay = ngay or dt.date.today()
    ma = ngay.strftime("%d%m")
    thu_muc = DATA / "sheet_tt_us"
    def tep(p):
        if p.is_file() and dt.date.fromtimestamp(p.stat().st_mtime).year != ngay.year:
            return p.with_suffix(".khac_nam")
        return p
    try:
        danh_sach = json.loads(tep(thu_muc / f"ds_quet_{ma}.json").read_text(encoding="utf-8-sig"))
        ds = {int(x["pid"]): str(x["uid"]).casefold() for x in danh_sach}
    except (OSError, ValueError, KeyError, TypeError):
        ds = None
    try:
        ids = json.loads(tep(DATA / "luot_xem" / f"ds_{ma}.json").read_text(encoding="utf-8"))
        xem = dict.fromkeys(int(x) for x in ids)
    except (OSError, ValueError, TypeError):
        xem = None
    return {"fl": doc(tep(thu_muc / f"quet_{ma}.jsonl"), "fl", ds),
            "view": doc(tep(DATA / "luot_xem" / f"{ma}.jsonl"), "view", xem)}


if __name__ == "__main__":
    print(json.dumps(so(), ensure_ascii=False))
