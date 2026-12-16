"""Do tien do bang lan quet cong khai, khong mo profile."""
import datetime as dt


def do_moc(c):
    from tinh_hinh_dang_bai import acc_da_ban
    from web_do import fl_theo_ngay
    ds = fl_theo_ngay()
    hom = dt.date.today()
    ngay = max((k for k in ds if k <= hom.isoformat()), default=None)
    if not ngay or (hom - dt.date.fromisoformat(ngay)).days > 1:
        return {"sat": []}
    moc = dt.date.fromisoformat(ngay)
    truoc = ds.get((moc - dt.timedelta(days=3)).isoformat(), {})
    con = {p for p, in c.execute("select id from profiles where deleted_at is null")} - acc_da_ban(c)
    fl = {p: v for p, v in ds[ngay].items() if p in con and 0 <= v < 1000000}
    sat = [{"pid": p, "fl": v, "tang": v - truoc[p] if p in truoc else None}
           for p, v in fl.items() if 500 <= v < 1000]
    sat.sort(key=lambda x: -x["fl"])
    return {"ngay": moc.strftime("%d/%m"), "sat": sat, "doc": len(fl),
            "tren": sum(v > 1000 for v in fl.values()),
            "dung": sum(v == 1000 for v in fl.values())}
