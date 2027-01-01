# -*- coding: utf-8 -*-
"""CANH RIENG NICK BETA (29/12/2026, nguoi dung: "nick beta phai duoc cham soc, theo doi rieng" + "tu ban quyet dinh, lam di").
Cac may canh chung (0 view, nick chet, soi Studio...) deu BO QUA folder beta → truoc 29/12 khong ai bao khi bai bi go / bi loai tinh tien (#162 bi chan dang moi biet).
CHI DOC: khong doi lich, kenh, hang cho, khong xoa gi. 0 luot AI.
Xem: tien, bai bi loai "khong nguyen goc", bai bien mat / Only me, bai khong len de xuat, view tut, loi dang, TikTok chan dang,
     bai TikTok coi la TRUNG video cu hon (groupId khac awemeId) + rui ro tung KENH NGUON (29/12),
     hang cho: tieu de cam, video nick khac da dang, tep trung hinh nhau (de KHONG dang trung, khong phai de sua cho khac di).

    py -X utf8 scripts/canh_beta.py quet [--chi 162,490] [--khong-the]   # soi, ghi so, viec gap thi len Can quyet
    py -X utf8 scripts/canh_beta.py                                      # in lan soi gan nhat
"""
import datetime as dt, json, os, re, sqlite3, statistics as stt, subprocess, sys, time
from urllib.parse import unquote
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
KHO = os.path.join(DA, "data", "canh_beta"); MOI, SO, HINH = (os.path.join(KHO, x) for x in ("moi_nhat.json", "bai.json", "hinh.json"))
NGAY = 86400
GAP = ("chan", "mat")   # loai viec len Can quyet


def doc(p, md):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return md


def ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); tam = f"{p}.{os.getpid()}.tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(tam, p)


def goi(ten, ts):
    from mcp import call
    r = call(ten, ts)["result"]
    if r.get("isError"): raise RuntimeError(r["content"][0]["text"][:160])
    return json.loads(r["content"][0]["text"])


def doc_bai(p, n=30):
    """29/12: co luot tra moi bai 0 xem 0 tim (so hong, #59) → doc lai; van 0 thi coi la CHUA DOC DUOC, khong ket luan nick chet."""
    for lan in range(3):
        try: b = goi("check_post", {"profile": p, "count": n})["result"]["awemeList"]
        except RuntimeError:   # may chu kiem tra cua app hay ban it phut
            if lan == 2: raise
            time.sleep(45); continue
        if b and (len(b) < 5 or any(x["play"] or x["like"] for x in b)): return b
        time.sleep(4)
    return None


def mat_bai(cu: dict, bai: list, nay: float) -> list:
    """Bai lan truoc cong khai, nay khong thay (chi xet bai moi hon bai cu nhat dang doc duoc) hoac thanh Only me."""
    if not bai: return []
    co = {b["awemeId"]: b for b in bai}; moc = min(b["createTime"] for b in bai if not b.get("isTop")) if any(not b.get("isTop") for b in bai) else nay
    return [i for i, x in cu.items() if not x.get("mat") and x["luc"] > moc and (i not in co or co[i].get("isPrivate") or co[i].get("isDelete"))]


def view_tut(bai: list, nay: float):
    """(view thuong 1-4 ngay, 4-10 ngay) — bo bai duoi 1 ngay vi chua du gio."""
    a = [b["play"] for b in bai if NGAY < nay - b["createTime"] <= 4 * NGAY]; c = [b["play"] for b in bai if 4 * NGAY < nay - b["createTime"] <= 10 * NGAY]
    return (int(stt.median(a)) if len(a) >= 3 else None), (int(stt.median(c)) if len(c) >= 3 else None)


def so_vn(n): return f"{n:,}".replace(",", ".")


def chuan(t): return re.sub(r"[^a-z0-9]+", " ", re.sub(r"#\w+", "", str(t or "").lower())).strip()


def loi_dang(ls: list) -> list:
    """ls: [(luc, ket qua, loi, tieu de)] cu → moi trong 48 gio. Loi roi dang lai duoc thi khong tinh."""
    y = []
    if ls and ls[-1][1] == "failed" and "code 21" in ls[-1][2]: y.append(("chan", "TikTok đang chặn đăng vì vi phạm luật cộng đồng"))
    xong = {chuan(x[3]) for x in ls if x[1] == "success"}
    hong = [x for x in ls if x[1] == "failed" and chuan(x[3]) not in xong and "code 21" not in x[2]]
    if len(hong) >= 2: y.append(("loi", f"{len(hong)} bài trong 48 giờ chưa đăng được" + (", do không tải được video" if sum("tải video" in x[2] for x in hong) * 2 >= len(hong) else "")))
    return y


