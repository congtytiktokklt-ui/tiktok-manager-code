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
# 08/12 nguoi dung: "chu de manufacturing hay, nghien cuu" -> "co, lam di" (them vao thi nghiem chu de lon, chi nick moi).
# Dat DAU danh sach nhung moi ngach (tru cnc) BAT BUOC co dau hieu nha may (_NM) -> khong cuop tieu de cua chu de khac
# (ren thu cong / do an / satisfying khong co chu factory/manufacturing van o cho cu).
_NM = (r"factor(y|ies)|manufactur|how (it'?s|they'?re|it is|they are) made|\bhow\b.{0,50}\b(is|are) made\b|making process"
       r"|production (line|process)|mass[- ]produc|assembly line|industrial process|processing plant|\bfoundry")
CHU_DE_LON = {
 "nha may / san xuat": {
  "thuc pham nha may": rf"^(?=.*(?:{_NM})).*(food|snack|cand(y|ies)|chocolate|noodle|bread|biscuit|cookie|chips|sauce|juice|drink|bottled water"
                       r"|milk|cheese|ice cream|sugar|\btea\b|coffee|\bmeat|sausage|seafood|\bfish|lobster|\brice\b|flour|cake|potato|powder"
                       r"|\boil\b|honey|beer|soda|seaweed|tofu|\beggs?\b)",
  "ren / duc cong nghiep": rf"^(?=.*(?:{_NM})).*(forg|\bcast(ing)?\b|molten|steel|metal|alumin|\biron\b|copper|brass|billet)"
                           r"|hot forging|die forging|forging press|industrial forging|\bfoundry",
  "cnc / gia cong": r"\bcnc\b|machining|injection mold|milling machine|metal stamping|press brake|5[- ]axis",
  "nha may chung": _NM,
 },
 "thuy sinh": {
  "ca betta": r"\bbetta",
  "be thuy sinh / aquascape": r"aquascap|planted tank|nano tank|aquarium|fish ?tank",
  "tom / oc canh": r"shrimp tank|cherry shrimp|shrimp colony|\bsnails?\b",
  "ho ca koi": r"\bkoi\b|\bponds?\b",
  "ca bien / san ho": r"\breef\b|\bcoral|saltwater tank|clownfish",
  "ca canh chung": r"guppy|cichlid|goldfish|\bpleco|fish ?room|pet fish|axolotl|oscar fish|arowana",
 },
 "quan su": {
  "doan tu / homecoming": r"homecoming|coming home|comes home|surprise[sd]? (his|her)|reunion|final salute",
  "hai quan doi / drill sergeant": r"drill (sergeant|instructor)|barracks|\brecruits?\b|boot ?camp",
  "may bay chien dau": r"\bjets?\b|\bf-?(15|16|18|22|35)\b|\bb-?(1|2|52)\b|\ba-?10\b|raptor|stealth|bomber|airshow|air show|\bfighter (jet|pilot|plane)|military helicopter|sr-71|c-130|fighter pilot",
  "dac nhiem / seal / sas": r"navy seals?|\bsas\b|army rangers?|special forces|delta force|green beret|\bsniper",
  "hai quan / tau chien": r"\bnavy\b|submarine|aircraft carrier|warship|destroyer|\bsailors?\b|coast guard|battleship",
  "vu khi / xe tang": r"\btanks?\b|missile|weapon|\bguns?\b|\brifles?\b|artillery|howitzer|\bicbm|\bciws|\bmortar|abrams",
  "duyet binh / huan luyen": r"military parade|\bparade|military training|basic training|army training|honor guard|synchroni[sz]ed (march|drill)",
  "quan doi chung": r"military|\barmy\b|soldier|\bmarines?\b|\btroops\b|veteran|\bwar\b",
 },
 "lich su": {
  "nguoi tien su / co dai": r"early humans|prehistoric|caveman|cave ?men|stone age|ice age|ancient humans|first humans",
  "ai cap / la ma / co dai": r"egypt|pharaoh|pyramid|\broman\b|\brome\b|\bgreek|sparta|\bvikings?\b|aztec|\bmaya\b|mesopotamia|\bancient\b",
  "trung co / hiep si / vua": r"medieval|\bknights?\b|\bcastles?\b|\bkings?\b|\bqueens?\b|\broyal\b|\bemperor|dynasty|\bempire\b",
  "lich su My / mien tay": r"wild west|\bcowboys?\b|civil war|american history|founding fathers|1800s|\bpioneers?\b",
  "anh xua / the gioi xua": r"old photos?|colori[sz]ed|\b1[89][0-9]0s\b|rare footage|historical footage",
  "bi an lich su": r"lost (city|civilization)|unsolved|secret history|\bhistory\b|historical|archaeolog",
 },
 "the thao": {
  "trick shot": r"trick ?shots?|impossible shot",
  "bong ro": r"basketball|\bdunks?\b|\bhoops\b",
  "golf": r"\bgolf",
  "vo / boxing": r"\bboxing|martial arts|karate|kung fu|taekwondo|\bmma\b|jiu ?jitsu|muay thai|self defen[cs]e",
  "skate / bmx / parkour": r"\bskat(e|ing|eboard)|\bbmx\b|parkour|\bscooter|freerun",
  "the thao mao hiem": r"\bsurf(ing|er)?\b|\bski(ing)?\b|snowboard|rock climb|base jump|skydiv|wingsuit|extreme sports?",
  "bong chay / bong bau duc": r"baseball|softball|american football|quarterback",
  "the thao chung": r"\bsports?\b|athlete|\bbowling|\btennis|pickleball|ping ?pong|volleyball|archery|track and field",
 },
 # 14/12 nguoi dung: "danh gia sai chu de nhieu, nhat la 681" — #681 bi gan 'du lich' nhung noi dung that = van/nha nho
 # am cung, cai tao noi that (+995 fl/ngay). Tach chu de rieng, dat TRUOC du lich + nha cua de khong bi cuop.
 # 14/12 chieu (nguoi dung): #681 KHONG phai noi that nha nho ma la XE: xe/van nho bien thanh nha am cung, ngu dem/cam trai trong xe.
 "xe nho / cam trai trong xe": {
  "xe nho thanh nha am cung": r"(tiny|mini|small|smallest|cute|cutest|electric|pink)\b.{0,20}\b(car|cars|van|camper)\b.{0,30}\b(home|house|bedroom|interior|camper)|car (interior|home|camper)|(car|van) turned into|micro ?camper|tiny ?camper",
  "cam trai trong xe": r"car ?camping|van ?camping|camping in (a|the|my)? ?(tiny |small |mini )?(van|car)|(sleep|sleeping|night|living) (in|inside) (a|the|my|this) (tiny |small |mini )?(car|van)|(rain|snow|storm)\b.{0,30}\b(car|van)\b",
  "van / camper am cung": r"(tiny|mini|cozy|coziest|small|smallest|camping|camper|snow)\b.{0,25}\b(van|camper|caravan|rv)\b|camper ?van|van (build|conversion|makeover|tour|camping)|van ?life",
 },
 "noi that / nha nho": {
  "nha nho / tiny house": r"tiny (house|home|cabin|room|apartment)|\bcabin build|container (house|home)|small (house|apartment|space)",
  "cai tao phong / makeover": r"(room|bedroom|kitchen|bathroom|apartment|home|house|van) (makeover|transformation|redesign|glow ?up)|renovat|remodel|before (and|&) after|fixer ?upper|extreme makeover",
  "noi that / trang tri": r"interior|home decor|room decor|\bdecor(ating)?\b|furniture|living room|bedroom|space[- ]saving|\bcozy\b|aesthetic room|organi[sz]ation idea",
  "nha dep / tour nha": r"house tour|home tour|room tour|mansion|dream (house|home)|modern house|luxury (home|house|villa)",
 },
 "me va be": {
  "bau bi / sinh con": r"pregnan|maternity|giving birth|\bbirth (story|vlog)|labor and delivery|gender reveal|baby bump|trimester",
  "em be / so sinh": r"\bnewborns?\b|\binfants?\b|\bbab(y|ies)\b(?!.{0,15}(goat|elephant|monkey|animal|panda|otter|bear|deer|cat|dog|duck|chick|bird|shark|turtle|hippo|lion|tiger|cow|pig|horse|seal|squirrel|raccoon|fox|gorilla|orangutan|kangaroo|koala|sloth|capybara|giraffe|zebra|rhino|wolf|whale|dolphin|penguin|owl|eagle|bunny|rabbit|hamster|kitten|puppy|camel|bat|crocodile|snake))",
  "nuoi day con / parenting": r"parenting|\bmom (hack|life|tip)|\bmommy\b|motherhood|\btoddlers?\b|\bmy (son|daughter|kids)\b|dad life|\bnanny\b|breastfeed",
  "do dung em be": r"stroller|\bdiapers?\b|nursery (room|decor|tour|ideas|makeover)|baby (product|gear|gadget|must)",
 },
 "du lich": {
  "khach san / bay / hang sang": r"\bhotel|\bresort\b|first class|business class|\bflights?\b|airport|airline|cruise ship|luxury (hotel|trip|travel|suite)",
  "van life / road trip": r"van ?life|road ?trip|\brv\b|\bcamper ?van",
  "canh dep / dia danh": r"waterfall|\bmountains?\b|\bbeach(es)?\b|\bisland|national park|\bcanyon|\blakes?\b|\bviews?\b|scenic|landmark",
  "thanh pho / dao pho": r"\bcity\b|\bcities\b|walking tour|downtown|streets of|tokyo|new york|\bparis\b|london|dubai",
  "van hoa / dat nuoc": r"\bcultures?\b|\bcountr(y|ies)\b|traditions?\b|\blocals\b|\bvillages?\b|\btribes?\b",
  "du lich chung": r"\btravel|\btrip\b|\bvisit(ing|ed)?\b|\bexplor(e|ing)\b|\btour\b|vacation|abroad|backpacking",
 },
 "nha cua / xay dung": {
  "may cong trinh": r"excavator|bulldozer|\bcranes?\b|backhoe|skid ?steer|dump truck|heavy equipment|\bjcb\b",
  "xay nha / cong truong": r"build(ing)? (a|my|the|our) (house|home)|construction|\bconcrete|framing|bricklay|\bbricks?\b|\broof(ing)?\b|plaster|\btil(e|es|ing)\b|drywall",
  "cai tao / renovation": r"renovat|remodel|home makeover|room makeover|fixer ?upper",
  "noi that / trang tri": r"interior|home decor|room decor|furniture|living room|bedroom",
  "nha dep / tour nha": r"house tour|home tour|mansion|tiny (house|home)|\bcabin build|dream (house|home)|modern house",
  "san vuon / bai co": r"\bgarden|\blawn|landscap|mowing|yard work",
 },
 "sinh ton / cau ca": {
  "cau ca": r"fishing|catch and cook|\bbass\b|\btrout|catfish|angler|spearfish|\bfish(ed)?\b|\bcarp\b",
  "bushcraft / sinh ton": r"bushcraft|survival|\bshelter|primitive|wild ?skills|off ?grid|fire starting",
  "cam trai": r"camping|\bcamp\b|\btents?\b|hammock|overnight",
  "dong vat hoang da": r"wildlife|\bsnakes?\b|crocodile|alligator|\bbears?\b|\bdeer\b|wild animals?|trail cam",
  "tim kho bau / do kim loai": r"metal detect|treasure|beachcomb|magnet fishing",
  "rung / thien nhien": r"\bforest|\bwoods\b|\bnature\b|\bwild\b|\bcreek|\briver",
 },
 "thu cung": {
  "meo": r"\bcats?\b|\bkitt(en|ens|y)\b|\bmeow|serval",
  "cho": r"\bdogs?\b|\bpupp(y|ies)|canine|golden retriever|husky|german shepherd|pitbull",
  "cuu ho dong vat": r"\brescue",
  "chim / vet": r"\bparrots?\b|\bbirds?\b|cockatoo|macaw",
  "bo sat": r"reptile|\bgecko|\blizard|tortoise|\bturtle|bearded dragon|\bpython",
  "trang trai": r"\bfarm|\bgoats?\b|\bcows?\b|backyard chickens|chicken coop|\bhens?\b|\bhorses?\b|\bsheep\b|piglets?\b|ducklings?",
  "dong vat chung": r"\banimals?\b|\bpets?\b|capybara|hamster|\bbunny|\brabbits?\b",
 },
 "do an": {
  "asmr nau an / pov": r"(asmr|\bpov\b).*(cook|food|eat|recipe)|(cook|food|eat|recipe).*(asmr|\bpov\b)",
  "an thu / review": r"mukbang|taste test|food review|trying (every|the|all)|eating (the|every|all)",
  "banh / do ngot": r"\bcakes?\b|baking|\bbake|dessert|chocolate|cookies?\b|pastry|\bsweets?\b|donut|ice cream|cheesecake|sorbet|sundae",
  "do an duong pho": r"street food|burgers?\b|\bfries\b|food truck|hot dog|kebab|tacos?\b",
  "bbq / thit nuong": r"\bbbq|smoked|\bsmoker|\bgrill|brisket|\bsteak|\bribs\b",
  "cong thuc nhanh": r"recipe|\bmeals?\b|keto|\bsnack|\blunch|\bdinner|breakfast|potato|chicken|pasta|pizza|\bcook(ing)?\b|\bsoup|sandwich|shrimp|cheese",
 },
 "nghe thuat / thu cong": {
  "in 3D": r"3d print|3dprint|bambu",
  "ren / kim loai": r"\bforg(e|ed|ing)\b|blacksmith|knife making|\bswords?\b|\bweld|metal ?work|metal casting|molten",
  "go / dieu khac go": r"\bwood|\bcarv(e|ed|ing)|\blathe\b|epoxy|\bresin",
  "dat set / gom": r"\bclay\b|pottery|ceramic|sculpt",
  "ve tranh": r"\bdraw(ing|s)?\b|\bpaint(ing)?\b|sketching|sketchbook|\bart\b|calligraph|portrait|mural",
  "theu / dan / may": r"crochet|\bknit|\bsew(ing)?\b|embroider|quilt",
  "origami / giay": r"origami|\bpaper\b",
  "lam mong / nail art": r"nail ?art|manicure|\bnails\b",
 },
 "meo vat / DIY": {
  "meo nha bep": r"kitchen (hack|tip|trick)|cooking hack|food hack",
  "dung cu / gadget": r"\btools?\b|gadget|grinder|\bdrill\b|invention",
  "sua chua / tu lam": r"\bfix(ing)?\b|\brepair|\bdiy\b|homemade|how to make",
  "meo song": r"\bhacks?\b|\btips?\b|\btricks?\b|genius|life ?hack|clever|useful",
 },
 "xe / may moc": {
  "xe RC": r"\brc\b|remote control",
  "xe tai / may keo": r"\btrucks?\b|diesel|tractor|\bsemi\b|18 wheeler|garbage truck",
  "xe may / dirt bike": r"motorcycle|motorbike|dirt ?bike|\batv\b|harley|sport ?bike",
  "may moc / nha may": r"\bmachines?\b|factory|how it'?s made|hydraulic|\bcnc\b|\bengines?\b",
  "o to / do xe": r"\bcars?\b|supercar|lamborghini|ferrari|mustang|corvette|detailing|\bdrift|muscle car|tesla",
 },
 "satisfying": {
  "rua tham / pressure wash": r"\bcarpet|\brugs?\b|pressure wash|power ?wash",
  "cat dong luc / slime": r"kinetic sand|\bsand\b|\bslime|\bbeads\b",
  "phuc hoi / restoration": r"restor|\brust|refurbish",
  "don dep / ve sinh": r"\bclean|organiz|declutter|\bwash",
  "cat / thai / ep": r"\bcutting\b|slicing|\bcrush|hydraulic press|shredd|\bsoap\b",
  "satisfying chung": r"satisf|\basmr\b|relaxing|perfect fit",
 },
 "khoa hoc / su that": {
  "vu tru / thien van": r"\bspace\b|\bplanets?\b|\bnasa\b|galaxy|universe|astronaut|\bmoon\b|\bmars\b|black hole",
  "co the nguoi": r"human body|\bbrain\b|\bheart\b|\bblood\b|your body",
  "thi nghiem": r"experiment|\bscience|chemistry|physics|chemical reaction",
  "what if / gia thuyet": r"what if|what would happen",
  "su that thu vi": r"\bfacts?\b|did you know|explained",
 },
 # 08/12 nguoi dung "Them di": nhom chu de cho khan gia TRE 18-34 (Studio: quan su/fail/DIY toan follower 55+). NE TRE CON:
 # kenh nhom "tre" co tieu de mau dinh _TRE_CON (Minecraft/Roblox/Fortnite/MrBeast/kids/school...) bi loai o kenh_thi_nghiem.
 # Dat TRUOC "hai" de prank/thu thach khong bi "funny" cuop; chu de khac dung truoc giu nguyen nhan cu.
 "tre: prank / troll": {
  "prank camera an": r"hidden camera|candid camera",
  "prank duong pho": r"public prank|street prank|prank(ing|ed)? (on )?strangers|pranking people|\bstrangers?\b|freaks? out|\bbushman\b|\bscar(e|ed|ing)\b|\bscream",
  "troll": r"\btroll",
  "prank chung": r"\bprank",
 },
 "tre: thu thach": {
  "thu thach an uong": r"(spicy|hot chip|hot sauce|pepper|eating|food|one chip) challenge|\bcarolina reaper|\bspic(y|e)\b",
  "thu thach suc manh": r"(strength|grip|pull ?ups?|push ?ups?|gym|plank|hang) challenge|arm ?wrestl|dead ?hang|burpee|\blimbo\b|\$\d+ a (pull|push|burpee)",
  "thu thach chung": r"\bchallenge",
 },
 "tre: phong van duong pho": {
  "phong van duong pho": r"street interview|asking (strangers|people|random)|interview(ing)? strangers|man on the street"
                         r"|what do you do for (a )?living|how much do you make|rate (my|your|his|her) (outfit|fit)",
 },
 "tre: gaming": {
  "gta": r"\bgta\b|grand theft auto",
  "game kinh di": r"horror game|scary game|jump ?scare",
  "game ban sung": r"call of duty|\bcod\b|warzone|valorant|\bcs2\b|counter[- ]strike|\bapex|battlefield|\bfps\b",
  "gaming chung": r"\bgaming\b|gameplay|\bgamers?\b|\bps5\b|\bxbox\b",
 },
 "tre: gym / calisthenics": {
  "calisthenics": r"calisthenics|street workout|muscle ?ups?|planche|front lever",
  "gym / ta": r"\bgym\b|deadlift|bench press|\bsquats?\b|powerlift|bodybuild|\blifting\b|gym ?bro|\bcurls?\b|pull-?ups?|\bbiceps?\b|\bflex\b|\bpump\b|fitness transformation|\bworkouts?\b|creatine|shoulder press|\bmuscles?\b|heavy weights|\bdumbbell",
 },
 "tre: nhay": {
  "nhay": r"\bdanc(e|es|ing|er|ers)\b|choreograph|\bshuffle\b",
 },
 "hai": {
  "fail": r"\bfails?\b|try not to laugh|\boops\b|gone wrong",
  "skit / hai kich": r"\bskits?\b|comedy|when your|when you|\bpov\b|be like",
  "meme / phan ung": r"\bmemes?\b|\breact(ion|s|ing)?\b",
  "hai chung": r"funny|hilarious|\blaugh|😂|🤣|\blol\b",
 },
}
# Chu de LON cua thi nghiem (07/12) — 15 chu de. Ten tieng Viet de in bao cao.
TEN_VN = {"thuy sinh": "thủy sinh", "quan su": "quân sự", "lich su": "lịch sử", "the thao": "thể thao", "du lich": "du lịch",
          "nha cua / xay dung": "nhà cửa/xây dựng", "sinh ton / cau ca": "sinh tồn/câu cá", "thu cung": "thú cưng", "do an": "đồ ăn",
          "nghe thuat / thu cong": "nghệ thuật/thủ công", "meo vat / DIY": "mẹo vặt/DIY", "xe / may moc": "xe/máy móc",
          "satisfying": "satisfying", "khoa hoc / su that": "khoa học/sự thật", "hai": "hài", "tre: prank / troll": "trẻ: prank/troll", "tre: thu thach": "trẻ: thử thách", "tre: phong van duong pho": "trẻ: phỏng vấn phố", "tre: gaming": "trẻ: gaming", "tre: gym / calisthenics": "trẻ: gym", "tre: nhay": "trẻ: nhảy",
          "nha may / san xuat": "nhà máy/sản xuất",   # 08/12
          "noi that / nha nho": "nội thất/nhà nhỏ ấm cúng", "me va be": "mẹ và bé",
          "xe nho / cam trai trong xe": "xe nhỏ/cắm trại trong xe"}   # 14/12
