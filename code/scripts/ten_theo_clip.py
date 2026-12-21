"""DOI TEN + BIO THEO CLIP NO (21/12/2026, nguoi dung "duyet het lam di").
Nick co clip >= 1k view ma 0 fl: ten/bio lech noi dung clip no (vd 'Grill Test Kitchen' no clip xe quan su) → nguoi xem
khong bam theo doi. Like/view nhom nay 0,79% vs 1,3% nhom tang. A/B: id LE doi ten/bio (T), id CHAN giu (C).
GIU NGUYEN @ (khoa 30 ngay) — chi doi Ten + Bio. Ten DeepSeek dat theo tieu de clip no + video gan day (noi dung se con dang tiep).

    py -X utf8 scripts/ten_theo_clip.py            # THU: goi DeepSeek, in bang, khong doi
    py -X utf8 scripts/ten_theo_clip.py --that     # ghi data/doi_ho_so_tclip_<ddmm>.tsv → chay nen doi_hang_loat.py (3 luong)
    py -X utf8 scripts/ten_theo_clip.py --chon     # THU: tu chon nick moi du dieu kien (luat thuong truc, chua bat task)
    py -X utf8 scripts/ten_theo_clip.py --sau-doi-kenh [--that]   # nick vua doi kenh KHAC CHU DE (2 ngay) → ten/bio theo chu de moi
      (21/12: #6 'Air Fryer Easy Bites' nhan kenh quan su → ten lech noi dung, dung loi lam nick co view ma 0 fl). doi_kenh_tu_dong goi sau moi luot.
Tep thi nghiem: data/thi_nghiem_ten_theo_clip_2112.json (so 28/12: +fl/ngay T vs C).
"""
import datetime as dt, glob, json, os, re, subprocess, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import ho_so_tu_dong as hs

TN = os.path.join(DA, "data", "thi_nghiem_ten_theo_clip_2112.json")


