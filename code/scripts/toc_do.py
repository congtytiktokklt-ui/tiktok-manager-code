"""Do tren cung nick, cung tuoi, cung may. Khong ghi vao app."""
from collections import Counter, defaultdict
from datetime import date, timedelta
import json


def chia_tuoi(ngay):
    return "0–2" if ngay < 3 else "3–6" if ngay < 7 else "7–14" if ngay < 15 else "15+"


def tien_do(ds, moc, fl, tuoi):
    # So sanh hai khoang lien tiep tren cung tap nick, khong thay so thieu bang 0.
    def lan(n):
        return ds.get((moc - timedelta(days=n)).isoformat(), {})
    qua, kia = lan(1), lan(2)
    chung = fl.keys() & qua.keys() & kia.keys()
    ss = dict(mau=len(chung), nay=sum(fl[p] > qua[p] for p in chung),
              truoc=sum(qua[p] > kia[p] for p in chung))
    nhom = []
    for nhan in ("0–2", "3–6", "7–14", "15+"):
        tap = [p for p in fl.keys() & qua.keys() if p in tuoi and tuoi[p] >= 0 and chia_tuoi(tuoi[p]) == nhan]
        if tap:
            nhom.append(dict(tuoi=nhan, mau=len(tap), tang=sum(fl[p] > qua[p] for p in tap),
                             nhanh=sum(fl[p] - qua[p] >= 10 for p in tap)))
    moc_moi = [dict(moc=m, dat=sum(qua[p] < m <= fl[p] for p in fl.keys() & qua.keys()))
               for m in (10, 100, 1000)]
    return dict(so_sanh=ss, tuoi=nhom, qua_moc=moc_moi)


def so_ngach(kv, cd, ngach, kenh, tuoi, fl, den):
    # Xet hai cua so 3 ngay rieng biet. Chi nhan kenh da co bai truoc dau cua so.
    if not den:
        return []
    moc = date.fromisoformat(den)
    dong = []
    for cach in (0, 3):
        cuoi = (moc - timedelta(days=cach)).isoformat()
        dau = (moc - timedelta(days=cach + 3)).isoformat()
        a, b = fl.get(dau, {}), fl.get(cuoi, {})
        nen, nhom = defaultdict(Counter), defaultdict(Counter)
        for p in a.keys() & b.keys() & cd.keys():
            if tuoi.get(p, -1) < cach + 3 or not kenh.get(p):
                continue
            bai = [(r.get("ngay") or "", r.get("kenh")) for r in kv.get(p, []) if r.get("ngay")]
            truoc = [n for n, k in bai if n < dau and k == kenh[p]]
            if not truoc:
                continue
            tu = max(truoc)
            if any(k != kenh[p] for n, k in bai if tu <= n <= den):
                continue
            if not any(dau <= n < cuoi for n, _ in bai):
                continue
            tuoi_p = chia_tuoi(tuoi[p] - cach)
            tang = b[p] - a[p]
            so = dict(mau=1, tang=int(tang > 0), nhanh=int(tang >= 30))
            nen[tuoi_p].update(so)
            nhom[cd[p], "", tuoi_p].update(so)
            if ngach.get(p) not in (None, "", "?"):
                nhom[cd[p], ngach[p], tuoi_p].update(so)
        for (ten, nho, tuoi_p), so in sorted(nhom.items()):
            khac = nen[tuoi_p] - so
            if khac["mau"] < 15:
                continue
            dong.append(dict(cd=ten, ngach=nho, tuoi=tuoi_p, cach=cach, **so,
                             nen=khac["mau"], tang_nen=khac["tang"], nhanh_nen=khac["nhanh"]))
    return dong


def xep(bang, nho=False):
    # Mau nen rieng tung may x tuoi. Co mau nho ve 0, khong nhan rong tu mot dot no.
    tong = defaultdict(Counter)
    for ma, ds in bang.items():
        for x in ds:
            if bool(x["ngach"]) != nho:
                continue
            k = (x["cd"], x["ngach"])
            o = tong[k, x["cach"]]
            n = x["mau"]
            o.update(mau=n, tang=x["tang"], nhanh=x["nhanh"],
                     vuot=x["tang"] - n*x["tang_nen"]/x["nen"],
                     vuot_nhanh=x["nhanh"] - n*x["nhanh_nen"]/x["nen"])
    ra = []
    for ((ten, ngach), cach), o in tong.items():
        if cach:
            continue
        cu = tong.get(((ten, ngach), 3), Counter())
        def diem(v):
            return round(100 * (0.7*v["vuot"] + 0.3*v["vuot_nhanh"]) / (v["mau"] + 20), 2)
        nay, truoc = diem(o), diem(cu)
        # Ca hai ky phai cung chieu ve ty le nick tang, ke ca khi diem toc do cao.
        lap = (min(o["mau"], cu["mau"]) >= 15 and nay * truoc > 0
               and o["vuot"] * nay > 0 and cu["vuot"] * truoc > 0)
        ra.append(dict(cd=ten, ngach=ngach, mau=o["mau"], tang=o["tang"], nhanh=o["nhanh"],
                       lech=round(100*o["vuot"]/o["mau"], 1), mau_cu=cu["mau"],
                       diem=round((nay + truoc)/2, 2) if lap else None))
    return sorted(ra, key=lambda x: (x["diem"] is None, -(x["diem"] or 0), -x["mau"], x["cd"], x["ngach"]))


def ca_cum():
    import cum, web_do
    ma = cum.may_nay()["ma_may"]
    bang, thieu = {}, []
    def them(ten, d):
        if d.get("ngay_quet") == date.today().isoformat() and d.get("doi_chieu") and d.get("du_quet"):
            bang[ten] = d["doi_chieu"]
        else:
            thieu.append(ten)
    them(ma, web_do.chu_de())
    for m in cum.ds_may():
        try:
            them(m["ma"], json.loads(cum._lay(m["dia_chi"], "/app/api/chu-de", cho=18)))
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            thieu.append(m["ma"])
    return dict(may=list(bang), thieu=thieu, chu_de=xep(bang), ngach=xep(bang, True))


if __name__ == "__main__":
    d = ca_cum()
    print("Có số", d["may"], "chưa đủ", d["thieu"])
    for k in ("chu_de", "ngach"):
        print(k, "· tăng/mẫu · từ +10/ngày · chênh điểm % tăng so cùng tuổi · điểm hai kỳ")
        for x in d[k][:10]:
            print(x["cd"], x["ngach"], f"{x['tang']}/{x['mau']}", x["nhanh"], x["lech"], x["diem"])