# 23/12: ten ngach / nhan cu CO DAU de hien tren web (khoa trong du lieu giu nguyen khong dau)
TEN_NGACH = {
    "thuc pham nha may": "thực phẩm nhà máy", "ren / duc cong nghiep": "rèn/đúc công nghiệp", "cnc / gia cong": "CNC/gia công", "nha may chung": "nhà máy chung",
    "ca betta": "cá betta", "be thuy sinh / aquascape": "bể thủy sinh", "tom / oc canh": "tôm/ốc cảnh", "ho ca koi": "hồ cá koi", "ca bien / san ho": "cá biển/san hô", "ca canh chung": "cá cảnh chung",
    "doan tu / homecoming": "đoàn tụ", "hai quan doi / drill sergeant": "hài quân đội", "may bay chien dau": "máy bay chiến đấu", "dac nhiem / seal / sas": "đặc nhiệm", "hai quan / tau chien": "hải quân/tàu chiến",
    "vu khi / xe tang": "vũ khí/xe tăng", "duyet binh / huan luyen": "duyệt binh/huấn luyện", "quan doi chung": "quân đội chung",
    "nguoi tien su / co dai": "người tiền sử/cổ đại", "ai cap / la ma / co dai": "Ai Cập/La Mã", "trung co / hiep si / vua": "trung cổ/hiệp sĩ", "lich su My / mien tay": "lịch sử Mỹ/miền Tây",
    "anh xua / the gioi xua": "ảnh xưa/thế giới xưa", "bi an lich su": "bí ẩn lịch sử",
    "trick shot": "trick shot", "bong ro": "bóng rổ", "golf": "golf", "vo / boxing": "võ/boxing", "skate / bmx / parkour": "trượt ván/BMX/parkour", "the thao mao hiem": "thể thao mạo hiểm",
    "bong chay / bong bau duc": "bóng chày/bóng bầu dục", "the thao chung": "thể thao chung",
    "xe nho thanh nha am cung": "xe nhỏ thành nhà ấm cúng", "cam trai trong xe": "cắm trại trong xe", "van / camper am cung": "xe van/camper ấm cúng",
    "nha nho / tiny house": "nhà nhỏ", "cai tao phong / makeover": "cải tạo phòng", "noi that / trang tri": "nội thất/trang trí", "nha dep / tour nha": "nhà đẹp/tour nhà",
    "bau bi / sinh con": "bầu bí/sinh con", "em be / so sinh": "em bé/sơ sinh", "nuoi day con / parenting": "nuôi dạy con", "do dung em be": "đồ dùng em bé",
    "khach san / bay / hang sang": "khách sạn/chuyến bay", "van life / road trip": "sống trên xe/road trip", "canh dep / dia danh": "cảnh đẹp/địa danh", "thanh pho / dao pho": "thành phố/dạo phố",
    "van hoa / dat nuoc": "văn hóa/đất nước", "du lich chung": "du lịch chung",
    "may cong trinh": "máy công trình", "xay nha / cong truong": "xây nhà/công trường", "cai tao / renovation": "cải tạo nhà", "san vuon / bai co": "sân vườn/bãi cỏ",
    "cau ca": "câu cá", "bushcraft / sinh ton": "kỹ năng đi rừng", "cam trai": "cắm trại", "dong vat hoang da": "động vật hoang dã", "tim kho bau / do kim loai": "tìm kho báu/dò kim loại", "rung / thien nhien": "rừng/thiên nhiên",
    "meo": "mèo", "cho": "chó", "cuu ho dong vat": "cứu hộ động vật", "chim / vet": "chim/vẹt", "bo sat": "bò sát", "trang trai": "trang trại", "dong vat chung": "động vật chung",
    "asmr nau an / pov": "ASMR nấu ăn/POV", "an thu / review": "ăn thử/review", "banh / do ngot": "bánh/đồ ngọt", "do an duong pho": "đồ ăn đường phố", "bbq / thit nuong": "BBQ/thịt nướng", "cong thuc nhanh": "công thức nhanh",
    "in 3D": "in 3D", "ren / kim loai": "rèn/kim loại", "go / dieu khac go": "gỗ/điêu khắc gỗ", "dat set / gom": "đất sét/gốm", "ve tranh": "vẽ tranh", "theu / dan / may": "thêu/đan/may", "origami / giay": "gấp giấy", "lam mong / nail art": "làm móng",
    "meo nha bep": "mẹo nhà bếp", "dung cu / gadget": "dụng cụ/đồ công nghệ", "sua chua / tu lam": "sửa chữa/tự làm", "meo song": "mẹo cuộc sống",
    "xe RC": "xe điều khiển", "xe tai / may keo": "xe tải/máy kéo", "xe may / dirt bike": "xe máy", "may moc / nha may": "máy móc/nhà máy", "o to / do xe": "ô tô/độ xe",
    "rua tham / pressure wash": "giặt thảm/xịt rửa", "cat dong luc / slime": "cát động lực/slime", "phuc hoi / restoration": "phục hồi đồ cũ", "don dep / ve sinh": "dọn dẹp/vệ sinh", "cat / thai / ep": "cắt/thái/ép", "satisfying chung": "satisfying chung",
    "vu tru / thien van": "vũ trụ/thiên văn", "co the nguoi": "cơ thể người", "thi nghiem": "thí nghiệm", "what if / gia thuyet": "giả thuyết", "su that thu vi": "sự thật thú vị",
    "prank camera an": "prank camera ẩn", "prank duong pho": "prank đường phố", "troll": "troll", "prank chung": "prank chung",
    "thu thach an uong": "thử thách ăn uống", "thu thach suc manh": "thử thách sức mạnh", "thu thach chung": "thử thách chung", "phong van duong pho": "phỏng vấn đường phố",
    "gta": "GTA", "game kinh di": "game kinh dị", "game ban sung": "game bắn súng", "gaming chung": "gaming chung", "calisthenics": "calisthenics", "gym / ta": "gym/tạ", "nhay": "nhảy",
    "fail": "fail", "skit / hai kich": "hài kịch", "meme / phan ung": "meme/phản ứng", "hai chung": "hài chung"}
