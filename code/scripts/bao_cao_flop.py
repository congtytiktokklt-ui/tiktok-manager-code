"""Bao cao FLOP: kenh/chu de nao bi 0-view + bi bop (khong len FYP) nhieu nhat. CHI DOC.
Chay: py -X utf8 scripts/bao_cao_flop.py
Nguon: data/luot_xem/<ddmm>.jsonl (view moi nick) + data/kenh_youtube.json (pid->kenh) + data/luot_xem/diem_*.json (chu de).
Ghi: data/bao_cao_flop_<ddmm>.md
"""
import json, os, glob, statistics, datetime as dt

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def doc(f, m):
    p = os.path.join(DA, f)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else m


# 1. pid -> kenh
pc = doc("data/kenh_youtube.json", {}).get("phan_cong", [])
pid2kenh = {}
for e in pc:
    pid2kenh[e["profile_id"]] = {
        "ten": e.get("ten_kenh") or e.get("kenh") or "?",
        "handle": e.get("kenh", ""),
        "chu_de": e.get("chu_de", ""),
        "loai": e.get("loai", ""),
    }

# 2. view moi nick tu file jsonl moi nhat
jl = sorted(glob.glob(os.path.join(DA, "data/luot_xem/*.jsonl")), key=os.path.getmtime, reverse=True)
if not jl:
    print("Chua co file luot_xem/*.jsonl"); raise SystemExit(0)
ngay_file = os.path.basename(jl[0]).replace(".jsonl", "")
rows = []
for line in open(jl[0], encoding="utf-8"):
    line = line.strip()
    if line:
        try: rows.append(json.loads(line))
        except Exception: pass

# 3. gop theo kenh
kenh = {}   # ten -> dict thong ke
for r in rows:
    pid = r.get("pid")
    info = pid2kenh.get(pid, {"ten": f"(pid {pid})", "handle": "", "chu_de": "", "loai": ""})
    k = kenh.setdefault(info["ten"], {"handle": info["handle"], "chu_de": info["chu_de"], "nick": set(), "plays": [], "co_bop": 0, "n": 0})
    k["nick"].add(pid)
    for v in (r.get("video") or []):
        if v.get("isDelete"): continue
        k["n"] += 1
        k["plays"].append(v.get("play", 0) or 0)
        if v.get("shadow") and v.get("shadow") != "no":
            k["co_bop"] += 1


def thongke(k):
    n = k["n"] or 1
    zero = sum(1 for p in k["plays"] if p == 0)
    return dict(
        nick=len(k["nick"]), video=k["n"],
        tv=round(statistics.median(k["plays"])) if k["plays"] else 0,
        zero_pc=round(zero / n * 100),
        bop_pc=round(k["co_bop"] / n * 100),
        chu_de=k["chu_de"],
    )


bang = []
for ten, k in kenh.items():
    if k["n"] < 2:   # bo kenh qua it video (chua du de danh gia)
        continue
    t = thongke(k); t["ten"] = ten; t["handle"] = k["handle"]
    bang.append(t)

# diem flop = % 0view + % bop, cao = te
for t in bang:
    t["flop"] = t["zero_pc"] + t["bop_pc"]
bang.sort(key=lambda x: x["flop"], reverse=True)

out = [f"# Báo cáo FLOP — {ngay_file} ({dt.datetime.now():%d/%m %H:%M})",
       f"> Nguồn: {os.path.basename(jl[0])} — {len(rows)} nick, {sum(k['n'] for k in kenh.values())} video. 'Bóp' = TikTok hạn đề xuất (không lên FYP). 'Flop' = %0view + %bóp.",
       "",
       "## 10 KÊNH TỆ NHẤT (nên xem xét cắt/đổi)",
       "| Kênh | Chủ đề | Nick | Video | View TV | %0view | %bóp |",
       "|---|---|---:|---:|---:|---:|---:|"]
for t in bang[:10]:
    out.append(f"| {t['ten'][:28]} | {t['chu_de'] or '-'} | {t['nick']} | {t['video']} | {t['tv']} | {t['zero_pc']}% | {t['bop_pc']}% |")

out += ["", "## 10 KÊNH TỐT NHẤT (giữ, nhân rộng)",
        "| Kênh | Chủ đề | Nick | Video | View TV | %0view | %bóp |",
        "|---|---|---:|---:|---:|---:|---:|"]
for t in sorted(bang, key=lambda x: (x["tv"]), reverse=True)[:10]:
    out.append(f"| {t['ten'][:28]} | {t['chu_de'] or '-'} | {t['nick']} | {t['video']} | {t['tv']} | {t['zero_pc']}% | {t['bop_pc']}% |")

# 4. chu de tu diem_*.json
dm = sorted(glob.glob(os.path.join(DA, "data/luot_xem/diem_*.json")), key=os.path.getmtime, reverse=True)
if dm:
    tc = json.load(open(dm[0], encoding="utf-8")).get("theo_chu_de", {})
    out += ["", f"## THEO CHỦ ĐỀ (từ {os.path.basename(dm[0])})",
            "| Chủ đề | Số nick | View TV | % bị bóp |", "|---|---:|---:|---:|"]
    for cd, v in sorted(tc.items(), key=lambda kv: kv[1].get("ty_le_co_bop", 0), reverse=True):
        out.append(f"| {cd} | {v.get('so_nick','?')} | {v.get('view_tv6_tv','?')} | {round((v.get('ty_le_co_bop') or 0)*100)}% |")

tep = os.path.join(DA, f"data/bao_cao_flop_{ngay_file}.md")
open(tep, "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
print("\n[da ghi]", tep)
