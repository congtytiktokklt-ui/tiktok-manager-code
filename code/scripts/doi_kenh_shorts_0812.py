# -*- coding: utf-8 -*-
"""DE XUAT C (08/12/2026, nguoi dung "lam tiep de xuat C va D luon"): chuyen nick dang CAT KHUC VIDEO DAI sang kenh SHORTS.
Co so: Shorts goc view TV 631 vs video dai cat khuc 375, >3p 77, co 'Part' 77 (data/nghien_cuu/don_bay_0812.md).
Danh sach: lich BAT + split_enabled=1 + content_type 'both'; LOAI acc ban, nick_bao_ve, nick thi nghiem (5 file), fl >= 100,
  chu de hoat hinh (dang dai co chu y). Kenh moi: doi_kenh_1nick (cung chu de, Shorts >= 30, uu tien < 50k sub — de xuat D).
Nick bi de TAT chi vi "video dai lot" -> bat lai voi contentType='short' (app chi lay Shorts trong hang cho).
    py -X utf8 scripts/doi_kenh_shorts_0812.py              # THU: in danh sach
    py -X utf8 scripts/doi_kenh_shorts_0812.py --that       # lam that, ket qua data/doi_kenh_shorts_0812.json
"""
import json, os, re, subprocess, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

KQ = os.path.join(DA, "data", "doi_kenh_shorts_0812.json")
TN = ["thi_nghiem_hashtag_cu_0612.json", "thi_nghiem_hashtag_tran75.json", "thi_nghiem_kenh_nho.json",
      "thi_nghiem_gio_0812.json", "thi_nghiem_chu_de_lon_0712.json"]


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def danh_sach():
    tn = set()
    for f in TN: tn |= {int(x) for x in re.findall(r'"pid": (\d+)', json.dumps(jl(os.path.join(DA, "data", f), {})))}
    bv = {int(k) for k in (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    ban = {int(k) for k in (jl(os.path.join(DA, "data", "da_ban.json"), {}) or {})}
    fl = {}
    q = sorted(f for f in os.listdir(os.path.join(DA, "data", "sheet_tt_us")) if re.match(r"quet_\d{4}\.jsonl$", f))
    q = max(q, key=lambda f: os.path.getmtime(os.path.join(DA, "data", "sheet_tt_us", f)))
    for l in open(os.path.join(DA, "data", "sheet_tt_us", q), encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("fl") is not None: fl[d["pid"]] = d["fl"]
    pc = {e["profile_id"]: e for e in jl(os.path.join(DA, "data", "kenh_youtube.json"))["phan_cong"] if e.get("profile_id")}
    c = db_app.ket_noi()
    ds = [p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1 and split_enabled=1 "
                                  "and content_type='both' order by profile_id")]
    # 08/12 14:10: loai nick tung co video >= 10k view (nhom ngoi sao) — kenh cat khuc cua chung dang ra hit, khong doi
    hit = set()
    try:
        import dieu_tiet_bai as dtb
        vids, _ = dtb.video_gan(dtb.ngay_gan())
        hit = {q for q, v in vids.items() if max([a.get("play") or 0 for a in v] or [0]) >= 10000}
    except Exception: pass
    hit |= {x["pid"] for x in (jl(os.path.join(DA, "data", "thi_nghiem_3bai_0812.json"), {}) or {}).get("nick", [])}
    return [p for p in ds if p not in ban | bv | tn | hit and fl.get(p, 0) < 100 and "hoat hinh" not in (pc.get(p, {}).get("chu_de") or "")]


def bat_short(pid):
    import doi_kenh_2nick_0512 as m
    from mcp import may
    cf = may.json_tool("schedule_get", {"profile": pid})["config"]
    while m.gan_gio(cf["timeSlots"]): time.sleep(60)
    cf["contentType"] = "short"
    may.json_tool("schedule_save", {"profile": pid, "enabled": True, **{k: cf[k] for k in m.KHOA}})
    g = may.json_tool("schedule_get", {"profile": pid})["config"]
    return bool(g["enabled"]) and g["contentType"] == "short"


def main():
    ds = danh_sach()
    print(f"{len(ds)} nick cắt khúc video dài sẽ chuyển sang kênh Shorts: {ds}")
    if "--that" not in sys.argv: print("THỬ — thêm --that"); return
    kq = jl(KQ, {}) or {}
    for p in ds:
        if kq.get(str(p), {}).get("xong"): continue
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SC, "doi_kenh_1nick.py"), str(p), "--that",
                            "--ly-do", "đề xuất C 08/12: chuyển cắt khúc video dài sang Shorts"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
        out = r.stdout + r.stderr
        chon = (re.findall(r"→ chọn (\S+)", out) or [""])[-1]
        bat = bool(re.search(rf"{p} BẬT ok", out))
        ghi = "Đã ghi sổ" in out
        ly = ""
        if not bat and ghi and "CHƯA BẬT" in out:
            canh = (re.findall(r"⚠ (.*)", out) or [""])[-1]
            if re.fullmatch(r"\d+ video dài lọt", canh.strip()):
                bat = bat_short(p); ly = "bật tay ct=short (video dài lọt)"
            else: ly = "để TẮT: " + canh
        elif not ghi: ly = "không đổi: " + (out.strip().splitlines() or [""])[-1][:150]
        kq[str(p)] = {"kenh": chon, "bat": bat, "xong": ghi, "ghi_chu": ly, "luc": time.strftime("%Y-%m-%d %H:%M")}
        json.dump(kq, open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"#{p}: {chon or '-'} | {'BẬT' if bat else 'TẮT'} {ly}")
    print(f"XONG: đổi {sum(1 for v in kq.values() if v['xong'])}, bật {sum(1 for v in kq.values() if v['bat'])} / {len(ds)}")


if __name__ == "__main__":
    main()
