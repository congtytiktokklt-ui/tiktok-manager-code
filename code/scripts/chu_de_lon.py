"""CHU DE LON -> NGACH NHO (07/12/2026, nguoi dung: "test chu de lon 2 chu that rong, roi loc ngach nho; ngach win la ngach nho").
Bo phan loai DUNG CHUNG cho: chon kenh thi nghiem (gan_kenh_moi), so ket qua (so_ngach_chu_de_lon.py).
Phan loai theo TIEU DE that (mau kenh YouTube hoac tieu de video da dang), KHONG theo tu khoa tim (nhan cu sai ~10%).

    py -X utf8 scripts/chu_de_lon.py            # dem kenh trong kho theo chu de lon x ngach (chi doc)
    py -X utf8 scripts/chu_de_lon.py --chi-thieu  # chi in chu de lon dang thieu kenh cho thi nghiem

Ham chinh:
  phan_loai(titles) -> (lon, nho, ty_le)       ('?', '?', 0) neu khong ro
  tieng_anh(titles) -> (True/False, ty_le)     tieu de tieng Anh >= 70% (07/12: lot kenh Urdu/Hindi/Bo Dao Nha)
  kenh_thi_nghiem() -> list kenh kho (da_duyet) dung duoc cho thi nghiem: < 100k sub, nuoc noi tieng Anh, tieu de Anh,
                       co 'lon' + 'ngach'
"""
import collections, json, os, re, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)

