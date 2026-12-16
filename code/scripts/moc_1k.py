"""Do tien do bang lan quet cong khai, khong mo profile."""
import datetime as dt


def do_moc(c, chi_tiet=False):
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
    kq = {"ngay": moc.strftime("%d/%m"), "sat": sat, "doc": len(fl),
            "tren": sum(v > 1000 for v in fl.values()),
            "dung": sum(v == 1000 for v in fl.values())}

    if chi_tiet:
        kq["nhom"] = nhom_15(c, ds, moc, fl)
    return kq


def nhom_15(c, ds, moc, fl):
    import statistics as st
    from web_do import kho_video
    # Dung ngay lich dia phuong, chi tinh bai truoc ngay quet.
    bat = {p for p, in c.execute("select distinct profile_id from profile_schedules where enabled=1")}
    kv = kho_video()
    tu = (moc - dt.timedelta(days=9)).isoformat()
    den = (moc - dt.timedelta(days=3)).isoformat()
    k = dict(du=0, co_so=0, dat=0, cham=0, it_view=0, co_view=0, thieu=0,
             canh_bao=[], som=0, hoi_phuc=0, mau=0)
    for p, ngay, n in c.execute("""
            select profile_id,min(date(posted_at,'localtime')),count(*)
            from post_history where result='success' and date(posted_at,'localtime') < ?
            group by profile_id""", (moc.isoformat(),)):
        if p not in fl or not ngay:
            continue
        dau = dt.date.fromisoformat(ngay)
        ngay15 = dau + dt.timedelta(days=15)
        if ngay15 > moc:
            if (moc - dau).days >= 7 and p in bat and fl[p] < 10:
                bai = [r["view_48h"] for r in kv.get(p, [])
                       if ngay <= (r.get("ngay") or "") <= den and isinstance(r.get("view_48h"), (int, float))]
                if len(bai) >= 3 and st.median(bai) >= 300:
                    k["canh_bao"].append(dict(pid=p, fl=fl[p], xem=round(st.median(bai))))
            continue
        k["du"] += 1
        v = ds.get(ngay15.isoformat(), {}).get(p)
        if v is not None and 0 <= v < 1000000:
            k["co_so"] += 1
            k["dat"] += int(v >= 1000)
            tuan = ds.get((dau + dt.timedelta(days=7)).isoformat(), {}).get(p)
            if tuan is not None and 0 <= tuan < 10:
                k["mau"] += 1
                k["hoi_phuc"] += int(v >= 100)
        if fl[p] >= 10:
            continue
        k["cham"] += 1
        if p not in bat or n < 15:
            continue
        xem = [r["view_48h"] for r in kv.get(p, [])
               if tu <= (r.get("ngay") or "") <= den and isinstance(r.get("view_48h"), (int, float))]
        if len(xem) < 3:
            k["thieu"] += 1
        elif st.median(xem) < 300:
            k["it_view"] += 1
        else:
            k["co_view"] += 1
    k["som"] = len(k["canh_bao"])
    k["canh_bao"] = sorted(k["canh_bao"], key=lambda x: -x["xem"])[:5]
    return k
