"""THI NGHIEM "CHU DE LON -> LOC NGACH NHO" cho NICK MOI (07/12/2026).
Nguoi dung 07/12: "test chu de lon 2 chu that rong, sau do loc ngach nho; ngach win la ngach nho";
"nick dang lam ngon tuyet doi khong doi kenh"; test CHI tren nick moi.

Cach chay: gan_kenh_moi.py (tu nick_moi.py / buoi_sang.py) goi chon_kenh() cho phan nick TEST (phan_lo.la_test) MOI CHUA CO KENH.
Moi chu de lon (15, scripts/chu_de_lon.py) nhan toi `muc_moi_chu_de` nick (mac dinh 6) chia DEU `ngach_moi_chu_de` ngach nho
(mac dinh 2 -> 3 nick/ngach, du toi thieu de so trung vi). Ngach chon = ngach co nhieu kenh nhat trong kho; vong sau thu ngach khac. Du het -> nick TEST quay ve cach chon cu. Danh sach nhom: data/thi_nghiem_chu_de_lon_0712.json.

CONG TAC: "trang_thai" trong file:
  cho_duyet  (mac dinh) -> KHONG tu ap (nick_moi/buoi_sang khong dung toi). Xem truoc: gan_kenh_moi.py <ids> --thi-nghiem-cdl
  dang_gan   -> gan_kenh_moi tu chia nick TEST moi vao thi nghiem toi khi du muc
  du / dung  -> khong gan them
    py -X utf8 scripts/thi_nghiem_chu_de_lon.py              # xem tien do (chu de lon x ngach, da gan bao nhieu)
    py -X utf8 scripts/thi_nghiem_chu_de_lon.py bat|dung     # doi trang_thai (bat = dang_gan) — CHI khi nguoi dung dong y
So ket qua sau 7 ngay: scripts/so_ngach_chu_de_lon.py
"""
import collections, datetime as dt, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import chu_de_lon

TEP = os.path.join(DA, "data", "thi_nghiem_chu_de_lon_0712.json")
MAC_DINH = {
    "ten": "Chủ đề LỚN → lọc NGÁCH NHỎ (nick mới)",
    "bat_dau": "2026-12-07",
    "trang_thai": "cho_duyet",
    "muc_moi_chu_de": 6,
    "ngach_moi_chu_de": 2,
    "so_ngay_do": 7,
    "chu_de_lon": list(chu_de_lon.CHU_DE_LON),
    "luat": ["chi nick MOI chua co kenh, nhom TEST (phan_lo.la_test)", "khong dung nick trong data/nick_bao_ve.json",
             "kenh < 100k sub, nuoc noi tieng Anh, tieu de mau >= 70% tieng Anh", "so ket qua TRONG CUNG lo ngay gan, >= 3 nick/ngach, trung vi"],
    "nick": [],
}


def doc():
    try: d = json.load(open(TEP, encoding="utf-8"))
    except (OSError, ValueError): d = {}
    for k, v in MAC_DINH.items(): d.setdefault(k, v if not isinstance(v, list) else list(v))
    return d


