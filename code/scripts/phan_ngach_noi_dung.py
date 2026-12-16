"""PHAN NGACH THEO NOI DUNG THAT (07/12, nguoi dung: "test chu de lon, roi loc ngach nho; ngach win la ngach nho").
Moi nick -> chu de LON + NGACH NHO theo tieu de YouTube cac video da dang (data/kho_video/kho_video.jsonl), KHONG theo nhan gan kenh
(nhan cu sai nhieu: nick 'quan su' dang dang do an/ca canh). Chi doc. Ra data/nghien_cuu/ngach_noi_dung_<ddmm>.md/.json
    py -X utf8 scripts/phan_ngach_noi_dung.py
"""
import json, os, re, collections, statistics as st, datetime as dt, sys
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DD = dt.datetime.now().strftime("%d%m")
# chu de LON -> ngach NHO -> tu khoa (regex, chu thuong). Thu tu: ngach cu the truoc.
NGACH = {
 "quan su": {
  "doan tu / homecoming": r"homecoming|coming home|comes home|surprise[sd]? (his|her)|daddy|dad (comes|came)|reunion|fallen|final salute|rip ",
  "hai quan doi / drill sergeant": r"drill (sergeant|instructor)|barracks|recruit|boot ?camp|(prank|funny|comedy|😂).*(marine|army|military|soldier|platoon)|(marine|army|military|soldier|platoon).*(prank|funny|comedy|😂)",
  "may bay chien dau": r"jet|f-?(15|16|22|35)|b-?(1|2|52)|a-?10|raptor|stealth|bomber|airshow|air show|aircraft|fighter|helicopter|sr-71|c-130",
  "lich su WW2 / chien tranh cu": r"ww2|wwii|ww1|world war|vietnam war|korea|german|nazi|patton|d-day|sherman|1944|1941|history",
  "dac nhiem / seal / sas": r"\bseals?\b|\bsas\b|ranger|special forces|delta|green beret|sniper|operator",
  "duyet binh / huan luyen": r"parade|drill|training|discipline|march|synchron|bootcamp|confidence course",
  "vu khi / xe tang / ten lua": r"\btanks?\b|missile|weapon|\bguns?\b|rifle|artillery|m777|howitzer|drone|icbm|ciws|mortar",
  "hai quan / tau": r"navy|submarine|carrier|warship|destroyer|sailor|coast guard",
  "nu quan nhan": r"female soldier|women army|she (broke|pilots|didn)|her strength|queens of",
  "k9 quan doi": r"k9|military dog|working dog",
 },
 "do an": {
  "asmr nau an / pov": r"(asmr|\bpov\b).*(cook|food|eat|recipe)|(cook|food|eat|recipe).*(asmr|\bpov\b)",
  "banh / do ngot": r"cake|baking|bake|dessert|chocolate|cookie|pastry|sweet",
  "do an duong pho": r"street food|burger|fries|food truck",
  "bbq / thit nuong": r"bbq|smoke[dr]?|grill|brisket|steak",
  "cong thuc nhanh / an kieng": r"recipe|meal|keto|easy|minute|snack|lunch|dinner|potato|chicken",
 },
 "meo vat / thu cong": {
  "go / woodworking": r"wood|carv|lathe|epoxy|resin",
  "han / kim loai / ren": r"weld|metal|forg|blacksmith|knife|sword",
  "dung cu / gadget": r"\btools?\b|gadget|hack|grinder|\btips?\b",
  "nha nho / tiny house": r"tiny house|cottage|cabin|miniature (house|bamboo)|bamboo",
  "origami / giay / do choi": r"origami|paper|craft",
 },
 "sinh ton / thien nhien": {
  "bushcraft / sinh ton": r"bushcraft|survival|shelter|\bcamping|wild ?skills|primitive|forest",
  "ran / dong vat hoang da": r"snake|wild animal|crocodile|lion|shark",
 },
 "satisfying / don dep": {
  "rua tham / pressure wash": r"carpet|rug|pressure wash|power ?wash|clean",
  "cat dong luc / slime": r"kinetic sand|sand|slime|beads|asmr",
  "phuc hoi / restoration": r"restor|rust|repair|detailing",
 },
 "thu cung / dong vat": {
  "meo": r"\bcats?\b|kitten|meow|serval",
  "cho": r"\bdogs?\b|pupp|k9|canine",
  "cuu ho dong vat": r"rescue",
  "chim / vet": r"parrot|bird",
  "ca / be thuy sinh": r"betta|fish|aquarium|tank with",
  "trang trai": r"farm|goat|cow|chicken farm|tractor",
 },
 "xe / may moc": {
  "xe RC": r"\brc\b|remote control",
  "xe tai / may cong trinh": r"truck|diesel|tractor|excavator|crane|garbage",
  "o to / do xe": r"\bcars?\b|engine|detailing|supercar",
 },
 "nghe thuat / ve": {
  "in 3D": r"3d print|3dprint|bambu|printed",
  "ve tranh": r"draw|paint|sketch|\bart\b|calligraph",
  "dat set / dieu khac": r"clay|sculpt",
 },
 "ao thuat / mo hinh": {
  "mo hinh mini": r"miniature|diorama|\bmodels?\b",
  "ao thuat bai": r"magic|trick|card",
 },
 "hai / fail": {"fail / hai": r"\bfails?\b|try not to laugh|\boops\b"},
 "the hinh": {"tap luyen / gym": r"gym|workout|fitness|muscle|calisthenic|exercise"},
 "khoa hoc": {"thi nghiem / su that": r"experiment|science|fact|how does|why does"},
}

