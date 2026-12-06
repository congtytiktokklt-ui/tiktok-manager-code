# -*- coding: utf-8 -*-
"""06/12/2026 NHOM TEST HASHTAG tren NICK CU (nguoi dung: "Lam nhom TEST"; muc tieu cao nhat = tang FL).
Co so: nick top co >=3 hashtag trong 52% video hit vs 26% video chim; caption dai >80 ky tu 46% vs 21% (data/nghien_cuu/diem_chung_nick_top_0612.md).
Ghi chu: DeepSeek chua co token -> caption = tieu de YouTube nguyen; 'hashtags' tinh cua lich THAT SU vao caption TikTok (kiem 401/402 06/12).
Thiet ke: nick id<348, folder nuoi, lich BAT, chua co hashtag, fl/ngay<10 (khong dung nick top), khong thi nghiem kenh nho, khong nick doi kenh hom nay,
  khong co shadow (>=40% co). GHEP CAP trong tung chu de theo view TV (xep roi xen T/C) -> nhom thu 'T' = 4 hashtag chu de + #shorts #fyp; nhom doi chung 'C' = de trong.
So sanh theo CAP, 5-6 ngay: +fl/ngay (truoc/sau), view 48h, %0 view, %>=1k, %co. Ngay so: 11/12. Hoan tac: --hoan-tac.
    py -X utf8 scripts/thi_nghiem_hashtag_cu_0612.py [--that|--hoan-tac]"""
import collections, json, os, re, statistics as S, sys, time, datetime as dt
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from ap_dung_2110 import KHOA
from doi_kenh_2nick_0512 import gan_gio
from thi_nghiem_ht_tran_0512 import HT

TEP = os.path.join(DA, "data", "thi_nghiem_hashtag_cu_0612.json")
SAO = os.path.join(DA, "data", "sao_luu_0612_htcu")
MAX_NICK = 40; MAX_CAP_CD = 5   # toi da 40 nick, 5 cap / chu de

def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac

def ke_hoach():
    fn = jl(os.path.join(DA, "data/nghien_cuu/fl_don_bay_0612.json"))["nick"]
    kn = {int(x) for x in re.findall(r"\b\d{3}\b", json.dumps(jl(os.path.join(DA, "data/thi_nghiem_kenh_nho.json"), {})))}
    ban = {int(x) for x in jl(os.path.join(DA, "data/da_ban.json"), {})}
    V = collections.defaultdict(list)
    for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("ngay", "") >= "2026-11-29": V[r["pid"]].append(r)
    c = db_app.ket_noi()
    cfg = {p: (en, ht, fo) for p, en, ht, fo in c.execute("select p.id, s.enabled, s.hashtags, p.folder_id from profiles p join profile_schedules s on s.profile_id = p.id where p.deleted_at is null")}
    ds = []
    for x in fn:
        p = x["pid"]; en, ht, fo = cfg.get(p, (0, None, None))
        if p >= 348 or p in kn or p in ban or p in (75, 149, 167, 289, 307) or fo != 2 or not en or (ht or "").strip(): continue
        if x["fl"] >= 10 or x["chu_de"] not in HT: continue
        old = [r for r in V[p] if (r.get("tuoi_video_h") or 0) >= 24]
        if len(old) < 5 or sum(bool(r["trung"]) for r in old) / len(old) >= 0.4: continue
        ds.append(dict(pid=p, chu_de=x["chu_de"], tv=x["tv"] or 0, fl_truoc=round(x["fl"], 2), dang=x["dang"], kenh=x["kenh"]))
    g = collections.defaultdict(list)
    for x in ds: g[x["chu_de"]].append(x)
    cap = []; nho = 0
    for cd, xs in g.items():
        xs.sort(key=lambda x: x["tv"])
        for i in range(0, min(len(xs) - 1, 2 * MAX_CAP_CD), 2):
            if len(cap) >= MAX_NICK: break
            a, b = xs[i], xs[i + 1]
            if nho % 2: a, b = b, a   # xen ke ben nao la T de khong lech view
            nho += 1
            a["nhom"], b["nhom"] = "T", "C"; a["cap"] = b["cap"] = len(cap); a["hashtags_moi"] = HT[cd] + " #shorts #fyp"; b["hashtags_moi"] = ""
            cap += [a, b]
    return [x for c_ in [cap] for x in c_]

def ap_dung(ds, hoan_tac=False):
    from mcp import may
    os.makedirs(SAO, exist_ok=True); kq = []
    for x in ds:
        if x["nhom"] != "T": continue
        p = x["pid"]; cfg0 = may.json_tool("schedule_get", {"profile": p}); cf = cfg0["config"]
        f = os.path.join(SAO, f"lich_{p}_truoc.json")
        if hoan_tac:
            if not os.path.exists(f): continue
            moi = (jl(f)["config"]).get("hashtags", "")
        else:
            if not os.path.exists(f): json.dump(cfg0, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            moi = x["hashtags_moi"]
        if cf.get("enabled"):
            while gan_gio(cf.get("timeSlots") or []): print(f"  #{p}: gan gio dang -> cho 60s"); time.sleep(60)
        cau = {k: cf[k] for k in KHOA}; cau.update(hashtags=moi, profile=p, enabled=cf.get("enabled"))
        may.json_tool("schedule_save", cau); g = may.json_tool("schedule_get", {"profile": p})["config"]
        sai = [k for k in ("hashtags", "enabled", "youtubeUrl", "contentType", "timeSlots", "splitOverMinutes") if g.get(k) != cau.get(k)]
        kq.append(dict(pid=p, ok=not sai, sai=sai)); print(f"#{p}: {'OK' if not sai else 'LECH ' + str(sai)} {g.get('hashtags')!r}", flush=True)
    return kq

if __name__ == "__main__":
    ds = ke_hoach(); T = [x for x in ds if x["nhom"] == "T"]; C = [x for x in ds if x["nhom"] == "C"]
    print(f"{len(ds)} nick ({len(T)} thu / {len(C)} doi chung), {len(ds)//2} cap | chu de: {dict(collections.Counter(x['chu_de'] for x in T))}")
    print(f"view TV: T {S.median(x['tv'] for x in T) if T else 0} | C {S.median(x['tv'] for x in C) if C else 0}; fl truoc/ngay: T {S.mean(x['fl_truoc'] for x in T):.2f} | C {S.mean(x['fl_truoc'] for x in C):.2f}")
    if "--hoan-tac" in sys.argv: ap_dung(jl(TEP)["nick"], True)
    elif "--that" in sys.argv:
        kq = ap_dung(ds)
        json.dump(dict(ten="Hashtag chu de + #shorts #fyp tren nick CU (ghep cap)", bat_dau=dt.datetime.now().isoformat(timespec="minutes"), so_ket_qua="2026-12-11",
                       cach_so="theo CAP: +fl/ngay sau - truoc, view 48h, %0view, %>=1k, %co; kiem hashtag vao caption (so_hashtag)", hoan_tac="py -X utf8 scripts/thi_nghiem_hashtag_cu_0612.py --hoan-tac",
                       nick=ds, ket_qua_ap_dung=kq), open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("Ghi", TEP, "| OK", sum(k["ok"] for k in kq), "/", len(kq))
