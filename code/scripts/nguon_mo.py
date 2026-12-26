"""NGUON MO (26/12, nguoi dung "1 thoai mai di"): thu dang video cong cong (public domain, quan doi My phat hanh, lay tu Wikimedia Commons)
bang TEP CO SAN cho it nick quan su / may bay, thay vi de app tai YouTube (dang bi chan). Khong doi kenh / gio / so bai. 0 luot AI.

data/nguon_mo/clip.json: {ma: {tieu_de, url, giay_phep, tac_gia, tep}} — CHI clip da xem mat moi duoc ghi vao day.
Nick + nhom so sanh: data/thi_nghiem_nguon_mo_2612.json (web tu hien). 'mo_dau' = vai nick chay truoc; >=2 bai tot moi mo ca nhom.
Het clip → tu ve YouTube nhu cu (hang cho YouTube van nguyen). tai_san.py goi lam() moi luot 25 phut.

    py -X utf8 scripts/nguon_mo.py [--that]          # chia clip, nap vao app, tra ve YouTube khi het
    py -X utf8 scripts/nguon_mo.py bao               # ket qua
    py -X utf8 scripts/nguon_mo.py tra-lai --that    # dung thu: khong nap them, dang not clip da nap roi ve YouTube
"""
import datetime as dt, json, os, shutil, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tai_truoc as tt
from tai_truoc import doc, ghi, hoi
TEP = os.path.join(DA, "data", "thi_nghiem_nguon_mo_2612.json")
KHO = os.path.join(DA, "data", "nguon_mo"); CLIP = os.path.join(KHO, "clip.json")
NGAY_TRU = 2


def muc_nick(p): return os.path.join(KHO, "nick", str(p))


def tep_nick(p):
    m = muc_nick(p)
    return [os.path.join(m, f) for f in os.listdir(m) if f.endswith(".mp4")] if os.path.isdir(m) else []


def chua_nap(p):
    """Khong dung tt.chua_nap: ham do tro vao thu muc cua viec khac."""
    co = {os.path.normcase(r[0] or "") for r in hoi("select local_path from channel_videos where profile_id=? and source='local'", (p,))}
    return [f for f in tep_nick(p) if os.path.normcase(f) not in co]


def dem_bai(ds, tu):
    m = ",".join(str(int(p)) for p in ds)
    ok = hoi(f"select count(*) from channel_videos where source='local' and status='posted' and profile_id in ({m}) and posted_at>=?", (tt.utc(tu),))[0][0]
    hong = hoi(f"select count(*) from post_history where result='failed' and (coalesce(video_id,'')='' or video_id like 'local_%') and profile_id in ({m}) and posted_at>=?", (tt.utc(tu),))[0][0]
    return ok, hong


def chia(tn, T, that):
    """Moi clip chi cho 1 nick. Nick co 'uu_tien' (may bay) lay clip cung loai truoc."""
    clip = doc(CLIP, {}); con = [k for k, x in clip.items() if not x.get("nick")]
    while con:
        thieu = [x for x in T if len(tt.ton(x["pid"])) + len(chua_nap(x["pid"])) + x.get("_them", 0) < x["slot"] * NGAY_TRU]
        if not thieu: break
        for x in sorted(thieu, key=lambda x: (len(tt.ton(x["pid"])) + len(chua_nap(x["pid"])) + x.get("_them", 0)) / x["slot"]):
            if not con: break
            k = next((k for k in con if clip[k]["loai"] == x["loai"]), con[0]); con.remove(k)
            print(f"  #{x['pid']} <- {clip[k]['tieu_de']}")
            if not that: x["_them"] = x.get("_them", 0) + 1; continue
            os.makedirs(muc_nick(x["pid"]), exist_ok=True)
            shutil.copy2(os.path.join(DA, clip[k]["tep"]), os.path.join(muc_nick(x["pid"]), tt.ten_tep(clip[k]["tieu_de"]) + ".mp4"))
            clip[k]["nick"] = x["pid"]; ghi(CLIP, clip)
    for x in T: x.pop("_them", None)