# ---- bai trung + rui ro kenh nguon (29/12). groupId khac awemeId = TikTok xep bai vao nhom cua video da co truoc tren TikTok.
# Do 29/12 tren 735 bai: 5 bai dau khong trung → ve sau trung 11/257; tu 2 bai trung → 65/161. Bai dai trung bi loai tinh tien 12/15, khong trung 1/21.
def la_trung(b) -> bool: return str(b.get("groupId") or b["awemeId"]) != str(b["awemeId"])


def muc_kenh(bai: int, trung: int) -> str:
    if bai < 5: return "cao" if trung >= 2 else "chua"
    return "cao" if trung >= .3 * bai else "vua" if trung >= .1 * bai else "thap"


def ten_kenh(u) -> str:
    m = re.search(r"@[^/?\s]+", unquote(str(u or ""))); return m.group(0) if m else ""


def kenh_cua(p) -> dict:
    """{aweme: @kenh nguon} tu kho du lieu. Bai moi dang chua vao kho thi chua co, lan soi sau dien tiep."""
    f = os.path.join(DA, "data", "kho_du_lieu.db")
    if not os.path.exists(f): return {}
    k = sqlite3.connect(f"file:{f}?mode=ro", uri=True, timeout=15)
    try: return {str(a): ten_kenh(x) for a, x in k.execute("select aweme,kenh from video_dang where pid=?", (p,)) if ten_kenh(x)}
    except sqlite3.Error as e: print("  kho du lieu:", str(e)[:80]); return {}
    finally: k.close()


def bang_kenh(so: dict, ds) -> list:
    """Moi (nick, kenh nguon): so bai, bai trung, bai dai, bai dai trung. Kenh rui ro cao len truoc."""
    g = {}
    for p in ds:
        for v in so.get(str(p), {}).values():
            if not v.get("kenh") or "trung" not in v: continue
            x = g.setdefault((p, v["kenh"].lower()), {"pid": p, "kenh": v["kenh"], "bai": 0, "trung": 0, "dai": 0, "dai_trung": 0})
            d = v.get("giay", 0) >= 60; x["bai"] += 1; x["trung"] += v["trung"]; x["dai"] += d; x["dai_trung"] += d and v["trung"]
    for x in g.values(): x["muc"] = muc_kenh(x["bai"], x["trung"])
    return sorted(g.values(), key=lambda x: (("cao", "vua", "chua", "thap").index(x["muc"]), -x["trung"] / x["bai"], -x["bai"]))


def danh_dau_kenh(kenh: list, ra: list, url: dict) -> None:
    """Chi nhac kenh DANG dung. Nick dang tep lam san (nguon local: beta_dai, tai_san) van ghi kenh nguon trong youtube_url."""
    nick = {x["pid"]: x for x in ra}
    for z in kenh:
        if z["kenh"].lower() != ten_kenh(url.get(z["pid"])).lower(): continue
        z["dang"] = True
        if z["muc"] == "cao" and z["pid"] in nick: nick[z["pid"]]["y"].append(("kenh", f"Kênh nguồn {z['kenh']} hay trùng: {z['trung']} trong {z['bai']} bài"))


# ---- 30/12: "con bao nhieu nick dang noi dung duoi 1 phut" (nguoi dung hoi 3 lan ngay 29/12, web chua co cho xem).
# Tra loi theo viec DANG lam, khong theo 7 ngay qua: nick vua doi kenh thi bai cu van ngan.
def kieu_dai(bat: bool, bai_dai: bool, giay: list) -> str:
    """tat | dai | ngan | chua. bai_dai = nick do beta_dai.py nap (moi bai tu 72 giay). Nick khac: 1 trong 3 bai moi nhat duoi 60 giay la van dang bai ngan."""
    if not bat: return "tat"
    if bai_dai: return "dai"
    return "chua" if not giay else "ngan" if min(giay) < 60 else "dai"