# Thu tu QUAN TRONG: chu de cu the dat truoc (thuy sinh truoc thu cung, may cong trinh o nha cua truoc xe).
# Moi ngach: regex chu thuong tren tieu de. Ngach trong 1 chu de: cu the truoc, chung chung sau.
CHU_DE_LON = {
 "thuy sinh": {
  "ca betta": r"betta",
  "be thuy sinh / aquascape": r"aquascap|planted tank|nano tank|aquarium|fish ?tank",
  "tom / oc canh": r"shrimp|snail",
  "ho ca koi": r"\bkoi\b|\bponds?\b",
  "ca bien / san ho": r"reef|coral|saltwater|clownfish",
  "ca canh chung": r"guppy|cichlid|goldfish|pleco|fish ?room|pet fish|axolotl|oscar fish|arowana",
 },
 "quan su": {
  "doan tu / homecoming": r"homecoming|coming home|comes home|surprise[sd]? (his|her)|reunion|final salute",
  "hai quan doi / drill sergeant": r"drill (sergeant|instructor)|barracks|recruits?\b|boot ?camp",
  "may bay chien dau": r"\bjets?\b|f-?(15|16|18|22|35)\b|b-?(1|2|52)\b|a-?10\b|raptor|stealth|bomber|airshow|air show|fighter|military helicopter|sr-71|c-130|pilot",
  "dac nhiem / seal / sas": r"\bseals?\b|\bsas\b|rangers?\b|special forces|delta force|green beret|sniper|operators?\b",
  "hai quan / tau chien": r"\bnavy\b|submarine|aircraft carrier|warship|destroyer|sailors?\b|coast guard|battleship",
  "vu khi / xe tang": r"\btanks?\b|missile|weapon|\bguns?\b|rifle|artillery|howitzer|icbm|ciws|mortar|abrams",
  "duyet binh / huan luyen": r"parade|training|discipline|march|synchron|honor guard",
  "quan doi chung": r"military|army|soldier|marines?\b|troops|veteran|\bwar\b",
 },
 "lich su": {
  "nguoi tien su / co dai": r"early humans|prehistoric|caveman|cave ?men|stone age|ice age|ancient humans|first humans",
  "ai cap / la ma / co dai": r"egypt|pharaoh|pyramid|roman|rome\b|greek|sparta|viking|aztec|maya|mesopotamia|ancient",
  "trung co / hiep si / vua": r"medieval|knights?\b|castle|kings?\b|queens?\b|royal|emperor|dynasty|empire",
  "lich su My / mien tay": r"wild west|cowboy|civil war|american history|founding fathers|1800s|pioneer",
  "anh xua / the gioi xua": r"old photos?|vintage|colori[sz]ed|1900s|19[0-9]0s|rare footage|historical footage|back then|in the past",
  "bi an lich su": r"mystery|mysterious|lost (city|civilization)|unsolved|secret history|history",
 },
 "the thao": {
  "trick shot": r"trick ?shots?|impossible shot",
  "bong ro": r"basketball|dunk|\bnba\b|hoops",
  "golf": r"\bgolf",
  "vo / boxing": r"boxing|martial arts|karate|kung fu|taekwondo|\bmma\b|jiu ?jitsu|muay thai|self defen[cs]e",
  "skate / bmx / parkour": r"skate|bmx|parkour|scooter|freerun",
  "the thao mao hiem": r"surf|\bski(ing)?\b|snowboard|climb|base jump|skydiv|wingsuit|extreme sport",
  "bong chay / bong bau duc": r"baseball|softball|american football|\bnfl\b|quarterback",
  "the thao chung": r"\bsports?\b|athlete|bowling|tennis|pickleball|ping ?pong|volleyball|archery|track and field",
 },
 "du lich": {
  "khach san / bay / hang sang": r"hotel|resort|first class|business class|flight|airport|airline|cruise|luxury",
  "van life / road trip": r"van ?life|road ?trip|\brv\b|camper",
  "canh dep / dia danh": r"waterfall|mountains?\b|beach|island|national park|canyon|lake|views?\b|scenic|landmark",
  "thanh pho / dao pho": r"\bcity\b|cities|walking tour|downtown|streets? of|tokyo|new york|paris|london|dubai",
  "van hoa / dat nuoc": r"culture|countr(y|ies)|tradition|\blocals?\b|village|tribe",
  "du lich chung": r"travel|\btrip\b|\bvisit(ing|ed)?\b|\bexplor(e|ing)\b|\btour\b|vacation|abroad|backpack",
 },
 "nha cua / xay dung": {
  "may cong trinh": r"excavator|bulldozer|crane|backhoe|skid ?steer|dump truck|heavy equipment",
  "xay nha / cong truong": r"build(ing)? (a|my|the|our) (house|home)|construction|concrete|foundation|framing|brick|bricklay|roof(ing)?\b|plaster|tiling|\btiles?\b",
  "cai tao / renovation": r"renovat|remodel|makeover|before and after|restor(e|ing) (a|an|the|old) (house|home)|transformation|fixer",
  "noi that / trang tri": r"interior|decor|furniture|living room|bedroom|kitchen (design|remodel)|cozy",
  "nha dep / tour nha": r"house tour|home tour|mansion|tiny house|cabin|dream home|modern house",
  "san vuon / bai co": r"garden|lawn|landscap|mowing|backyard|yard",
 },
 "sinh ton / cau ca": {
  "cau ca": r"fishing|catch and cook|\bbass\b|trout|catfish|angler|spearfish|\bfish(ed)?\b",
  "bushcraft / sinh ton": r"bushcraft|survival|shelter|primitive|wild ?skills|off ?grid|fire starting",
  "cam trai": r"camping|\bcamp\b|tent|hammock|overnight",
  "dong vat hoang da": r"wildlife|snake|crocodile|alligator|\bbear\b|deer|wild animal|trail cam",
  "tim kho bau / do kim loai": r"metal detect|treasure|beachcomb|magnet fishing|found (a|an|this)",
  "rung / thien nhien": r"forest|woods|nature|wild|creek|river",
 },
 "thu cung": {
  "meo": r"\bcats?\b|kitt(en|y)|meow|serval",
  "cho": r"\bdogs?\b|pupp|canine|golden retriever|husky|german shepherd|pitbull",
  "cuu ho dong vat": r"rescue",
  "chim / vet": r"parrot|\bbirds?\b|cockatoo|macaw",
  "bo sat": r"reptile|gecko|lizard|tortoise|turtle|bearded dragon|python",
  "trang trai": r"\bfarm|goats?\b|cows?\b|backyard chickens|chicken coop|\bhens?\b|horses?\b|sheep|piglets?\b|ducklings?",
  "dong vat chung": r"animals?\b|\bpets?\b|capybara|hamster|bunny|rabbit",
 },
 "do an": {
  "asmr nau an / pov": r"(asmr|\bpov\b).*(cook|food|eat|recipe)|(cook|food|eat|recipe).*(asmr|\bpov\b)",
  "an thu / review": r"mukbang|taste test|food review|trying (every|the|all)|rating|eating (the|every|all)",
  "banh / do ngot": r"cake|baking|\bbake|dessert|chocolate|cookie|pastry|sweets?\b|donut|ice cream",
  "do an duong pho": r"street food|burger|fries|food truck|hot dog",
  "bbq / thit nuong": r"bbq|smoke[dr]?\b|grill|brisket|steak|ribs",
  "cong thuc nhanh": r"recipe|meals?|keto|snack|lunch|dinner|breakfast|potato|chicken|pasta|pizza|cook(ing)?",
 },
 "nghe thuat / thu cong": {
  "in 3D": r"3d print|3dprint|bambu|printed",
  "ren / kim loai": r"forg(e|ing)|blacksmith|knife making|sword|weld|metal ?work|casting|molten",
  "go / dieu khac go": r"wood|carv|lathe|epoxy|resin",
  "dat set / gom": r"clay|pottery|ceramic|sculpt",
  "ve tranh": r"draw|paint|sketch|\bart\b|calligraph|portrait|mural",
  "theu / dan / may": r"crochet|knit|sew|embroider|quilt",
  "origami / giay": r"origami|paper",
  "lam mong / nail art": r"nail ?art|manicure|\bnails\b",
 },
 "meo vat / DIY": {
  "meo nha bep": r"kitchen (hack|tip|trick)|cooking hack|food hack",
  "dung cu / gadget": r"\btools?\b|gadget|grinder|drill\b|invention",
  "sua chua / tu lam": r"\bfix(ing)?\b|repair|\bdiy\b|homemade|how to make",
  "meo song": r"hacks?\b|\btips?\b|tricks?\b|genius|life ?hack|clever|useful",
 },
 "xe / may moc": {
  "xe RC": r"\brc\b|remote control",
  "xe tai / may keo": r"truck|diesel|tractor|semi\b|18 wheeler|garbage",
  "xe may / dirt bike": r"motorcycle|motorbike|dirt ?bike|\batv\b|harley|sport ?bike",
  "may moc / nha may": r"machine|factory|how it'?s made|hydraulic|press\b|cnc|engine",
  "o to / do xe": r"\bcars?\b|supercar|lamborghini|ferrari|mustang|corvette|detailing|drift|muscle car|tesla",
 },
 "satisfying": {
  "rua tham / pressure wash": r"carpet|rug|pressure wash|power ?wash",
  "cat dong luc / slime": r"kinetic sand|\bsand\b|slime|beads",
  "phuc hoi / restoration": r"restor|rust|refurbish",
  "don dep / ve sinh": r"clean|deep clean|organiz|decluttering|wash",
  "cat / thai / ep": r"cutting|slicing|crush|hydraulic press|shredd|soap",
  "satisfying chung": r"satisf|asmr|relax|perfect fit",
 },
 "khoa hoc / su that": {
  "vu tru / thien van": r"space|planet|nasa|galaxy|universe|\bstars?\b|astronaut|\bmoon\b|\bmars\b|black hole",
  "co the nguoi": r"human body|brain|\bheart\b|blood|skin|sleep|your body",
  "thi nghiem": r"experiment|science|chemistry|physics|reaction",
  "what if / gia thuyet": r"what if|what would happen|could you",
  "su that thu vi": r"facts?\b|did you know|why (do|does|is|are)|how (do|does)|explained",
 },
 "hai": {
  "fail": r"\bfails?\b|try not to laugh|\boops\b|gone wrong",
  "skit / hai kich": r"skit|comedy|sketch|when your|when you|\bpov\b|be like",
  "meme / phan ung": r"meme|reaction|react",
  "hai chung": r"funny|hilarious|laugh|😂|🤣|lol\b",
 },
}
# Chu de LON cua thi nghiem (07/12) — 15 chu de. Ten tieng Viet de in bao cao.
TEN_VN = {"thuy sinh": "thủy sinh", "quan su": "quân sự", "lich su": "lịch sử", "the thao": "thể thao", "du lich": "du lịch",
          "nha cua / xay dung": "nhà cửa/xây dựng", "sinh ton / cau ca": "sinh tồn/câu cá", "thu cung": "thú cưng", "do an": "đồ ăn",
          "nghe thuat / thu cong": "nghệ thuật/thủ công", "meo vat / DIY": "mẹo vặt/DIY", "xe / may moc": "xe/máy móc",
          "satisfying": "satisfying", "khoa hoc / su that": "khoa học/sự thật", "hai": "hài"}
