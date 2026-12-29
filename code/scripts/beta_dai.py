# -*- coding: utf-8 -*-
"""NICK BETA CHI DANG BAI TREN 1 PHUT (25/12/2026, nguoi dung: "ca 5 di" — #162 490 504 594 885, folder "beta buff").
Kenh nguon cua 5 nick gan nhu toan clip duoi 60 giay → ghep 2-9 clip CHUA DANG cua CHINH kenh do thanh bai 72-170 giay, clip nhieu view dung dau.
Khong doi kenh / gio / so bai. Khong dung forceMinDuration cua app (no lap lai hinh).
App dang MOI bai 'local' dang cho, khong xet thu muc → bai ngan tai_san.py da nap truoc duoc noi them clip va ghi de tai cho ("thay" trong so.json). Nap tu thu muc nhu tai_san.py. 0 luot AI.
Het clip thi KHONG tu ve YouTube (se dang bai ngan) → bao "Can quyet".

    py -X utf8 scripts/beta_dai.py [--nick 162] [--that]   # task 30 phut/lan: ghep du 2 ngay, nap vao app
    py -X utf8 scripts/beta_dai.py bao                     # con bao nhieu bai, da dang bao nhieu
    py -X utf8 scripts/beta_dai.py tra-lai --that          # ve cau hinh cu (goc trong nick.json)
"""
import concurrent.futures as cf, datetime as dt, json, os, re, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tai_truoc as tt
from tai_truoc import doc, ghi, hoi
KHO = os.path.join(DA, "data", "beta_dai"); TEP = os.path.join(KHO, "nick.json"); SO = os.path.join(KHO, "so.json"); KENH = os.path.join(KHO, "kenh.json")
tt.KHO, tt.PX = KHO, os.path.join(KHO, "suc_khoe_proxy.json")
DON = 179   # 26/12: clip tu no du dai duoc di mot minh toi 179 giay (app cat khuc tu 3 phut); ghep nhieu clip van toi da NHIEU
NICK = (40, 108, 110, 126, 133, 162, 250, 279, 333, 438, 490, 504, 594, 885); IT, NHIEU, NGAY_TRU, TRAN_PHUT, MAX_CLIP, MOI_LUOT = 72, 170, 2, 22, 9, 2   # MOI_LUOT bai/nick/luot de 5 nick deu co bai truoc
CHI_CC = {"footagefarm", "allaccessconstruction", "mikedayconcrete", "mammothmountain", "solitudemountain", "fluidmasterinc", "flatroofdoctor", "azfloraeng", "growtheearth"}   # 25/12: kenh lay canh chi duoc lay video co giay phep Creative Commons
# 29/12 nguoi dung: them #108 (m3) → @pasttrack, #162 → @visualmission, de so 2 kenh; hai kenh nay gan nhu moi video deu tren 1 phut
# 29/12 nguoi dung: them 5 nick 250 279 333 133 40. ten.json = tieu de dat lai (kenh @WELDIY 46 video chung 5 tieu de). BO_TEN: kenh 3D cua #133 co bai chien tranh, tranh phat nhu #162
DUC = r"\bgerman|\bnazis?\b|\bhitler|\bblitzkrieg|\brommel|\bwehrmacht|\bwaffen|\breich\b|\bSS\b|\bgestapo|\bholocaust"   # #162 bi cam dang vi bai Duc Quoc xa
BO_TEN = {108: DUC, 438: DUC, 133: r"\bsoldiers?\b|\bwars?\b|\bbattles?\b|\barm(y|ies)\b|\bmilitary\b|\bweapons?\b|\bnuclear\b"}
IT_VIEW = {40, 108, 126, 133, 279, 333, 438, 504, 594}; NGUONG_VIEW = 100_000   # 29/12 nguoi dung gat: bai goc >=100k view YouTube trung 50%, duoi 100k chi 19% (4.013 bai) → lay Shorts dai duoi 100k truoc, het moi quay ve thu tu cu
MOT = {110}   # 29/12 nguoi dung: #110 → @atouchofgracediy, chi lay video von da tren 1 phut, khong ghep clip ngan (bai ghep lam view tut)
PHU = {490: "mikedayconcrete", 504: "solitudemountain", 594: "flatroofdoctor", 885: "growtheearth"}   # 26/12: kenh chinh het bai moi lay kenh phu, khong tron 2 kenh trong 1 bai