def do_dai(c, ds, so: dict, ghep: dict) -> list:
    """[{pid, kieu, kenh, giay: 3 bai moi nhat, cho: so bai cho, cho_giay: bai cho ngan nhat | None neu co bai chua ro do dai}]. ghep = so.json cua beta_dai."""
    ra = []
    for p in sorted(ds):
        r = c.execute("select s.enabled, s.video_source, s.youtube_url, s.folder_path from profiles p left join profile_schedules s on s.profile_id=p.id where p.id=?", (p,)).fetchone()
        if not r: continue
        bai_dai = r[1] == "local" and "/beta_dai/" in str(r[3] or "").replace("\\", "/")
        giay = [v["giay"] for v in sorted(so.get(str(p), {}).values(), key=lambda v: -v["luc"]) if v.get("giay")][:3]
        cho = [os.path.basename(str(x or "").replace("\\", "/")) for x, in c.execute("select local_path from channel_videos where profile_id=? and status='pending' and source=?", (p, r[1]))]
        biet = {b["tep"]: b["giay"] for b in (ghep.get(str(p)) or {}).get("bai", [])}; g = [biet.get(t) for t in cho]
        ra.append({"pid": p, "kieu": kieu_dai(bool(r[0]), bai_dai, giay), "kenh": ten_kenh(r[2]), "giay": giay, "cho": len(cho), "cho_giay": int(min(g)) if g and all(g) else None})
    return ra


def dai_nay() -> list:
    """Do dai bai dang dang cua moi nick beta may nay. Chi doc so + DB."""
    import nick_buff
    from contextlib import closing
    ds = nick_buff.ds()
    if not ds: return []
    import db_app
    with closing(db_app.ket_noi()) as c: return do_dai(c, ds, doc(SO, {}), doc(os.path.join(DA, "data", "beta_dai", "so.json"), {}))


def tom() -> dict | None:
    """1 dong cho trang Hom nay + chu o nhom Nick buff. luc / do = lan soi gan nhat, None neu chua soi."""
    dai = dai_nay()
    if not dai: return None
    d = doc(MOI, {}); k = [x["kieu"] for x in dai]
    try: import video_tu_lam; xem = video_tu_lam.so_chua_dang()   # 01/01: video tu lam dung xong, nguoi dung chua xem / chua gat
    except Exception: xem = None
    try: kq = video_tu_lam.ket_qua_gon()
    except Exception: kq = None
    return {"nick": len(dai), "xem": xem, "kq": kq, **{a: k.count(a) for a in ("ngan", "dai", "tat", "chua")}, "luc": d.get("luc"), "do": sum(x["muc"] == "do" for x in d["nick"]) if d.get("nick") else None,
            "kieu": {str(x["pid"]): x["kieu"] for x in dai}}


# ---- dau hinh: 8 khung/tep, moi khung 64 bit. Chi de thay 2 tep la CUNG mot video.
def dau_hinh(tep, giay):
    import numpy as np, tai_truoc as tt
    ra = []
    for i in range(8):
        r = subprocess.run([os.path.join(tt.FF, "ffmpeg.exe"), "-v", "error", "-ss", f"{giay * (i + .5) / 8:.2f}", "-i", tep, "-frames:v", "1", "-vf", "scale=9:8,format=gray", "-f", "rawvideo", "-"],
                           capture_output=True, timeout=60, creationflags=0x08000000)
        if len(r.stdout) != 72: ra.append(None); continue
        a = np.frombuffer(r.stdout, np.uint8).reshape(8, 9).astype(int)
        ra.append(f"{int(''.join('1' if x else '0' for x in (a[:, 1:] > a[:, :-1]).ravel()), 2):016x}" if a.std() > 12 else None)   # khung gan den / tron: khong du net de so
    return ra


def giong(a, b) -> bool:
    d = [bin(int(x, 16) ^ int(y, 16)).count("1") for x, y in zip(a, b) if x and y]
    return len(d) >= 5 and sum(x <= 8 for x in d) >= .75 * len(d)