_RX = {lon: [(nho, re.compile(rx, re.I)) for nho, rx in ng.items()] for lon, ng in CHU_DE_LON.items()}


def phan_loai(titles, nguong=0.34):
    """Tieu de -> (lon, nho, ty_le khop cua lon). Moi tieu de tinh cho NGACH DAU TIEN khop trong CHU DE DAU TIEN khop.
    Chon chu de lon nhieu tieu de nhat; ty le < nguong -> ('?', '?', ty_le)."""
    titles = [t for t in titles if t]
    if not titles: return "?", "?", 0.0
    dem_lon, dem_nho = collections.Counter(), collections.Counter()
    for t in titles:
        for lon, ds in _RX.items():
            nho = next((n for n, rx in ds if rx.search(t)), None)
            if nho: dem_lon[lon] += 1; dem_nho[(lon, nho)] += 1; break
    if not dem_lon: return "?", "?", 0.0
    lon, n = dem_lon.most_common(1)[0]
    tl = n / len(titles)
    if tl < nguong: return "?", "?", round(tl, 2)
    # ngach: nho nhieu nhat trong lon; neu ngach "chung" hoa voi ngach cu the -> chon ngach cu the
    ung = sorted(((c, not k[1].endswith("chung"), k[1]) for k, c in dem_nho.items() if k[0] == lon), reverse=True)
    return lon, ung[0][2], round(tl, 2)