def phan(titles):
    dem = collections.Counter()
    for t in titles:
        t = t.lower()
        for lon, ng in NGACH.items():
            for nho, rx in ng.items():
                if re.search(rx, t): dem[(lon, nho)] += 1; break
    if not dem: return ("?", "?"), 0
    (k, n) = dem.most_common(1)[0]
    return k, n / max(len(titles), 1)

# CHI tieu de tu ngay gan kenh HIEN TAI (nick doi kenh thi bo video kenh cu)
gan = {e["profile_id"]: e.get("ngay_gan") or "" for e in json.load(open(os.path.join(DA, "data/kenh_youtube.json"), encoding="utf-8"))["phan_cong"]}
tit = collections.defaultdict(list)
for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    if r.get("yt_title") and (r.get("ngay") or "") >= gan.get(r["pid"], ""): tit[r["pid"]].append(r["yt_title"])
nick = json.load(open(os.path.join(DA, f"data/nghien_cuu/fl_don_bay_{DD}.json"), encoding="utf-8"))["nick"]
kq = []
for r in nick:
    (lon, nho), tl = phan(tit.get(r["pid"], []))
    kq.append({**r, "lon": lon, "nho": nho, "ty_le_khop": round(tl, 2), "so_tieu_de": len(tit.get(r["pid"], []))})
json.dump(kq, open(os.path.join(DA, f"data/nghien_cuu/ngach_noi_dung_{DD}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

cu = [x for x in kq if x["pid"] < 348 and x.get("tv") is not None]   # nick cu (lo moi 348+ nhieu yeu to nhieu)
med = lambda v: int(st.median(v)) if v else 0
out = [f"# Ngách theo NỘI DUNG THẬT — {DD[:2]}/{DD[2:]} (nick id<348, {len(cu)} nick; tương quan, chưa nhân quả)", "",
       "Mỗi nick xếp vào ngách theo tiêu đề video thật đã đăng (không theo nhãn gán kênh). fl = +fl/nick/ngày TB 7 ngày.", ""]
MAP = {"quan su": "quan su", "nau an": "do an", "meo vat": "meo vat / thu cong", "ren": "meo vat / thu cong", "thien nhien": "sinh ton / thien nhien",
       "satisfying": "satisfying / don dep", "thu cung": "thu cung / dong vat", "trang trai": "thu cung / dong vat", "xe": "xe / may moc",
       "ve": "nghe thuat / ve", "ao thuat": "ao thuat / mo hinh", "hai": "hai / fail", "the hinh": "the hinh", "khoa hoc": "khoa hoc"}
nhan = lambda c: next((v for k, v in MAP.items() if (c or "").startswith(k)), None)
sai = [x for x in cu if x["lon"] != "?" and x["ty_le_khop"] >= 0.5 and nhan(x["chu_de"]) and nhan(x["chu_de"]) != x["lon"]]
lon_g = collections.defaultdict(list)
for x in cu: lon_g[x["lon"]].append(x)
out += ["## Chủ đề LỚN", "| Chủ đề lớn | Nick | View TV | fl/ngày TB | fl/ngày TV |", "|---|---:|---:|---:|---:|"]
for lon, v in sorted(lon_g.items(), key=lambda t: -st.mean([x["fl"] or 0 for x in t[1]])):
    out.append(f"| {lon} | {len(v)} | {med([x['tv'] for x in v])} | {st.mean([x['fl'] or 0 for x in v]):.1f} | {st.median([x['fl'] or 0 for x in v]):.1f} |")
out += ["", "## Ngách NHỎ (≥2 nick)", "| Chủ đề lớn | Ngách | Nick | View TV | fl/ngày TB | Nick tốt nhất |", "|---|---|---:|---:|---:|---|"]
nho_g = collections.defaultdict(list)
for x in cu: nho_g[(x["lon"], x["nho"])].append(x)
for (lon, nho), v in sorted(nho_g.items(), key=lambda t: -st.mean([x["fl"] or 0 for x in t[1]])):
    if len(v) < 2: continue
    b = max(v, key=lambda x: x["fl"] or 0)
    out.append(f"| {lon} | {nho} | {len(v)} | {med([x['tv'] for x in v])} | {st.mean([x['fl'] or 0 for x in v]):.1f} | #{b['pid']} {b['fl'] or 0:.0f}/ngày |")
out += ["", f"## Nhãn chủ đề gán SAI so với nội dung thật: {len(sai)} nick",
        ", ".join(f"#{x['pid']} ({x['chu_de']} → thật: {x['lon']}/{x['nho']})" for x in sai[:40])]
open(os.path.join(DA, f"data/nghien_cuu/ngach_noi_dung_{DD}.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