def lam(that):
    import nap_dung as nd, soi_studio as ss, khoa_viec
    from mcp import may
    tn = doc(TEP, None)
    if not tn or tn["may"] != doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may") or tn["trang_thai"] not in ("dang_chay", "xong_dang_not"): return
    dung = tn["trang_thai"] != "dang_chay"
    if not dung and dt.date.today().isoformat() > tn["so_ket_qua"]: dung = True
    T = [x for x in tn["nick"] if x["nhom"] == "T"]
    if not dung and tn.get("mo_dau"):
        ok, hong = dem_bai(tn["mo_dau"], tn["bat_dau_luc"]); print(f"nguon mo, mo dau {tn['mo_dau']}: tot {ok} hong {hong}")
        if ok >= 2 and ok > hong:
            if that: tn["mo_dau_xong"] = tn.pop("mo_dau"); ghi(TEP, tn)
            print("→ mo ca nhom")
        elif hong >= 2:
            print("→ hong, dung nap them"); dung = True
            if that: tn["trang_thai"] = "xong_dang_not"; ghi(TEP, tn)
        else: T = [x for x in T if x["pid"] in tn["mo_dau"]]
    if not dung: chia(tn, T, that)
    for x in T:
        p = x["pid"]; r = hoi("select enabled,time_slots,youtube_url,video_source from profile_schedules where profile_id=?", (p,))
        if not r or not r[0][0]: continue
        r = r[0]; doi = r[2] != x["goc"]["youtubeUrl"]; nap = chua_nap(p) if not (doi or dung) else []; n = len(tt.ton(p))
        can = nap or (n and r[3] != "local" and not doi) or (not n and r[3] == "local")
        if not can: continue
        if not that: print(f"THU #{p}: nap {len(nap)}, dang cho {n}, nguon {r[3]}"); continue
        if ss.sat_gio_dang(json.loads(r[1] or "[]"), 15): print(f"#{p} sat gio dang, de luot sau"); continue
        phien = f"nguon-mo-{os.getpid()}"
        if not khoa_viec.giu(phien, "nap video nguon mo", nick=[p], gio=.2): continue
        try:
            cfg = nd.cau_hinh(p)
            if nap: may.json_tool("schedule_import_folder", {"profile": p, "folderPath": muc_nick(p), "renderMode": "render"})
            n = len(tt.ton(p))
            if n: tt.dat(p, cfg, videoSource="local", folderPath=muc_nick(p), contentType="both")
            else: tt.dat(p, cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"]); print(f"#{p} het clip → ve YouTube nhu cu")
            sau = nd.cau_hinh(p); lech = [k for k in nd.NHAN if sau.get(k) != cfg.get(k) and k not in ("videoSource", "folderPath", "contentType")]
            if lech: print(f"#{p} CANH BAO lich lech {lech}")
            print(f"#{p} san {n} clip, nguon {sau['videoSource']}")
        except Exception as e:
            print(f"#{p} LOI {type(e).__name__}: {str(e)[:160]}")
            if tt.app_tat(e): break
        finally: khoa_viec.tha(phien)


def bao():
    tn = doc(TEP, None)
    if not tn: print("chua mo"); return
    clip = doc(CLIP, {}); print(f"clip: {len(clip)}, da chia {sum(bool(x.get('nick')) for x in clip.values())}; trang thai {tn['trang_thai']}, mo dau {tn.get('mo_dau')}")
    for nh in "TC":
        ds = [x["pid"] for x in tn["nick"] if x["nhom"] == nh]; m = ",".join(map(str, ds))
        d = dict(hoi(f"select result,count(*) from post_history where profile_id in ({m}) and posted_at>=? group by 1", (tt.utc(tn["bat_dau_luc"]),)))
        print(f"{'nguon mo' if nh == 'T' else 'YouTube  '}: {len(ds)} nick, {sum(d.values())} bai, hong {d.get('failed', 0)}")
    print("bai tu tep: tot %d, hong %d" % dem_bai([x["pid"] for x in tn["nick"] if x["nhom"] == "T"], tn["bat_dau_luc"]))


if __name__ == "__main__":
    that = "--that" in sys.argv
    if "bao" in sys.argv: bao()
    elif "tra-lai" in sys.argv:
        tn = doc(TEP, None)
        if that and tn: tn["trang_thai"] = "xong_dang_not"; ghi(TEP, tn)
        print("dung nap them; clip da nap dang not roi tu ve YouTube")
    else: lam(that)
