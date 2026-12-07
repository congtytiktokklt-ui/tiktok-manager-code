"""SUA NHAN CHU DE LAN 2 (07/12 chieu, nguoi dung: "xac dinh lai cac chu de xac dinh sai").
Doc tay tieu de bai dang that (kho_video, tu ngay gan kenh hien tai) cua 175 nick bi nghi -> chi sua nick SAI THAT.
Chi sua data/kenh_youtube.json (chu_de / ngach / chu_de_cu / sua_nhan). KHONG dung app, KHONG doi kenh.
    py -X utf8 scripts/sua_nhan_chu_de_0712b.py          # THU
    py -X utf8 scripts/sua_nhan_chu_de_0712b.py --that   # sao luu roi ghi
"""
import json, sys, shutil, os
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(DA, "data", "kenh_youtube.json")
SL = os.path.join(DA, "data", "sao_luu_0712_user", "kenh_youtube_truoc_sua_nhan_lan2.json")
# pid: (chu_de moi hoac None = giu, ngach)
SUA = {
 4:   ("quan su - chien tranh", "may bay & khi tai My"),
 100: ("khac", "vlog nguoi noi tieng (Verne Troyer)"),
 120: ("khoa hoc - su that", "thi nghiem khoa hoc don gian"),
 124: ("ao thuat - mo hinh", "xay nha mini bang gach"),
 145: ("ve - nghe thuat", "nan dat set con vat"),
 159: ("meo vat - DIY", "trang tri vong hoa le"),
 166: ("satisfying - phuc hoi", "don dep sap xep nha"),
 202: ("satisfying - phuc hoi", "don dep sap xep nha"),
 178: ("meo vat - DIY", "may trang phuc co"),
 216: ("hai - fail", "meo cho hai (AI)"),
 306: ("meo vat - DIY", "dung cu meo vat"),
 361: ("meo vat - DIY", "may bay giay"),
 459: ("ao thuat - mo hinh", "diorama stop motion"),
 # chi bo sung ngach (chu de lon da dung)
 110: (None, "thiet ke phong nho"),
 138: (None, "tiny house tour"), 187: (None, "tiny house tour"), 199: (None, "tiny house tour"),
 249: (None, "marble run"), 384: (None, "do hang sa lan (satisfying)"),
 275: (None, "cau ca"), 356: (None, "cau ca"), 368: (None, "cau ca"), 377: (None, "cau ca"),
 439: (None, "cau ca"), 455: (None, "cau ca"),
}
that = "--that" in sys.argv
d = json.load(open(F, encoding="utf-8"))
dem = 0
for e in d["phan_cong"]:
    p = e["profile_id"]
    if p not in SUA: continue
    cd, ng = SUA[p]
    cu = (e.get("chu_de"), e.get("ngach"))
    moi_cd = cd if cd else e.get("chu_de")
    print(f"#{p} {e.get('kenh')}: {cu[0]} / {cu[1]}  ->  {moi_cd} / {ng}")
    if cd and cd != e.get("chu_de"): e["chu_de_cu"] = e.get("chu_de")
    e["chu_de"] = moi_cd; e["ngach"] = ng
    e["sua_nhan"] = "07/12 lan 2: doc tay tieu de bai dang that"
    dem += 1
print(f"{dem}/{len(SUA)} nick", "— GHI THAT" if that else "— CHAY THU (them --that de ghi)")
if that:
    if not os.path.exists(SL): shutil.copy(F, SL)
    assert os.path.exists(SL)
    json.dump(d, open(F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Da ghi. Sao luu:", SL)
