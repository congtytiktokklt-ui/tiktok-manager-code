"""Do tien do bang lan quet cong khai, khong mo profile."""
import datetime as dt


def so_hai_lan(fl, truoc):
    # Chi so sanh cung profile co du so hai ngay lien tiep.
    tang = sorted((fl[p] - truoc[p] for p in fl.keys() & truoc.keys()), reverse=True)
    if not tang:
        return None
    return dict(mau=len(tang), tang=sum(x > 0 for x in tang),
                dung=sum(x == 0 for x in tang), giam=sum(x < 0 for x in tang),
                rong=sum(tang), dau=sum(max(0, x) for x in tang[:10]),
                duong=sum(max(0, x) for x in tang))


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
    hom_qua = (moc - dt.timedelta(days=1)).isoformat()
    kq = {"ngay": moc.strftime("%d/%m"), "ngay_quet": ngay, "sat": sat, "doc": len(fl),
            "bien_dong": so_hai_lan(fl, ds.get(hom_qua, {})),
            "tren": sum(v > 1000 for v in fl.values()),
            "dung": sum(v == 1000 for v in fl.values())}

    if chi_tiet:
        import toc_do, hieu_qua_kenh as hq
        tuoi = {}
        kq["nhom"] = nhom_15(c, ds, moc, fl, tuoi)
        kq["sau_doi"] = hq.sau_doi(ds, moc, hq.lan_doi(moc), con, hq.phan_cong())
        kq["cai_to"] = hq.sau_cai_to(ds, moc, con)
        kq.update(toc_do.tien_do(ds, moc, fl, tuoi))
    return kq


def ngay_dat(ds, dau, p):
    # Chi dem lan dau quan sat duoc khi co du 15 moc ngay.
    day = [ds.get((dau + dt.timedelta(days=i)).isoformat(), {}).get(p) for i in range(1, 16)]
    if any(v is None for v in day):
        return None
    return {m: next((i for i, v in enumerate(day, 1) if v >= m), None) for m in (10, 100, 1000)}


def nhom_15(c, ds, moc, fl, tuoi=None, can_soi=None):
    import statistics as st
    from web_do import kho_video
    # Dung ngay lich dia phuong, chi tinh bai truoc ngay quet.
    bat = {p for p, in c.execute("select distinct profile_id from profile_schedules where enabled=1")}
    import hieu_qua_kenh as hq
    kv = hq.loc(kho_video(), hq.phan_cong())
    tu = (moc - dt.timedelta(days=9)).isoformat()
    den = (moc - dt.timedelta(days=3)).isoformat()
    k = dict(du=0, co_so=0, dat=0, cham=0, it_view=0, co_view=0, thieu=0,
             canh_bao=[], som=0, hoi_phuc=0, mau=0)
    k["som_it"] = k["som_thieu"] = k["du_15_lan"] = k["co_studio"] = 0
    toc_do = {10: [], 100: [], 1000: []}
    k["ngay7"] = [dict(nhom=x, mau=0, dat=0) for x in ("Dưới 10", "10–99", "Từ 100")]
    # Dung cung moc tai su dung profile voi bo dem bai dang.
    from db_app import luot_dang_thanh_cong
    truoc = dt.datetime.combine(moc, dt.time()).astimezone(dt.timezone.utc).isoformat(timespec="seconds")[:19]
    for p, gio in luot_dang_thanh_cong(c).items():
        if p not in fl:
            continue
        bai_cu = [t for t in gio if t < truoc]
        if not bai_cu:
            continue
        n = len(bai_cu)
        dau = dt.datetime.fromisoformat(min(bai_cu)).astimezone().date()
        if tuoi is not None:
            tuoi[p] = (moc - dau).days
        ngay = dau.isoformat()
        ngay15 = dau + dt.timedelta(days=15)
        if ngay15 > moc:
            if (moc - dau).days >= 7 and p in bat and fl[p] < 10:
                ds_bai = [r for r in kv.get(p, [])
                          if ngay <= (r.get("ngay") or "") <= den and
                          type(r.get("view_48h")) in (int, float) and r["view_48h"] >= 0]
                if len(ds_bai) < 3:
                    k["som_thieu"] += 1
                    continue
                xem_tv = st.median(r["view_48h"] for r in ds_bai)
                if xem_tv < 300:
                    k["som_it"] += 1
                else:
                    do = [r for r in ds_bai if r.get("st_view") and r.get("st_follow_moi") is not None]
                    so_bai = len(do)
                    if can_soi is not None and not so_bai:
                        can_soi[p] = xem_tv
                    k["co_studio"] += int(so_bai > 0)
                    k["canh_bao"].append(dict(pid=p, fl=fl[p], xem=round(xem_tv), bai_studio=so_bai,
                                               view=sum(r["st_view"] for r in do),
                                               moi=sum(r["st_follow_moi"] for r in do)))
            continue
        k["du"] += 1
        lan_dau = ngay_dat(ds, dau, p)
        if lan_dau is not None:
            k["du_15_lan"] += 1
            for nguong, luc in lan_dau.items():
                if luc is not None:
                    toc_do[nguong].append(luc)
        v = ds.get(ngay15.isoformat(), {}).get(p)
        if v is not None and 0 <= v < 1000000:
            k["dat100"] = k.get("dat100", 0) + int(v >= 100)
            k["co_so"] += 1
            k["dat"] += int(v >= 1000)
            tuan = ds.get((dau + dt.timedelta(days=7)).isoformat(), {}).get(p)
            if tuan is not None and 0 <= tuan < 1000000:
                nhom = k["ngay7"][int(tuan >= 10) + int(tuan >= 100)]
                nhom["mau"] += 1
                nhom["dat"] += int(v >= 100)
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
    k["toc_do"] = [dict(moc=m, dat=len(v), ngay_tv=st.median(v) if v else None)
                    for m, v in toc_do.items()]
    k["som"] = len(k["canh_bao"])
    k["canh_bao"] = sorted(k["canh_bao"], key=lambda x: -x["xem"])[:5]
    return k