def jl(p, mac=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def doc_jsonl(p):
    d = {}
    for l in open(p, encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        d[r.get("pid")] = r
    return d


def du_lieu():
    """→ (quet fl moi nhat {pid: dong}, video {pid: [video]}) — file luot xem day du moi nhat (bo file dang do do)."""
    qs = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
    q = {p: r for p, r in doc_jsonl(qs[-1]).items() if r.get("code") == 0}
    lx = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
    lx = lx[-2] if dt.datetime.fromtimestamp(os.path.getmtime(lx[-1])).date() == dt.date.today() and len(lx) > 1 else lx[-1]
    v = {p: [x for x in r.get("video", []) if not x.get("isDelete") and not x.get("isPrivate")]
         for p, r in doc_jsonl(lx).items() if r.get("ok")}
    return q, v


def dat_ten(ds, tt):
    prompt = ("You rename existing US TikTok accounts so the profile matches what viewers actually came for. For EACH item you get the "
              "titles of its most-viewed clips ('no') and its recent uploads ('gan'). Create ONE display name and bio that fit BOTH "
              "(the theme viewers loved + what keeps being posted), so a viewer of the top clip instantly wants to follow. "
              "Rules: display name <= 30 chars, natural American brand style; bio <= 70 chars, tells what they get + a reason to follow, "
              "no hashtags, max 1 emoji; NO person names; NEVER use any word or brand from 'kenh_nguon_KHONG_DUNG_TU'; "
              "every name a different style. Return JSON {\"ds\":[{\"pid\":..,\"ten\":..,\"bio\":..}]}.\n" + json.dumps(ds, ensure_ascii=False))
    ra = json.loads(hs._deepseek(prompt)).get("ds") or []
    tot, bo = [], {}
    for x in ra:
        try: p = int(x.get("pid"))
        except (TypeError, ValueError): continue
        if p not in tt: continue
        x["username"] = tt[p]["uid"]
        ly = hs.hop_le(x, tt[p], set())
        if ly: bo[p] = ly; continue
        tot.append({"pid": p, "ten": x["ten"].strip(), "username": tt[p]["uid"], "bio": x["bio"].strip()})
    return tot, bo


def chon_tu_dong(q, v):
    """Luat thuong truc (chua bat): nick >= 14 ngay, +<= 2 fl/7 ngay, co clip >= 1k, chua doi ho so 14 ngay."""
    qs = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
    a = {p: r for p, r in doc_jsonl(qs[-8]).items() if r.get("code") == 0}
    now = time.time(); ra = []
    for p, vs in v.items():
        if p not in q or p not in a or not vs: continue
        if (now - min(x["createTime"] for x in vs)) / 86400 < 14: continue
        if q[p]["fl"] - a[p]["fl"] > 2 or max(x["play"] for x in vs) < 1000: continue
        ra.append(p)
    return sorted(ra)


def main(a):
    that = "--that" in a
    q, v = du_lieu()
    if "--chon" in a:
        print("Đủ điều kiện:", chon_tu_dong(q, v)); return 0
    tn = jl(TN, {})
    pids = [p for p in tn.get("thu_id_le_doi_ten_bio_theo_clip", []) if p in q and p in v]
    sau = "--sau-doi-kenh" in a
    if sau:   # nick doi kenh khac chu de 2 ngay qua, chua doi ten theo kenh moi
        da = jl(os.path.join(DA, "data", "ho_so_tu_dong", "ten_sau_doi_kenh.json"), {}) or {}
        pids = []
        for d in (dt.date.today(), dt.date.today() - dt.timedelta(days=1)):
            for f in (f"{d:%d%m}.json", f"lo_{d:%d%m}.json"):
                for k, x in (jl(os.path.join(DA, "data", "doi_kenh_tu_dong", f), {}) or {}).items():
                    if isinstance(x, dict) and x.get("xong") and "khác chủ đề" in (x.get("ghi_chu") or "") and int(k) in q \
                            and da.get(k) != x.get("kenh"):
                        pids.append(int(k))
        pids = sorted(set(pids))
    kn = {x.get("profile_id"): x for x in (jl(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}).get("phan_cong", [])}
    tt, ds = {}, []
    for p in pids:
        vs = v.get(p, [])
        no = [x["desc"][:90] for x in sorted(vs, key=lambda x: -x["play"])[:3]] if not sau else []
        gan = [x["desc"][:90] for x in sorted(vs, key=lambda x: -x["createTime"])[:5]] if not sau else \
            [f"NEW content from now on — topic: {(kn.get(p) or {}).get('chu_de')}; source style: {(kn.get(p) or {}).get('ten_kenh')}"]
        tt[p] = {"uid": q[p].get("uid") or q[p].get("uid_db"), "ten_kenh": (kn.get(p) or {}).get("ten_kenh") or "",
                 "kenh": (kn.get(p) or {}).get("kenh") or ""}
        ds.append({"pid": p, "ten_cu": q[p].get("nick"), "no": no, "gan": gan, "kenh_nguon_KHONG_DUNG_TU": tt[p]["ten_kenh"]})
    tot, bo = [], {}
    for i in range(0, len(ds), 15):
        t, b = dat_ten(ds[i:i + 15], tt); tot += t; bo.update(b)
    for x in tot: print(f"#{x['pid']}: {q[x['pid']].get('nick')!r} → {x['ten']!r} | {x['bio']}")
    print(f"Đặt được {len(tot)}/{len(pids)} nick, loại {bo}")
    if not that or not tot: print("THỬ — thêm --that"); return 0
    tsv = os.path.join(DA, "data", f"doi_ho_so_tclip_{time.strftime('%d%m_%H%M')}.tsv")
    with open(tsv, "w", encoding="utf-8") as f:
        f.write("Profile\tTên\t@username\tBio\n")
        for x in tot: f.write(f"{x['pid']}\t{x['ten']}\t{x['username']}\t{x['bio']}\n")
    log = os.path.join(DA, "nhat_ky", f"doi_ho_so_tclip_{time.strftime('%d%m')}.log")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    subprocess.Popen([sys.executable, "-X", "utf8", "-u", os.path.join(SC, "doi_hang_loat.py"), tsv, "--luong", "3"], cwd=DA,
                     stdout=open(log, "a", encoding="utf-8"), stderr=subprocess.STDOUT, creationflags=0x08000000)
    if sau:
        f = os.path.join(DA, "data", "ho_so_tu_dong", "ten_sau_doi_kenh.json"); da = jl(f, {}) or {}
        for x in tot: da[str(x["pid"])] = (kn.get(x["pid"]) or {}).get("kenh")
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as g: json.dump(da, g, ensure_ascii=False, indent=1)
        print(f"Đã chạy nền đổi tên {len(tot)} nick sau đổi kênh → {os.path.relpath(tsv, DA)}"); return 0
    tn.update(trang_thai="dang_chay", bat_dau=str(dt.date.today()), so_ket_qua=str(dt.date.today() + dt.timedelta(days=7)),
              tep_doi=os.path.basename(tsv))
    with open(TN, "w", encoding="utf-8") as f: json.dump(tn, f, ensure_ascii=False, indent=1)
    print(f"Đã chạy nền đổi {len(tot)} nick → {os.path.relpath(tsv, DA)} (log {os.path.relpath(log, DA)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