def hang_cho(c, ds) -> dict:
    """{pid: [(loai, chu)]} van de trong hang cho. Chi bao, khong go."""
    import loc_noi_dung, beta_dai as bd
    ra = {p: [] for p in ds}; o = ",".join(map(str, ds)); H = doc(HINH, {})
    q = c.execute(f"select v.profile_id,v.video_id,v.title,v.source,v.local_path from channel_videos v join profile_schedules s on s.profile_id=v.profile_id where v.status='pending' and s.enabled=1 and v.source=s.video_source and v.profile_id in ({o})").fetchall()
    da = {}
    for p, v in c.execute("select distinct profile_id,video_id from channel_videos where status='posted' and source='youtube' and video_id<>''"): da.setdefault(v, set()).add(p)
    for p in ds:
        r = [x for x in q if x[0] == p]
        cam = [x[2] for x in r if loc_noi_dung.cam_dang(x[2])]; tr = [x for x in r if x[3] == "youtube" and da.get(x[1], set()) - {p}]
        if cam: ra[p].append(("cam", f"{len(cam)} bài chờ nhắc Đức Quốc xã, dễ bị gỡ: {cam[0][:50]}"))
        if tr: ra[p].append(("trung", f"{len(tr)} bài chờ đã có nick khác ở máy này đăng"))
    tep = {}
    for p, _, ten, src, d in q:
        if src != "local" or not os.path.exists(d): continue
        k = f"{d}|{os.path.getsize(d)}"
        if k not in H:
            try: H[k] = {"p": p, "ten": os.path.basename(d), "h": dau_hinh(d, bd.giay(d)[0])}
            except Exception as e: print("  dau hinh hong", os.path.basename(d)[:40], type(e).__name__); continue
        tep[k] = p
    for k, p in tep.items():
        g = next((x for kk, x in H.items() if kk != k and kk.split("|")[0] != k.split("|")[0] and giong(H[k]["h"], x["h"])), None)
        if g: ra[p].append(("trung", f"Bài chờ \"{H[k]['ten'][:40]}\" trùng hình với bài của #{g['p']}"))
    ghi(HINH, dict(list(H.items())[-4000:]))
    return ra


def soi_nick(p, c, so, nay, hc):
    y = list(hc); x = {"pid": p, "thieu": []}
    ten, bat = c.execute("select p.name, coalesce(s.enabled,0) from profiles p left join profile_schedules s on s.profile_id=p.id where p.id=?", (p,)).fetchone()
    x.update(ten=ten, bat=bool(bat))
    tu = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%S")
    y += loi_dang(c.execute("select posted_at,result,coalesce(error,''),title from post_history where profile_id=? and posted_at>=? order by posted_at", (p, tu)).fetchall())
    cu = so.setdefault(str(p), {})
    try: bai = doc_bai(p)
    except Exception as e: bai = None; print(f"  #{p} bai: {str(e)[:120]}")
    if bai:
        m = mat_bai(cu, bai, nay)
        if m:   # doc lai 1 lan nua moi ket luan
            time.sleep(5); b2 = doc_bai(p); m = [i for i in m if b2 and i in mat_bai(cu, b2, nay)]
        for i in m: cu[i]["mat"] = dt.date.today().isoformat()
        x["mat_moi"] = len(m)
        for b in bai:
            if not b.get("isPrivate") and not b.get("isDelete"): cu[b["awemeId"]] = {"luc": b["createTime"], "view": b["play"], "ten": b["desc"][:60], "trung": la_trung(b), "giay": round(b["duration"] / 1000)}
        for i, k in kenh_cua(p).items():
            if i in cu: cu[i]["kenh"] = k
        x["trung"] = sum(la_trung(b) for b in bai); x["doc"] = len(bai)
        moi_mat = [v for v in cu.values() if v.get("mat") and (dt.date.today() - dt.date.fromisoformat(v["mat"])).days <= 3]
        if moi_mat: y.append(("mat", f"{len(moi_mat)} bài không còn công khai: {moi_mat[0]['ten'][:50]}"))
        bop = [b for b in bai if b.get("shadow") == "yes" and nay - b["createTime"] <= 10 * NGAY]
        if bop: y.append(("bop", f"{len(bop)} bài 10 ngày qua không lên đề xuất"))
        a, b = view_tut(bai, nay); x.update(view=a, truoc=b, bai7=sum(nay - v["createTime"] <= 7 * NGAY for v in bai), dai7=sum(nay - v["createTime"] <= 7 * NGAY and v["duration"] >= 60000 for v in bai))
        if a is not None and b and b >= 500 and a < .4 * b: y.append(("tut", f"Bài thường còn {so_vn(a)} xem, đợt trước {so_vn(b)}"))
        so[str(p)] = {i: v for i, v in cu.items() if nay - v["luc"] < 45 * NGAY}
    else: x["thieu"].append("view")
    if not x["bat"]: x["ghi"] = "Lịch đang tắt"
    x["y"] = y; return x