TEN_NHAN = {   # nhan gan kenh cu
    "quan su - chien tranh": "quân sự - chiến tranh", "meo vat - DIY": "mẹo vặt - DIY", "thien nhien - sinh ton": "thiên nhiên - sinh tồn", "hai - fail": "hài - fail", "xe - may moc": "xe - máy móc",
    "ve - nghe thuat": "vẽ - nghệ thuật", "satisfying - phuc hoi": "satisfying - phục hồi", "nau an - cong thuc": "nấu ăn - công thức", "thu cung - dong vat": "thú cưng - động vật",
    "nha cua - xay dung": "nhà cửa - xây dựng", "the thao - ky nang": "thể thao - kỹ năng", "ren - thu cong": "rèn - thủ công", "the hinh - suc khoe": "thể hình - sức khỏe",
    "nha may - san xuat": "nhà máy - sản xuất", "in 3D - che tao": "in 3D - chế tạo", "lich su - chuyen xua": "lịch sử - chuyện xưa", "may cong trinh - xay dung": "máy công trình - xây dựng",
    "khoa hoc - su that": "khoa học - sự thật", "du lich - kham pha": "du lịch - khám phá", "trang trai - nong trai": "trang trại - nông trại", "ao thuat - mo hinh": "ảo thuật - mô hình",
    "noi that - nha nho am cung": "nội thất - nhà nhỏ ấm cúng", "xe nho - cam trai": "xe nhỏ - cắm trại", "nau an short - asmr": "nấu ăn - ASMR", "hang khong - may bay": "hàng không - máy bay",
    "xep hang - ai hon ai": "xếp hạng - ai hơn ai", "hoat hinh 3D ke chuyen": "hoạt hình 3D kể chuyện", "dung hay sai - ung xu": "đúng hay sai - ứng xử", "dao duc - ban chon gi": "đạo đức - bạn chọn gì",
    "me va be - nuoi con": "mẹ và bé - nuôi con", "tua nhanh - bien doi": "tua nhanh - biến đổi", "do go - nhua epoxy": "đồ gỗ - nhựa epoxy", "gom su - thoi thuy tinh": "gốm sứ - thổi thủy tinh",
    "tre nhay": "trẻ: nhảy", "tre gaming": "trẻ: gaming", "tre prank - troll": "trẻ: prank/troll", "tre thu thach": "trẻ: thử thách", "tre gym - calisthenics": "trẻ: gym", "game vui": "game vui", "doi song": "đời sống"}


