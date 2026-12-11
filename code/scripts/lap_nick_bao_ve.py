"""LAP DANH SACH NICK NGON — CAM DOI KENH (07/12, nguoi dung: "may nick dang lam ngon co chu de dung doi").
Nick NGON (bat ky 1 dieu kien, chi nick da qua >= 3 lan quet / 48h):
  - +fl/ngay (TB 7 ngay) >= 5, HOAC
  - tong fl >= 100, HOAC
  - view trung vi video >= 24h >= 1000.
Nick da vao danh sach thi GIU (khong tu go) tru khi chet (nick_chet) — nguoi dung go tay.
Ra data/nick_bao_ve.json. Chan doi kenh o tool_profile/bao_ve_kenh.py. Chay sau fl_don_bay trong buoi_sang.
    py -X utf8 scripts/lap_nick_bao_ve.py
"""
import json, os, glob, datetime as dt, sys
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(DA, "data", "nick_bao_ve.json")
fb = sorted(glob.glob(os.path.join(DA, "data/nghien_cuu/fl_don_bay_[0-9]*.json")), key=os.path.getmtime)[-1]  # 11/12: bo fl_don_bay_moi_nhat.json (ban web, khong co "nick")
nick = json.load(open(fb, encoding="utf-8"))["nick"]
# tong fl tu file quet moi nhat
q = sorted(glob.glob(os.path.join(DA, "data/sheet_tt_us/quet_*.jsonl")), key=os.path.getmtime)[-1]
fl = {}
for l in open(q, encoding="utf-8"):
    try: r = json.loads(l)
    except ValueError: continue
    if r.get("fl") is not None: fl[r["pid"]] = r["fl"]
cu = json.load(open(TEP, encoding="utf-8")) if os.path.exists(TEP) else {"nick": {}}
try: chet = {int(k) for k in json.load(open(os.path.join(DA, "data/nick_chet/trang_thai.json"), encoding="utf-8"))}
except (OSError, ValueError): chet = set()
moi = {}
for r in nick:
    p = r["pid"]; ly = []
    if (r.get("fl") or 0) >= 5: ly.append(f"+{r['fl']:.1f} fl/ngày")
    if fl.get(p, 0) >= 100: ly.append(f"{fl[p]} fl")
    if (r.get("tv") or 0) >= 1000: ly.append(f"view TV {r['tv']}")
    if ly: moi[str(p)] = {"ly_do": ", ".join(ly), "chu_de": r.get("chu_de"), "kenh": r.get("kenh"), "tu": dt.date.today().isoformat()}
giu = {k: v for k, v in cu.get("nick", {}).items() if k not in moi and int(k) not in chet}
tat_ca = {**giu, **moi}
json.dump({"cap_nhat": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "nguon": [os.path.basename(fb), os.path.basename(q)],
           "nick": dict(sorted(tat_ca.items(), key=lambda t: int(t[0])))}, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"Nick ngon (cấm đổi kênh): {len(tat_ca)} (mới tính {len(moi)}, giữ từ trước {len(giu)}) -> {TEP}")
