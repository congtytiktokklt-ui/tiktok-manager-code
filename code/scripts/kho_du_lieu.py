"""KHO DU LIEU SQLITE CUC BO (16/12/2026) — thay viec doc lai JSONL 91 MB + 20 MB moi luot.

Dong bo tang dan (incremental theo byte_offset) tu:
  - data/tim_link_99/danh_gia.jsonl -> bang kenh_yt (data/kho_du_lieu.db)
  - data/kho_video/kho_video.jsonl  -> bang video_dang
Va xuat data/tim_link_99/kenh_dat_gon.jsonl (< 1,5 MB) de kho_chung dong bo M1 <-> M2.

    py -X utf8 scripts/kho_du_lieu.py dong-bo     # dong bo ca kenh + video + xuat gon
    py -X utf8 scripts/kho_du_lieu.py kiem        # doi chieu so luong SQLite vs JSONL goc
"""
from __future__ import annotations

import collections
import json
import os
import sqlite3
import sys

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

DB_PATH = os.path.join(DA, "data", "kho_du_lieu.db")
TEP_KENH = os.path.join(DA, "data", "tim_link_99", "danh_gia.jsonl")
TEP_KENH_GON = os.path.join(DA, "data", "tim_link_99", "kenh_dat_gon.jsonl")
TEP_VIDEO = os.path.join(DA, "data", "kho_video", "kho_video.jsonl")