def ten_hien(ten) -> str:
    """Ten co dau de hien len web; khong co trong bang thi giu nguyen."""
    ten = str(ten or "")
    return TEN_NGACH.get(ten) or TEN_VN.get(ten) or TEN_NHAN.get(ten) or ten


def bang_ten() -> dict:
    return {k: v for k, v in {**TEN_NHAN, **TEN_VN, **TEN_NGACH}.items() if k != v}


# 16/12: bang anh xa chuan dung chung giua web_do, kho_kenh, gemini_youtube
NHAN_CU_SANG_LON = {
    "quan su - chien tranh": "quân sự", "meo vat - DIY": "mẹo vặt/DIY", "thien nhien - sinh ton": "sinh tồn/câu cá", "hai - fail": "hài",
    "xe - may moc": "xe/máy móc", "ve - nghe thuat": "nghệ thuật/thủ công", "satisfying - phuc hoi": "satisfying", "nau an - cong thuc": "đồ ăn",
    "thu cung - dong vat": "thú cưng", "nha cua - xay dung": "nhà cửa/xây dựng", "the thao - ky nang": "thể thao", "ren - thu cong": "nghệ thuật/thủ công",
    "the hinh - suc khoe": "trẻ: gym", "nha may - san xuat": "nhà máy/sản xuất", "in 3D - che tao": "nghệ thuật/thủ công", "lich su - chuyen xua": "lịch sử",
    "may cong trinh - xay dung": "nhà cửa/xây dựng", "khoa hoc - su that": "khoa học/sự thật", "du lich - kham pha": "du lịch",
    "trang trai - nong trai": "thú cưng", "tre nhay": "trẻ: nhảy", "tre gaming": "trẻ: gaming", "tre prank - troll": "trẻ: prank/troll",
    "tre thu thach": "trẻ: thử thách", "tre gym - calisthenics": "trẻ: gym", "nau an short - asmr": "đồ ăn", "game vui": "trẻ: gaming",
    "ao thuat - mo hinh": "ao thuat - mo hinh", "noi that - nha nho am cung": "nội thất/nhà nhỏ ấm cúng", "me va be": "mẹ và bé",
    "xe nho - cam trai": "xe nhỏ/cắm trại trong xe", "thuy sinh": "thủy sinh",
}
LON_SANG_NHAN = {
    "quan su": "quan su - chien tranh", "sinh ton / cau ca": "thien nhien - sinh ton", "do an": "nau an - cong thuc",
    "meo vat / DIY": "meo vat - DIY", "nghe thuat / thu cong": "ve - nghe thuat", "thu cung": "thu cung - dong vat",
    "nha cua / xay dung": "nha cua - xay dung", "xe / may moc": "xe - may moc", "satisfying": "satisfying - phuc hoi",
    "hai": "hai - fail", "xe nho / cam trai trong xe": "xe nho - cam trai", "noi that / nha nho": "noi that - nha nho am cung",
    "me va be": "me va be", "thuy sinh": "thuy sinh", "nha may / san xuat": "nha may - san xuat",
    "khoa hoc / su that": "khoa hoc / su that".replace(" / ", " - "), "the thao": "the thao - ky nang",
    "du lich": "du lich - kham pha", "lich su": "lich su - chuyen xua",
    "tre: prank / troll": "tre prank - troll", "tre: thu thach": "tre thu thach", "tre: gaming": "tre gaming",
    "tre: gym / calisthenics": "tre gym - calisthenics", "tre: nhay": "tre nhay",
}
# 30/12 nguoi dung "sua nhan kho": ngach nho do AI doc tieu de xep (cham_kenh) → nhan kho. Chi dung ten nhan DA CO de khop trong so.
# Soi tay 48 kenh lech: nhan AI dung hon 28, nhan tu khoa dung hon 1, ngang 19.
VN_SANG_NHAN = {TEN_VN[a]: b for a, b in LON_SANG_NHAN.items() if a in TEN_VN}
NGACH_SANG_NHAN = {
    "sinh tồn/câu cá": {"dong vat hoang da": "dong vat hoang da - san moi", "tim kho bau / do kim loai": "do kim loai - san kho bau",
                        "lan bien / tim do duoi nuoc": "do kim loai - san kho bau", "": "thien nhien - sinh ton"},
    "khoa học/sự thật": {"kinh hien vi": "kinh hien vi - sieu nho", "": "khoa hoc - su that"},
    "trẻ: phỏng vấn phố": {"": "tre phong van duong pho"},
    "hoạt hình": {"mo phong vat ly 3D (bong, domino, gach roi)": "domino - day chuyen", "hoat hinh 2D / meme": "hoat hinh giai thich", "": "hoat hinh 3D ke chuyen"},
    "game": {"": "tre gaming"}, "hàng không": {"": "hang khong - may bay"},
    "ảo thuật / đồ chơi": {"domino / marble run": "domino - day chuyen", "do choi / fidget": "satisfying - phuc hoi", "": "ao thuat - mo hinh"},
    "đời sống": {"xep hang / so sanh": "xep hang - ai hon ai", "pov goc nhin": "pov - goc nhin thu nhat", "cong nhan / nghe nghiep": "cong viec nguy hiem - nghe la",
                 "dong luc / bai hoc": "dao duc - ban chon gi", "tau hoa": "xe - may moc", "giao thong / camera hanh trinh": "xe - may moc", "": "doi song"},
}