def doc_tien(x) -> bool:
    """Tien + bai bi loai. Hai lenh nay di qua proxy Nord cua nick → theo luat 407 chung (tool_profile/dieu_phoi). True = doc duoc."""
    from tool_profile import dieu_phoi as dp
    p = x["pid"]; dp.cho_het_nghi("canh beta doc tien", profile=p)
    try:
        it = goi("video_revenue", {"profile": p, "monthsAgo": 0})["items"]; time.sleep(3)
        r = goi("check_account", {"profiles": [p], "checks": ["money"]})["results"][0]["money"]
        if not r.get("ok"): raise RuntimeError(f"tien: {str(r)[:120]}")
    except Exception as e:
        print(f"  #{p} doc tien hong: {str(e)[:120]}", flush=True)
        if dp.la_loi_407(str(e)) or "proxy authorization" in str(e).lower(): dp.bao_407(profile=p)
        return False
    loai = [i for i in it if any(re.search(r"original", y, re.I) for y in i.get("reasons") or [])]
    x.update(tinh=len(it), loai=len(loai), xem_tien=sum(i["quvv"] for i in it), tien=float(re.sub(r"[^\d.]", "", r["dash"]) or 0))
    if loai: x["y"].append(("goc", f"{len(loai)} trong {len(it)} bài dài bị loại tính tiền vì không nguyên gốc"))
    return True


def cham(x):
    k = {a for a, _ in x["y"]}
    x["muc"] = "do" if k & {"chan", "mat", "cam"} or x.get("loai", 0) >= 3 else "vang" if x["y"] or "view" in x["thieu"] else "xanh"


def quet(chi=None, the=True):
    import db_app, nick_buff
    c = db_app.ket_noi(); ds = sorted(p for p in nick_buff.ds() if not chi or p in chi)
    if not ds: print("may nay khong co nick beta"); return
    so = doc(SO, {}); cu = {x["pid"]: x for x in doc(MOI, {}).get("nick", [])}; hc = hang_cho(c, ds); ra = []
    for p in ds:
        x = soi_nick(p, c, so, time.time(), hc[p]); ra.append(x)
    ghi(SO, so); lai = []; kenh = bang_kenh(so, sorted(nick_buff.ds()))
    danh_dau_kenh(kenh, ra, dict(c.execute("select profile_id,youtube_url from profile_schedules where enabled=1")))
    for x in ra:   # doc cham: doc don 25 nick lien thi Nord bao 407 (29/12)
        if not doc_tien(x): lai.append(x)
        time.sleep(6)
    for x in lai:
        if not doc_tien(x): x["thieu"].append("tiền")
    for x in ra:
        cham(x); p = x["pid"]
        print(f"#{p} {x['muc']:4} view {x.get('view')}/{x.get('truoc')} dai {x.get('dai7')}/{x.get('bai7')} loai {x.get('loai')}/{x.get('tinh')} tien {x.get('tien')} | {'; '.join(t for _, t in x['y'])} {x['thieu'] or ''}", flush=True)
    if chi: ra = sorted([v for p, v in cu.items() if p not in chi] + ra, key=lambda x: x["pid"])
    luc = f"{dt.datetime.now():%Y-%m-%d %H:%M}"; d = {"luc": luc, "nick": ra, "kenh": kenh}; ghi(MOI, d)
    with open(os.path.join(KHO, "lich_su.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n")
    # chi bao Can quyet khi viec gap MOI xuat hien, khong lap lai moi ngay
    for x in ra:
        gap = [t for a, t in x["y"] if a in GAP]; moi_chan = "chan" in {a for a, _ in x["y"]} - {a for a, _ in cu.get(x["pid"], {}).get("y", [])}
        if the and cu and x["pid"] in ds and x["bat"] and (moi_chan or x.get("mat_moi")):
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", f"beta_canh_{x['pid']}", f"Nick beta #{x['pid']}: {'; '.join(gap)}", "Đề xuất: tạm tắt lịch nick này, đọc lý do trong Studio rồi mới đăng tiếp"], cwd=DA, timeout=1300, creationflags=0x08000000)
    print(luc, {m: sum(x["muc"] == m for x in ra) for m in ("do", "vang", "xanh")}, "tien", round(sum(x.get("tien") or 0 for x in ra), 2))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    a = sys.argv[1:]
    if "quet" in a: quet({int(x) for x in a[a.index("--chi") + 1].split(",")} if "--chi" in a else None, "--khong-the" not in a)
    else:
        d = doc(MOI, {}); print(d.get("luc"))
        for x in d.get("nick", []): print(x["pid"], x["muc"], [t for _, t in x["y"]], x["thieu"] or "")
