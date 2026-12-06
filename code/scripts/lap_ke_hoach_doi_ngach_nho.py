# -*- coding: utf-8 -*-
"""06/12/2026 KE HOACH doi NGACH NHO (nguoi dung: "kenh kem doi sang nguon cuon hon, chi Short, duoi 1p, GIU nguyen ngach lon,
nick bi shadowban thi can than, dung phi kenh"). CHI LAP KE HOACH, khong ghi vao app.

Nick KEM = view trung vi < 250 (video >= 24h, tu 29/11), >= 5 video, kenh gan >= 4 ngay, id < 348, folder dang nuoi, lich BAT.
Nick LOAI: dinh shadowban (>= 40% video bi co shadow) -> GIU kenh cu, khong phi kenh moi; nick chet; nick trong thi nghiem kenh nho; id >= 348.
Kenh thay: CUNG chu de lon, kho_kenh.da_duyet() (Short >= 30, giau mat voi nau an), tieng Anh, khong chia phan, chua nick nao dung.
Ghi data/doi_ngach_nho_0612_plan.json + .md.   py -X utf8 scripts/lap_ke_hoach_doi_ngach_nho.py
"""
import collections, glob, json, os, re, statistics as S, sys
from datetime import datetime
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, kho_kenh
import tim_link_yt as t

TV_KEM = 250; NGUONG_CO = 0.40; NGAY_GAN_TOI_THIEU = 4


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def main():
    d = {}
    for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        d[(r["pid"], r["aweme"])] = r
    nick = collections.defaultdict(list)
    for r in d.values():
        if (r.get("tuoi_video_h") or 0) >= 24 and r.get("ngay", "") >= "2026-11-29": nick[r["pid"]].append(r)
    ky = jl(os.path.join(DA, "data/kenh_youtube.json"), {})
    gan = {e["profile_id"]: e for e in ky.get("phan_cong", []) if e.get("profile_id") is not None}
    kn = jl(os.path.join(DA, "data/thi_nghiem_kenh_nho.json"), {})
    loai_tn = {int(x) for x in re.findall(r"\b\d{3}\b", json.dumps(kn))} if kn else set()
    ban = {int(x) for x in jl(os.path.join(DA, "data/da_ban.json"), {})}
    c = db_app.ket_noi()
    bat = {pid: (f, e) for pid, f, e in c.execute("select p.id, p.folder_id, s.enabled from profiles p join profile_schedules s on s.profile_id=p.id where p.deleted_at is null")}
    now = datetime.now(); kem, giu_shadow, bo = [], [], collections.Counter()
    for pid, rs in nick.items():
        if len(rs) < 5: continue
        v = [r["play"] or 0 for r in rs]
        tv = int(S.median(v))
        if tv >= TV_KEM: continue
        if pid >= 348 or pid in loai_tn or pid in ban: bo["lo moi/thi nghiem/ban"] += 1; continue
        f, e = bat.get(pid, (None, 0))
        if f != 2 or not e: bo["khong dang nuoi / lich tat"] += 1; continue
        g = gan.get(pid, {})
        try: tuoi_gan = (now - datetime.fromisoformat(g["ngay_gan"])).days
        except Exception: tuoi_gan = 99
        if tuoi_gan < NGAY_GAN_TOI_THIEU: bo["gan kenh < 4 ngay"] += 1; continue
        co = sum(bool(r["trung"]) for r in rs) / len(rs)
        x = dict(pid=pid, chu_de=rs[0]["chu_de"], kenh_cu=rs[0]["kenh"], tv=tv, co=round(co * 100), n=len(rs),
                 dang=collections.Counter(r["nguon_dang"] for r in rs).most_common(1)[0][0])
        (giu_shadow if co >= NGUONG_CO else kem).append(x)
    pool = [k for k in kho_kenh.da_duyet() if (k.get("so_shorts_mau") or 0) >= 30 and (k.get("en") or 0) >= 0.9 and not k.get("hindi") and not k.get("chia_phan")]
    theo = collections.defaultdict(list)
    for k in pool: theo[k["chu_de"]].append(k)
    # chu de nick 'nau an short - asmr' cung ho nau an
    def nhom(cd): return "nau an" if cd.startswith("nau an") else cd
    kho_nhom = collections.defaultdict(list)
    for cd, ks in theo.items(): kho_nhom[nhom(cd)] += ks
    for ks in kho_nhom.values(): ks.sort(key=lambda k: ((k.get("sub") or 0) >= 100000, -(k.get("trung_vi_chung") or 0)))   # 06/12 FL: kenh <100k sub len FL gap 2,5 lan kenh >=100k
    ke, het = [], []
    for x in sorted(kem, key=lambda x: x["tv"]):
        ds = kho_nhom.get(nhom(x["chu_de"]), [])
        if not ds: het.append(x); continue
        k = ds.pop(0)
        ke.append({**x, "kenh_moi": t.link(k), "handle_moi": k.get("handle"), "cid": k["cid"], "ten": k.get("ten"), "sub": k.get("sub"),
                   "quoc_gia": k.get("quoc_gia"), "shorts": k.get("so_shorts_mau"), "tv_kenh_moi": k.get("trung_vi_chung"), "chu_de_moi": k["chu_de"]})
    out = os.path.join(DA, "data", "doi_ngach_nho_0612_plan")
    json.dump(dict(co_kenh=ke, het_kenh=het, giu_vi_shadow=giu_shadow), open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(out + ".md", "w", encoding="utf-8") as f:
        f.write(f"# Ke hoach doi ngach nho {datetime.now():%d/%m %H:%M} (CHUA LAM GI)\nNick kem hop le: {len(kem)+len(giu_shadow)} | co kenh thay: {len(ke)} | het kenh: {len(het)} | GIU vi shadowban: {len(giu_shadow)} | loai: {dict(bo)}\n\n")
        f.write("| nick | chu de | kenh cu (view TV, co) | -> kenh moi (view TV) |\n|---|---|---|---|\n")
        for x in ke: f.write(f"| {x['pid']} | {x['chu_de']} | {x['kenh_cu']} ({x['tv']}, {x['co']}%) | {x['handle_moi']} ({x['tv_kenh_moi']}) |\n")
        f.write("\n## HET KENH THAY (cho tim kenh)\n" + "\n".join(f"- {x['pid']} {x['chu_de']} {x['kenh_cu']} (tv {x['tv']})" for x in het))
        f.write("\n\n## GIU vi shadowban (>= 40% video bi co)\n" + "\n".join(f"- {x['pid']} {x['chu_de']} {x['kenh_cu']} (tv {x['tv']}, co {x['co']}%)" for x in giu_shadow) + "\n")
    print(f"kem hop le {len(kem)+len(giu_shadow)} | co kenh thay {len(ke)} | het {len(het)} | giu vi shadow {len(giu_shadow)} | loai {dict(bo)}")
    print("kho theo nhom:", {k: len(v) for k, v in kho_nhom.items()})
    print("het theo chu de:", collections.Counter(nhom(x["chu_de"]) for x in het))


if __name__ == "__main__":
    main()