def nhan_tu_ngach(lon, nho):
    """(chu de lon, ngach nho) cua cham_kenh → nhan kho, None = AI chua xep duoc."""
    if not lon or lon == "?" or not nho or nho == "?": return None
    b = NGACH_SANG_NHAN.get(lon)
    return (b.get(nho) or b[""]) if b else VN_SANG_NHAN.get(lon)


_RX = {lon: [(nho, re.compile(rx, re.I)) for nho, rx in ng.items()] for lon, ng in CHU_DE_LON.items()}


_NHO_TD: dict = {}   # 23/12: tieu de -> (lon, nho) | None. Web xep lai cung cac tieu de moi 10 phut (1,5 trieu lan so, 16 giay)


def _mot_tieu_de(t):
    if t in _NHO_TD: return _NHO_TD[t]
    ra = None
    for lon, ds in _RX.items():
        nho = next((n for n, rx in ds if rx.search(t)), None)
        if nho: ra = (lon, nho); break
    if len(_NHO_TD) > 300_000: _NHO_TD.clear()
    _NHO_TD[t] = ra
    return ra


def _ma_luat():
    """Sua tu khoa/thu tu chu de → ma khac → bo so nho cu."""
    import hashlib
    return hashlib.sha1(repr([(a, list(b.items())) for a, b in CHU_DE_LON.items()]).encode()).hexdigest()