def _ket_noi() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=15000")
    con.execute("CREATE TABLE IF NOT EXISTS meta (khoa TEXT PRIMARY KEY, gia_tri TEXT)")
    con.execute("""CREATE TABLE IF NOT EXISTS kenh_yt (
        cid TEXT PRIMARY KEY, handle TEXT, ten TEXT, sub INTEGER, quoc_gia TEXT,
        dat INTEGER, so_shorts_mau INTEGER, trung_vi_chung INTEGER, chia_phan INTEGER,
        key_tim TEXT, json_raw TEXT)""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_kenh_dat ON kenh_yt(dat, trung_vi_chung DESC)")
    con.execute("""CREATE TABLE IF NOT EXISTS video_dang (
        pid INTEGER, aweme TEXT, ngay TEXT, kenh TEXT, chu_de TEXT, json_raw TEXT,
        PRIMARY KEY(pid, aweme))""")
    con.execute("CREATE INDEX IF NOT EXISTS idx_video_pid_ngay ON video_dang(pid, ngay)")
    return con


def _doc_meta(con: sqlite3.Connection, khoa: str) -> dict:
    r = con.execute("SELECT gia_tri FROM meta WHERE khoa=?", (khoa,)).fetchone()
    if not r: return {}
    try: return json.loads(r[0])
    except ValueError: return {}


def _ghi_meta(con: sqlite3.Connection, khoa: str, gt: dict) -> None:
    con.execute("INSERT OR REPLACE INTO meta(khoa, gia_tri) VALUES (?, ?)", (khoa, json.dumps(gt)))


BAN_VIDEO = 2   # 23/12: doi so nay thi bang video_dang tu nap lai tu dau


def _dong_bo_file(con: sqlite3.Connection, khoa: str, path: str, xu_ly_batch, ghi_lai: str = "") -> int:
    """Tep chi NOI THEM: doc tiep tu offset cu. ghi_lai = ten bang: tep bi GHI LAI TOAN BO moi luot → tep doi thi xoa bang, nap lai het.
    23/12: kho_video.jsonl bi doc kieu noi them tu 16/12 → view moi bai dung o lan do dau, view_48h trong, thi nghiem '0 bai du 48 gio'."""
    if not os.path.exists(path):
        return 0
    st = os.stat(path)
    cu = _doc_meta(con, khoa)
    ban = BAN_VIDEO if ghi_lai else None
    if cu.get("mtime") == st.st_mtime and cu.get("size") == st.st_size and cu.get("ban") == ban:
        return 0
    offset = int(cu.get("offset") or 0)
    if st.st_size < offset or cu.get("size", 0) > st.st_size:
        offset = 0
    if ghi_lai:
        offset = 0
        con.execute(f"DELETE FROM {ghi_lai}")   # cung 1 giao dich voi phan nap: nguoi doc khac van thay ban cu toi luc commit
    dem = 0
    batch = []
    with open(path, "rb") as f:
        f.seek(offset)
        while True:
            line = f.readline()
            if not line: break
            s = line.decode("utf-8", "replace").strip()
            if not s: continue
            try: d = json.loads(s)
            except ValueError: continue
            batch.append(d)
            if len(batch) >= 1000:
                xu_ly_batch(con, batch)
                dem += len(batch)
                batch.clear()
        new_offset = f.tell()
    if batch:
        xu_ly_batch(con, batch)
        dem += len(batch)
    _ghi_meta(con, khoa, {"mtime": st.st_mtime, "size": st.st_size, "offset": new_offset, "ban": ban})
    con.commit()
    return dem


def _nap_kenh(con: sqlite3.Connection, batch: list[dict]) -> None:
    cuoi = {}
    for k in batch:
        cid = k.get("cid")
        if cid: cuoi[cid] = k
    upserts, deletes = [], []
    for cid, k in cuoi.items():
        if k.get("dat"):
            upserts.append((
                cid, k.get("handle") or "", k.get("ten") or "",
                int(k.get("sub") or 0), k.get("quoc_gia") or "",
                1, int(k.get("so_shorts_mau") or 0),
                int(k.get("trung_vi_chung") or 0), 1 if k.get("chia_phan") else 0,
                k.get("key") or "", json.dumps(k, ensure_ascii=False),
            ))
        else:
            deletes.append((cid,))
    if deletes:
        con.executemany("DELETE FROM kenh_yt WHERE cid=?", deletes)
    if upserts:
        con.executemany(
            "INSERT OR REPLACE INTO kenh_yt(cid, handle, ten, sub, quoc_gia, dat, so_shorts_mau, trung_vi_chung, chia_phan, key_tim, json_raw) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)", upserts
        )


def _nap_video(con: sqlite3.Connection, batch: list[dict]) -> None:
    rows = []
    for r in batch:
        pid = r.get("pid")
        aw = str(r.get("aweme") or "")
        if pid is None or not aw: continue
        rows.append((int(pid), aw, r.get("ngay") or "", r.get("kenh") or "", r.get("chu_de") or "", json.dumps(r, ensure_ascii=False)))
    con.executemany(
        "INSERT OR REPLACE INTO video_dang(pid, aweme, ngay, kenh, chu_de, json_raw) VALUES (?,?,?,?,?,?)",
        rows,
    )


def dong_bo_kenh() -> int:
    con = _ket_noi()
    try: return _dong_bo_file(con, "kenh_99", TEP_KENH, _nap_kenh)
    finally: con.close()


def dong_bo_video() -> int:
    con = _ket_noi()
    try: return _dong_bo_file(con, "kho_video", TEP_VIDEO, _nap_video, "video_dang")
    finally: con.close()


def doc_kenh_dat(ca_cum: bool = True) -> list[dict]:
    """Tra danh sach kenh dat=True tu SQLite (dong bo incremental truoc khi doc).
    18/12 nguoi dung "dung chung kho kenh, lam nhu nhau": ca_cum=True → cong them kenh may khac tim (kenh_dat_gon.jsonl,
    kho_chung gop ve). Truoc do M2 chi doc danh_gia.jsonl cua chinh no (ngung tim tu 16/12) → kho 608 kenh, M1 1052.
    Chong trung kenh dang dung giua cac may van do kho_kenh.kenh_trong_app() (/api/kenh) lo."""
    con = _ket_noi()
    try:
        _dong_bo_file(con, "kenh_99", TEP_KENH, _nap_kenh)
        rows = con.execute("SELECT json_raw FROM kenh_yt WHERE dat=1 ORDER BY trung_vi_chung DESC").fetchall()
        ds = [json.loads(r[0]) for r in rows]
        if ca_cum: ds += _kenh_may_khac({k.get("cid") for k in ds}, con)
        return ds
    finally:
        con.close()


def _kenh_may_khac(da_co: set, con: sqlite3.Connection) -> list[dict]:
    """Kenh dat trong kenh_dat_gon.jsonl ma may nay chua co. Kenh may nay da danh gia TRUOT (dat=0) thi khong lay."""
    if not os.path.exists(TEP_KENH_GON): return []
    truot = {r[0] for r in con.execute("SELECT cid FROM kenh_yt WHERE dat=0")}
    ra = {}
    with open(TEP_KENH_GON, encoding="utf-8") as f:
        for dong in f:
            try: k = json.loads(dong)
            except ValueError: continue
            cid = k.get("cid")
            if not cid or cid in da_co or cid in truot or k.get("dat") is False: continue
            ra[cid] = {**k, "dat": True, "nguon_may_khac": True}   # trung cid → giu dong sau (moi hon)
    return sorted(ra.values(), key=lambda k: -(k.get("trung_vi_chung") or 0))


def doc_kho_video() -> dict[int, list[dict]]:
    """Tra {pid: [bai]} tu SQLite (dong bo incremental truoc khi doc)."""
    con = _ket_noi()
    try:
        _dong_bo_file(con, "kho_video", TEP_VIDEO, _nap_video, "video_dang")
        theo = collections.defaultdict(list)
        for (raw,) in con.execute("SELECT json_raw FROM video_dang"):
            r = json.loads(raw)
            theo[r["pid"]].append(r)
        return theo
    finally:
        con.close()


def _cid_con_dung() -> set:
    try:
        import kho_kenh
        return {k["cid"] for k in kho_kenh.da_duyet(gac=False)}
    except Exception as loi: print("  [kho_du_lieu] chưa biết kênh nào còn dùng được:", repr(loi)[:120]); return set()


def xuat_kenh_dat_gon(toi_da: int = 2500) -> int:
    """Xuat ban gon kenh dat (< 1,8 MB) ra kenh_dat_gon.jsonl de kho_chung dong bo M1 <-> M2.
    Uu tien kenh ngach vua (<500k sub, de khoi toan MrBeast chiem cho) va rai deu theo tu khoa/nhom."""
    ds = doc_kenh_dat(ca_cum=False)   # chi kenh may nay tim (khong xuat lai kenh may khac → tep khong phinh)
    # Chia 2 tang: <500k sub (uu tien tich xanh/ngach vua) truoc, >=500k sub sau; rai vong theo key_tim
    vua = [k for k in ds if 0 <= (k.get("sub") or 0) < 500_000]
    lon = [k for k in ds if (k.get("sub") or 0) >= 500_000]
    nhom = collections.defaultdict(list)
    for k in vua:
        nhom[(k.get("key") or "?")[:20]].append(k)
    # 28/12: kenh CON GAN DUOC di truoc. Truoc do chi rai theo tu khoa toi 2.500/9.382 kenh → M2 khong thay 375 kenh con dung duoc cua M1
    con_dung = _cid_con_dung()
    chon, keys = [k for k in ds if k.get("cid") in con_dung][:toi_da], list(nhom)
    for ky in keys: nhom[ky] = [k for k in nhom[ky] if k.get("cid") not in con_dung]
    lon = [k for k in lon if k.get("cid") not in con_dung]
    while len(chon) < toi_da and keys:
        con_keys = []
        for ky in keys:
            if nhom[ky]:
                chon.append(nhom[ky].pop(0))
                if nhom[ky]: con_keys.append(ky)
                if len(chon) >= toi_da: break
        keys = con_keys
    if len(chon) < toi_da:
        chon.extend(lon[: toi_da - len(chon)])
    os.makedirs(os.path.dirname(TEP_KENH_GON), exist_ok=True)
    tam = TEP_KENH_GON + ".tmp"
    giu_khoa = ("cid", "handle", "ten", "sub", "quoc_gia", "dat", "so_shorts_mau", "trung_vi_chung", "chia_phan", "key", "en", "hindi", "links", "nguon")
    n, tong_bytes = 0, 0
    with open(tam, "w", encoding="utf-8") as f:
        for k in chon:
            gon = {kk: k.get(kk) for kk in giu_khoa if kk in k}
            gon["mau"] = (k.get("mau") or [])[:4]
            dong = json.dumps(gon, ensure_ascii=False) + "\n"
            b_len = len(dong.encode("utf-8"))
            if tong_bytes + b_len > 1_750_000 and n >= 1000:
                break
            f.write(dong)
            n += 1
            tong_bytes += b_len
        # 18/12: giu kenh MAY KHAC da gop ve (cid may nay chua tung danh gia) — truoc day xuat lai la xoa mat, 30 phut sau moi gop lai
        for dong in _dong_may_khac():
            f.write(dong)
    os.replace(tam, TEP_KENH_GON)
    return n


def _dong_may_khac() -> list[str]:
    """Dong trong kenh_dat_gon.jsonl hien tai ma cid khong co trong SQLite may nay (kenh may khac tim), moi cid 1 dong."""
    if not os.path.exists(TEP_KENH_GON): return []
    con = _ket_noi()
    try: cua_toi = {r[0] for r in con.execute("SELECT cid FROM kenh_yt")}
    finally: con.close()
    ra = {}
    with open(TEP_KENH_GON, encoding="utf-8") as f:
        for dong in f:
            try: cid = json.loads(dong).get("cid")
            except ValueError: continue
            if cid and cid not in cua_toi: ra[cid] = dong if dong.endswith("\n") else dong + "\n"
    return list(ra.values())


def don() -> None:
    """Xoa cac kenh dat=0 thua trong SQLite + VACUUM de giam kich thuoc DB (~160 MB -> ~8 MB)."""
    truoc = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    con = _ket_noi()
    try:
        _dong_bo_file(con, "kenh_99", TEP_KENH, _nap_kenh)
        _dong_bo_file(con, "kho_video", TEP_VIDEO, _nap_video, "video_dang")
        xoa = con.execute("DELETE FROM kenh_yt WHERE dat=0").rowcount
        con.commit()
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        con.execute("VACUUM")
    finally:
        con.close()
    n_gon = xuat_kenh_dat_gon()
    sau = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    print(f"Da don {xoa} dong dat=0 | DB: {truoc / 1048576:.2f} MB -> {sau / 1048576:.2f} MB | Xuat gon: {n_gon}")


def kiem() -> None:
    import time
    t0 = time.time()
    kv_sql = doc_kho_video()
    t1 = time.time()
    kd_sql = doc_kenh_dat()
    t2 = time.time()
    # doi chieu voi JSONL goc
    kv_raw = {}
    if os.path.exists(TEP_VIDEO):
        with open(TEP_VIDEO, encoding="utf-8") as f:
            for l in f:
                try: r = json.loads(l)
                except ValueError: continue
                kv_raw[(r.get("pid"), r.get("aweme"))] = r
    kd_raw = {}
    if os.path.exists(TEP_KENH):
        with open(TEP_KENH, encoding="utf-8") as f:
            for l in f:
                try: r = json.loads(l)
                except ValueError: continue
                if r.get("cid"): kd_raw[r["cid"]] = r
    kd_raw_dat = {cid: k for cid, k in kd_raw.items() if k.get("dat")}
    n_vid_sql = sum(len(v) for v in kv_sql.values())
    print(f"Video: SQLite={n_vid_sql} vs JSONL={len(kv_raw)} ({t1 - t0:.2f}s)")
    lech = sum(kv_raw.get((p, r.get("aweme"))) != r for p, v in kv_sql.items() for r in v)   # 23/12: dem so luong khong du, phai so noi dung
    print(f"Bai khac noi dung so voi JSONL: {lech}")
    print(f"Kenh dat: SQLite={len(kd_sql)} vs JSONL={len(kd_raw_dat)} ({t2 - t1:.2f}s)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["dong-bo"]:
        print("Video moi:", dong_bo_video(), "| Kenh moi:", dong_bo_kenh(), "| Xuat gon:", xuat_kenh_dat_gon())
    elif a[:1] == ["don"]:
        don()
    else:
        kiem()