def kenh(url):
    """Moi video cua kenh [{id,giay,view,ten}], nho 24 gio (kenh 500 video ~22 don vi YouTube API)."""
    import gemini_youtube as g
    nho = doc(KENH, {}); h = re.search(r"@([^/]+)", url)[1]; x = nho.get(h)
    if x and time.time() - x["luc"] < 86400 and "s" in x["v"][0]: return x["v"]
    d = (g._yt_get("channels", {"part": "contentDetails", "forHandle": h}) or {}).get("items")
    if not d: return x["v"] if x else []
    pl = d[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    def ds(pl):
        ids = []; tk = None
        while len(ids) < 1000:
            r = g._yt_get("playlistItems", {"part": "contentDetails", "playlistId": pl, "maxResults": 50, **({"pageToken": tk} if tk else {})}) or {}
            ids += [y["contentDetails"]["videoId"] for y in r.get("items", [])]; tk = r.get("nextPageToken")
            if not tk: break
        return ids
    ids = ds(pl); sh = set(ds("UUSH" + pl[2:]))   # s = la Shorts that (video ngang ngan se bi vien den)
    v = []
    for i in range(0, len(ids), 50):
        r = g._yt_get("videos", {"part": "contentDetails,statistics,snippet,status", "id": ",".join(ids[i:i + 50])}) or {}
        v += [{"id": y["id"], "giay": g._iso_giay(y["contentDetails"].get("duration", "")), "view": int(y["statistics"].get("viewCount", 0)), "ten": y["snippet"]["title"], "cc": y.get("status", {}).get("license") == "creativeCommon", "s": y["id"] in sh} for y in r.get("items", [])]
    if not v: return x["v"] if x else []
    nho[h] = {"luc": time.time(), "v": v}; ghi(KENH, nho); return v

DU_PHONG = {126: "soyoubuilt3d", 438: "WarAnatomy3D"}   # 29/12 nguoi dung gat: kenh chinh het Shorts dai duoi 100k view thi lay cua kenh nay, roi moi toi bai nhieu view cua kenh chinh


def nguon(p, url): return [url] + ([f"https://www.youtube.com/@{PHU[p]}/shorts"] if p in PHU and re.search(r"@([^/]+)", url)[1].lower() in CHI_CC else [])


def con_lai(p, url, so):
    """Kenh chinh con ghep duoc thi lay kenh chinh, khong thi kenh phu."""
    cl = []
    if p in DU_PHONG:
        cl = clip_con(p, url, so); it = [v for v in cl if it_trung(v)]
        return it + [v for v in clip_con(p, f"https://www.youtube.com/@{DU_PHONG[p]}/shorts", so) if it_trung(v)] + [v for v in cl if not it_trung(v)]   # bai it trung tu no du dai → khong bao gio ghep lan 2 kenh
    for u in nguon(p, url):
        cl = clip_con(p, u, so)
        if chia(cl): break
    return cl


def it_trung(v): return v["view"] < NGUONG_VIEW and v["giay"] >= IT and v.get("s", False)


def clip_con(p, url, so):
    """Clip chua dang va chua ghep, nhieu view truoc (nick IT_VIEW: Shorts dai duoi 100k view truoc). Bo ca clip tai_san.py da tai cho nick (da dang hoac dang cho)."""
    bo = {r[0] for r in hoi("select video_id from channel_videos where profile_id=? and status not in ('pending','error')", (p,))} | {r[0] for r in hoi("select video_id from post_history where profile_id=? and result='success'", (p,))}
    bo |= set(so.get(str(p), {}).get("clip", {})) | set(doc(os.path.join(DA, "data", "tai_san", "so_video.json"), {}).get(str(p), {}))
    import loc_noi_dung; ten = doc(os.path.join(KHO, "ten.json"), {})
    chi_cc = re.search(r"@([^/]+)", url)[1].lower() in CHI_CC
    return sorted(({**v, "ten": ten.get(v["id"], v["ten"])} for v in kenh(url) if v["id"] not in bo and not (p in BO_TEN and re.search(BO_TEN[p], v["ten"], re.I)) and not loc_noi_dung.cam_dang(v["ten"]) and (IT if p in MOT else 5) <= v["giay"] <= DON and (v.get("cc") or not chi_cc)), key=lambda v: (p in IT_VIEW and not it_trung(v), -v["view"]))


def chia(ds, dau=None):
    """Gom clip thanh bai du IT..NHIEU giay, giu thu tu view. Clip tu no da du dai thi di mot minh."""
    ra = []; dang = [dau] if dau else []; t = dau["giay"] if dau else 0; de = list(ds)
    while de:
        i = next((i for i, v in enumerate(de) if not dang or (t + v["giay"] <= NHIEU and v["giay"] < IT)), None)
        if i is None: dang, t = [], 0; continue
        v = de.pop(i); dang.append(v); t += v["giay"]
        if t >= IT: ra.append(dang); dang, t = [], 0
        elif len(dang) >= MAX_CLIP: dang, t = [], 0
    return ra


def giay(tep):
    r = subprocess.run([os.path.join(tt.FF, "ffprobe.exe"), "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", tep], capture_output=True, text=True, errors="replace", timeout=60, creationflags=0x08000000)
    d = json.loads(r.stdout or "{}"); return float(d.get("format", {}).get("duration", 0) or 0), any(s.get("codec_type") == "audio" for s in d.get("streams", []))


def ghep(teps, dich):
    """Noi clip thanh 1080x1920 30 hinh/giay, tieng can bang. → so giay that, 0 neu hong."""
    vao, loc, noi = [], [], ""; n = len(teps); dai = [giay(t) for t in teps]
    for i, t in enumerate(teps): vao += ["-i", t]
    for i, (g, tieng) in enumerate(dai):
        loc.append(f"[{i}:v:0]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{i}]")
        loc.append((f"[{i}:a:0]aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5,aresample=44100,apad,atrim=0:{g:.3f}" if tieng else f"anullsrc=r=44100:cl=stereo,atrim=0:{g:.3f}") + f",asetpts=PTS-STARTPTS[a{i}]")
        noi += f"[v{i}][a{i}]"
    tam = os.path.join(KHO, "dang_tai", f"ghep_{os.getpid()}.mp4")
    r = subprocess.run([os.path.join(tt.FF, "ffmpeg.exe"), "-y", "-v", "error", *vao, "-filter_complex", ";".join(loc) + f";{noi}concat=n={n}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "4", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tam],
                       capture_output=True, text=True, errors="replace", timeout=600, creationflags=0x08000000 | 0x00004000)
    g = giay(tam)[0] if r.returncode == 0 and os.path.exists(tam) else 0
    if g < 65: print("  ghep hong", round(g), r.stderr[-200:]); return 0
    os.makedirs(os.path.dirname(dich), exist_ok=True); os.replace(tam, dich); return round(g)


def lam(that, chi=None):
    import cum, khoa_viec, nap_dung as nd, soi_studio as ss
    from mcp import may
    if cum.may_nay()["ma_may"] != "M1": print("5 nick nay o M1"); return
    t0 = time.time(); so = doc(SO, {}); goc = doc(TEP, {})
    if goc.get("trang_thai") == "da_dung": print("da dung"); return
    lich = {r[0]: r for r in hoi("select profile_id,enabled,time_slots,youtube_url from profile_schedules")}; os.makedirs(os.path.join(KHO, "dang_tai"), exist_ok=True)
    ds = sorted((p for p in NICK if (not chi or p in chi) and p in lich and lich[p][1]), key=lambda p: tt.phut_toi_gio_dang(json.loads(lich[p][2] or "[]")))
    for p in ds:
        gio = json.loads(lich[p][2] or "[]"); url = lich[p][3]; muc = os.path.join(KHO, "nick", str(p)); cl = con_lai(p, url, so)
        s = so.setdefault(str(p), {"clip": {}, "bai": []}); thay = set(s.setdefault("thay", []))
        trong = lambda r: os.path.normcase(r[1]).startswith(os.path.normcase(muc) + os.sep)
        ton = tt.ton(p); co = [r for r in ton if trong(r) or r[1] in thay]; cu = [r[1] for r in ton if not trong(r) and r[1] not in thay]
        thieu = max(max(len(gio) * NGAY_TRU, 2) - len(co) - len(tt.chua_nap(p)), len(cu)); bai = chia(cl)
        print(f"#{p} san {len(co)} bai dai, bai ngan cho noi {len(cu)}, can them {max(thieu, 0)}, con ghep duoc {len(bai)} bai tu {len(cl)} clip")
        if not that: print("   THU", [[(v['id'], v['giay']) for v in b] for b in bai[:2]]); continue
        hong = 0; lam_nay = min(thieu, MOI_LUOT)
        while lam_nay > 0 and hong < 6 and time.time() - t0 < TRAN_PHUT * 60:
            con = [x for x in cl if x["id"] not in s["clip"]]
            dau = {"id": "", "giay": giay(cu[0])[0], "ten": os.path.basename(cu[0])[:-4], "tep": cu[0]} if cu else None
            bai = chia(con, dau)
            if not bai: break
            b = bai[0]; tep = lambda v: v.get("tep") or os.path.join(KHO, "tho", v["id"] + ".mp4"); can = [v for v in b if not os.path.exists(tep(v))]
            if can:
                px = tt.proxy_dung()
                with cf.ThreadPoolExecutor(3) as ex: kq = list(ex.map(lambda iv: tt.tai(iv[1]["id"], tep(iv[1]), px[iv[0]::len(can)]), enumerate(can)))
                for v, (duong, loi, _, nk) in zip(can, kq):
                    tt.ghi_proxy(nk)
                    if duong: continue
                    hong += 1; print(f"  {v['id']} hong {loi}")
                    if loi == "video_hong": s["clip"][v["id"]] = "hong"; ghi(SO, so)
                    else: cl = [x for x in cl if x["id"] != v["id"]]   # de luot sau
                if any(not k[0] for k in kq): continue
            if cu: dich = cu[0]
            else:
                ten = tt.ten_tep(b[0]["ten"]); dich = os.path.join(muc, ten + ".mp4")
                if os.path.exists(dich): dich = os.path.join(muc, f"{ten} ({b[0]['id'][:4]}).mp4")
            g = ghep([tep(v) for v in b], dich)
            for v in b:
                if v["id"]: s["clip"][v["id"]] = "ghep" if g else "loi_ghep"; os.path.exists(tep(v)) and os.remove(tep(v))
            if g:
                s["bai"].append({"tep": os.path.basename(dich), "giay": g, "clip": [v["id"] for v in b], "luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}"}); lam_nay -= 1; print(f"  ghep {len(b)} clip {g} giay: {b[0]['ten'][:60]}")
                if cu: s["thay"].append(cu.pop(0)); co.append(1)
            hong += not g; ghi(SO, so)
        bai = chia(con_lai(p, url, so)) if p in DU_PHONG else [b for u in nguon(p, url) for b in chia(clip_con(p, u, so))]
        if not tt.chua_nap(p) and not co: print("   chua co bai nao de nap"); continue
        if ss.sat_gio_dang(gio, 10): print("   sat gio dang, de luot sau"); continue
        phien = f"beta-dai-{os.getpid()}"
        if not khoa_viec.giu(phien, "nap bai dai cho nick beta", nick=[p], gio=.2): continue
        try:
            cfg = nd.cau_hinh(p)
            if str(p) not in goc: goc[str(p)] = cfg; ghi(TEP, goc)
            moi = bool(tt.chua_nap(p))
            if moi: may.json_tool("schedule_import_folder", {"profile": p, "folderPath": muc, "renderMode": "render"})
            if (moi or any(trong(r) for r in tt.ton(p))) and (cfg["videoSource"] != "local" or os.path.normcase(cfg.get("folderPath") or "") != os.path.normcase(muc) or cfg["contentType"] != "both"): tt.dat(p, cfg, videoSource="local", folderPath=muc, contentType="both")
            sau = nd.cau_hinh(p); lech = [k for k in nd.NHAN if sau.get(k) != cfg.get(k) and k not in ("videoSource", "folderPath", "contentType")]
            print(f"   nguon {sau['videoSource']}, bat {sau['enabled']}, gio {sau['timeSlots']}", f"CANH BAO lech {lech}" if lech else "")
        except Exception as e:
            print(f"   LOI {type(e).__name__}: {str(e)[:160]}")
            if tt.app_tat(e): break
        finally: khoa_viec.tha(phien)
        if len(bai) < 2 * len(gio) and not s.get("bao_het"):
            s["bao_het"] = f"{dt.date.today()}"; ghi(SO, so)
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", f"beta_het_{p}", f"Nick beta #{p}: kênh nguồn sắp hết clip để ghép bài trên 1 phút (còn ghép được {len(bai)} bài)",
                            "Nhắn chat: tìm kênh khác cùng ngách cho nick này"], cwd=DA, timeout=120, creationflags=0x08000000, capture_output=True)
    if that: tt.don()


def bao():
    so = doc(SO, {})
    for p in NICK:
        s = so.get(str(p), {}); muc = os.path.join(KHO, "nick", str(p)) + os.sep
        r = dict(hoi("select status,count(*) from channel_videos where profile_id=? and source='local' and local_path like ? group by 1", (p, muc + "%")))
        print(f"#{p} da ghep {len(s.get('bai', []))} bai, trong app {r}")


def tra_lai(that):
    import nap_dung as nd
    goc = doc(TEP, {})
    for p in NICK:
        if str(p) in goc:
            print("tra", p)
            if that: tt.dat(p, nd.cau_hinh(p), **{k: goc[str(p)][k] for k in ("videoSource", "folderPath", "contentType")})
    if that: goc["trang_thai"] = "da_dung"; ghi(TEP, goc)


if __name__ == "__main__":
    a = sys.argv[1:]
    if "bao" in a: bao()
    elif "tra-lai" in a: tra_lai("--that" in a)
    else: lam("--that" in a, {int(x) for x in a[a.index("--nick") + 1].split(",")} if "--nick" in a else None)