def nap_nho(tep):
    try:
        with open(tep, encoding="utf-8") as f: d = json.load(f)
        if d["ma"] == _ma_luat(): _NHO_TD.update({t: tuple(v) if v else None for t, v in d["td"].items()})
    except (OSError, ValueError, KeyError, AttributeError): pass
    return len(_NHO_TD)


def luu_nho(tep):
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    with open(tep + ".tam", "w", encoding="utf-8") as f: json.dump({"ma": _ma_luat(), "td": dict(_NHO_TD)}, f, ensure_ascii=False)
    os.replace(tep + ".tam", tep)


def chuan_hoa_nhan(titles, nhan_cu=""):
    """Phan loai tieu de that -> (nhan_kho, chu_de_lon_vn, ngach_nho). Neu khong ro -> giu nhan_cu."""
    lon, nho, _ = phan_loai(titles)
    if lon == "?":
        return nhan_cu, NHAN_CU_SANG_LON.get(nhan_cu, nhan_cu), "?"
    nhan_kho = LON_SANG_NHAN.get(lon) or nhan_cu or lon
    return nhan_kho, TEN_VN.get(lon, lon), nho


def phan_loai(titles, nguong=0.34):
    """Tieu de -> (lon, nho, ty_le khop cua lon). Moi tieu de tinh cho NGACH DAU TIEN khop trong CHU DE DAU TIEN khop.
    Chon chu de lon nhieu tieu de nhat; ty le < nguong -> ('?', '?', ty_le)."""
    titles = [t for t in titles if t]
    if not titles: return "?", "?", 0.0
    dem_lon, dem_nho = collections.Counter(), collections.Counter()
    for t in titles:
        k = _mot_tieu_de(t)
        if k: dem_lon[k[0]] += 1; dem_nho[k] += 1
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
# 08/12: dau hieu khan gia TRE CON (nhom chu de "tre:" chi lay kenh KHONG co tieu de mau nao dinh)
_TRE_CON = re.compile(r"minecraft|roblox|fortnite|skibidi|mr ?beast|kids?|child|family|toys?|baby|cocomelon|cartoon"
                      r"|brawl stars|among us|gacha|toca|poppy playtime|fnaf|sprunki|school|teacher|mom|dad|sister|brother", re.I)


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
        lon, nho, tl = phan_loai(mau, nguong=0.5)   # kenh thi nghiem: >= 1/2 tieu de mau dung chu de (kenh "thuan")
        if lon == "?": continue
        if lon.startswith("tre:") and any(_TRE_CON.search(t or "") for t in mau): continue   # 08/12: ne tre con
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