# ---------- bo loc tieng Anh theo tieu de ----------
_EN = set("the a an to of and in is are you your how why what this that my with for on it i when was were who which can will "
          "most every never best first new man woman his her they we do does did make made from into out".split())
_LA = set("que de do da dos das nao não com um uma para os as el la los las y en con por es su del al se lo esto como "
          "hai ka ki ke kya sab nahi nhi aur se ko ne kaise kar raha rahi ho ye wo mein bhi ap aap tha "
          "yang dan ini itu ng sa mga ang di ke dari untuk".split())
_HASHTAG = re.compile(r"[#@]\S+|https?://\S+")


def tieu_de_anh(t):
    t = _HASHTAG.sub(" ", t or "")
    chu = [c for c in t if c.isalpha()]
    if not chu: return None                                        # chi emoji/hashtag -> khong tinh
    if sum(1 for c in chu if ord(c) > 0x24F) / len(chu) > 0.15: return False   # chu Hindi/Urdu/Arab/Han...
    if re.search(r"[ãõçáéíóúâêôà]", t.lower()) and not re.search(r"\b(the|and|you)\b", t.lower()): return False
    tu = re.findall(r"[a-zA-ZÀ-ɏ']+", t.lower())
    en, la = sum(1 for w in tu if w in _EN), sum(1 for w in tu if w in _LA)
    if en == 0 and la == 0: return True                            # tieu de ngan kieu "Satisfying Rug Wash" -> coi nhu Anh
    return en > la


_HINDI = set("hai kya nahi nhi aur kaise raha rahi mein bhi aap tha dekh dekho dekhkar jaoge kaam bhai wala wali sab ye wo karo kar ho "
             "hua gaya ji yaar kitna kaisa".split())
_NUOC_KHAC = re.compile(r"turk(ey|ish)|pakistan|india|bangladesh|azerbaijan|iran|nepal|sri lanka|indonesia|brazil|russia", re.I)


def tieu_de_hindi(t):
    """07/12: tieu de chu Latin nhung la tieng Hindi/Urdu (vd 'Ye JCB Kaam Dekhkar Hairaan Ho Jaoge') — >= 2 tu Hindi."""
    return sum(1 for w in re.findall(r"[a-z]+", _HASHTAG.sub(" ", t or "").lower()) if w in _HINDI) >= 2


def tieng_anh(titles, nguong=0.7):
    """(True/False, ty le). Sai neu: < nguong tieu de tieng Anh, CO tieu de Hindi/Urdu chu Latin, hoac >= 1/2 tieu de noi ve
    nuoc khong noi tieng Anh (vd 'Turkey Military Force' — khan gia nuoc do, khong phai My)."""
    titles = titles or []
    if any(tieu_de_hindi(t) for t in titles): return False, 0.0
    if titles and sum(1 for t in titles if _NUOC_KHAC.search(t)) >= max(2, len(titles) / 2): return False, 0.0
    kq = [x for x in (tieu_de_anh(t) for t in titles) if x is not None]
    if not kq: return False, 0.0
    tl = sum(kq) / len(kq)
    return tl >= nguong, round(tl, 2)


NUOC_ANH = {None, "", "united states", "united kingdom", "canada", "australia", "new zealand", "ireland"}
SUB_TOI_DA = 100_000


def kenh_thi_nghiem(ds=None):
    """Kenh trong kho (da_duyet: qua bo loc tu dong, chua nam trong lich app/may khac) dung cho thi nghiem chu de lon:
    < 100k sub, nuoc noi tieng Anh (hoac chua biet), >= 70% tieu de mau la tieng Anh, phan loai ra chu de lon.
    Them truong 'lon', 'ngach', 'khop'."""
    if ds is None:
        import kho_kenh
        ds = kho_kenh.da_duyet()
    ra = []
    for k in ds:
        if (k.get("sub") or 0) >= SUB_TOI_DA: continue
        if (k.get("quoc_gia") or "").lower() not in NUOC_ANH: continue
        mau = k.get("mau") or []
        if not tieng_anh(mau)[0]: continue
        lon, nho, tl = phan_loai(mau)
        if lon == "?": continue
        ra.append({**k, "lon": lon, "ngach": nho, "khop": tl})
    return ra


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ds = kenh_thi_nghiem()
    g = collections.defaultdict(collections.Counter)
    for k in ds: g[k["lon"]][k["ngach"]] += 1
    print(f"Kênh dùng được cho thí nghiệm (<100k sub, tiếng Anh, rõ chủ đề): {len(ds)}")
    for lon in CHU_DE_LON:
        n = sum(g[lon].values())
        if "--chi-thieu" in sys.argv and n >= 10: continue
        print(f"  {TEN_VN[lon]:22s} {n:4d} kênh, {len(g[lon])} ngách: " + ", ".join(f"{a} {b}" for a, b in g[lon].most_common()))