def luu(d):
    tam = TEP + ".tmp"
    json.dump(d, open(tam, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tam, TEP)


def muc_cua(d, cd):
    """08/12: muc nick rieng tung chu de (vd "tre: nhay" chi 2 nick vi rui ro nhac ban quyen/tre con), mac dinh muc_moi_chu_de."""
    return int((d.get("muc_rieng") or {}).get(cd, d.get("muc_moi_chu_de", 6)))


def dang_chay(d=None):
    return (d or doc()).get("trang_thai") == "dang_gan"


def nick_bao_ve():
    try: return {int(x) for x in json.load(open(os.path.join(DA, "data", "nick_bao_ve.json"), encoding="utf-8")).get("nick", {})}
    except (OSError, ValueError): return set()


def chon_kenh(pids, tru_cid=(), d=None, kho=None):
    """pids: nick TEST moi (da loc hop le). -> list (pid, kenh) cho nick vao thi nghiem; nick con lai tu lo cach cu.
    kenh co them 'lon', 'ngach', 'thi_nghiem'='chu_de_lon'. Khong ghi file (ghi sau khi luu lich OK: ghi_nhan)."""
    d = d or doc(); muc = int(d.get("muc_moi_chu_de", 6)); bv = nick_bao_ve()
    pids = [p for p in pids if p not in bv]
    tru = set(tru_cid) | {x.get("cid") for x in d["nick"]}
    kho = [k for k in (kho if kho is not None else chu_de_lon.kenh_thi_nghiem()) if k["cid"] not in tru]
    dem_lon = collections.Counter(x["lon"] for x in d["nick"])
    dem_nho = collections.Counter((x["lon"], x["ngach"]) for x in d["nick"])
    nhom = collections.defaultdict(lambda: collections.defaultdict(list))
    for k in sorted(kho, key=lambda k: -(k.get("trung_vi_chung") or 0)):
        nhom[k["lon"]][k["ngach"]].append(k)
    thu_tu = [cd for cd in d["chu_de_lon"] if cd in chu_de_lon.CHU_DE_LON]
    ra, truoc = [], None
    toi_thieu = 3   # ngach MOI chi duoc chon khi kho con >= 3 kenh dung ngach (du 3 nick de so trung vi)
    so_ng = int(d.get("ngach_moi_chu_de", 2))

    def ngach_cua(lon):
        """Ngach dung cho chu de: ngach da co nick (giu nguyen) + ngach moi nhieu kenh nhat (>= toi_thieu kenh), toi da so_ng."""
        da_co = [n for (l, n), c in dem_nho.items() if l == lon and c > 0]
        moi = sorted((n for n in nhom[lon] if n not in da_co and len(nhom[lon][n]) >= toi_thieu), key=lambda n: (n.endswith("chung"), -len(nhom[lon][n])))   # ngach "chung" (khong ro ngach) xep sau
        return [n for n in (da_co + moi)[:so_ng] if nhom[lon][n]]

    for pid in pids:
        con = [cd for cd in thu_tu if dem_lon[cd] < muc_cua(d, cd) and ngach_cua(cd)]
        if not con: break   # chu de nao cung du / het kenh -> nick con lai di cach cu
        con.sort(key=lambda cd: (dem_lon[cd], thu_tu.index(cd)))
        lon = con[0] if not (con[0] == truoc and len(con) > 1) else con[1]   # 2 nick ke nhau khac chu de
        # moi chu de chi `ngach_moi_chu_de` ngach (mac dinh 2) de moi ngach co >= 3 nick so duoc. Vong sau (ngach khac) = dot moi.
        ngach = min(ngach_cua(lon), key=lambda n: (dem_nho[(lon, n)], n))
        k = nhom[lon][ngach].pop(0)
        ra.append((pid, {**k, "thi_nghiem": "chu_de_lon"}))
        dem_lon[lon] += 1; dem_nho[(lon, ngach)] += 1; truoc = lon
    return ra


def ghi_nhan(ds):
    """ds: list dict {pid, lon, ngach, cid, handle, kenh, chu_de, ngay_gan} da LUU LICH OK -> them vao file (bo trung pid)."""
    d = doc(); co = {x["pid"] for x in d["nick"]}; n = 0
    for x in ds:
        if x["pid"] in co: continue
        d["nick"].append(x); co.add(x["pid"]); n += 1
    if d["trang_thai"] == "dang_gan":
        muc = int(d.get("muc_moi_chu_de", 6)); dem = collections.Counter(x["lon"] for x in d["nick"])
        if all(dem[cd] >= muc_cua(d, cd) for cd in d["chu_de_lon"]): d["trang_thai"] = "du"; d["du_luc"] = dt.datetime.now().isoformat(timespec="seconds")
    luu(d)
    return n


def in_tien_do():
    d = doc(); muc = int(d.get("muc_moi_chu_de", 6))
    kho = chu_de_lon.kenh_thi_nghiem()
    k_lon = collections.Counter(k["lon"] for k in kho)
    g = collections.defaultdict(collections.Counter)
    for x in d["nick"]: g[x["lon"]][x["ngach"]] += 1
    print(f"Thí nghiệm: {d['ten']} | trạng thái: {d['trang_thai']} | mục {muc} nick/chủ đề | đã gán {len(d['nick'])} nick")
    for cd in d["chu_de_lon"]:
        n = sum(g[cd].values())
        print(f"  {chu_de_lon.TEN_VN.get(cd, cd):22s} {n}/{muc_cua(d, cd)} nick | kho còn {k_lon[cd]:3d} kênh | " + ", ".join(f"{a} {b}" for a, b in g[cd].most_common()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a and a[0] in ("bat", "dung"):
        d = doc(); d["trang_thai"] = "dang_gan" if a[0] == "bat" else "dung"
        d.setdefault("lich_su", []).append(f"{dt.datetime.now():%Y-%m-%d %H:%M} {a[0]}"); luu(d)
        print("trang_thai =", d["trang_thai"])
    else:
        if not os.path.exists(TEP): luu(doc())
        in_tien_do()
