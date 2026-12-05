"""Soi video BỊ TIKTOK ẨN/GỠ — KHÔNG dùng chức năng kiểm vi phạm của Tiktok Manager, KHÔNG mở nick nào.
Cách: số lần đăng THÀNH CÔNG trong sổ đăng của app (post_history, đọc DB chỉ-đọc, tính tới 30 phút trước lúc quét)
      − số video CÔNG KHAI đọc bằng profile đọc (kết quả quét follower doc_bio.py) − số video người dùng tự xoá tay (data/xoa_tay.json)
      = số video đang bị ẩn (Only me / Content under review / bị gỡ). Hụt TĂNG so với lần quét trước = có video mới bị ẩn -> soi Studio nick đó.
Kiểm chứng 10/11: #432 hụt 1 từ 7/11, 2 từ chiều 9/11 = đúng 2 video 'Content under review' người dùng thấy trong Studio (Posts 33, công khai 31).
Ngưỡng báo = hụt >= 1 (12/11 kiểm trên dữ liệu quét vi phạm lần 1: hụt >= 1 ở quet_1111 gắn cờ 56 nick, ĐÚNG 52 nick có video bị gõ,
  chỉ 4 cờ sai; còn "hụt tăng" một mình thì 73 cờ sai -> chỉ dùng để đánh dấu ĐỎ = video MỚI bị ẩn).
  Hụt âm (video đăng ngoài app, folder 7 đăng bằng phone) có thể CHE video bị gõ -> Bước 1 bắt ~80%, muốn chắc vẫn phải soi Studio cả lô.
Bỏ acc đã bán (da_ban.json nếu có + mọi folder tên chứa 'BÁN').
Dùng: python -X utf8 scripts/soi_video_an.py <quet_moi.jsonl> [quet_truoc.jsonl]
  vd: python -X utf8 scripts/soi_video_an.py data/sheet_tt_us/quet_1211.jsonl data/sheet_tt_us/quet_1111.jsonl
Ra: in bảng + data/sheet_tt_us/video_an_<tên quet_moi>.tsv
    + data/vi_pham_studio/ds_hut_<tên quet_moi>.txt = pid nick hụt ĐANG BẬT LỊCH (cách dấu phẩy) -> đưa thẳng cho soi_studio_ca_lo.py (Bước 2)."""
import sys, os, json, sqlite3, unicodedata, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
from db_app import ket_noi, luot_dang_thanh_cong  # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
c = ket_noi()
fo = dict(c.execute("select id, name from folders"))
pf = dict(c.execute("select id, folder_id from profiles"))
f_ban = {i for i, n in fo.items() if "BÁN" in unicodedata.normalize("NFC", n or "").upper()}   # theo TÊN: mỗi máy đánh số folder khác
f_db = os.path.join(DA, "data", "da_ban.json")
ban = ({int(k) for k in json.load(open(f_db, encoding="utf-8"))} if os.path.exists(f_db) else set()) | {p for p, f in pf.items() if f in f_ban}
lich = dict(c.execute("select profile_id, enabled from profile_schedules"))
f_tat = {i for i, n in fo.items() if "tắt lịch" in (n or "").lower()}
bat_lich = lambda p: bool(lich.get(p)) and pf.get(p) not in f_tat   # cùng cách lọc với lap_ds_soi_vi_pham.py
f_xoa = os.path.join(DA, "data", "xoa_tay.json")   # {"pid": {"so": n, "ngay": "...", "ghi_chu": "..."}}
xoa = {int(k): v["so"] for k, v in json.load(open(f_xoa, encoding="utf-8")).items()} if os.path.exists(f_xoa) else {}
ph = luot_dang_thanh_cong(c)   # profile tái dùng (data/tai_dung.json) chỉ tính từ ngày tái dùng


def hut(tep):
    kq = {}
    for l in open(tep, encoding="utf-8"):
        x = json.loads(l)
        if x.get("vid") is None or not x.get("luc") or x["pid"] in ban: continue
        moc = (dt.datetime.fromisoformat(x["luc"].replace("Z", "+00:00")) - dt.timedelta(minutes=30)).isoformat()
        da_dang = sum(1 for t in ph[x["pid"]] if t < moc)
        kq[x["pid"]] = {"hut": da_dang - x["vid"] - xoa.get(x["pid"], 0), "da_dang": da_dang, "cong_khai": x["vid"], "fl": x.get("fl"), "uid": x.get("uid")}
    return kq


moi = hut(sys.argv[1])
cu = hut(sys.argv[2]) if len(sys.argv) > 2 else {}
dong = []
for p, v in moi.items():
    truoc = cu.get(p, {}).get("hut")
    tang = v["hut"] - truoc if truoc is not None else None
    if v["hut"] >= 1:
        muc = "ĐỎ" if (tang or 0) >= 1 else "VÀNG"   # ĐỎ = hụt tăng (video MỚI bị ẩn); VÀNG = hụt không tăng (ẩn từ trước hoặc lệch cũ)
        dong.append((muc, p, v["uid"], v["fl"] or 0, v["da_dang"], v["cong_khai"], v["hut"], truoc, tang, fo.get(pf.get(p)), "bật" if bat_lich(p) else "TẮT"))
dong.sort(key=lambda d: (d[0] != "ĐỎ", -d[3]))
print(f"Báo mọi nick hụt >= 1. Đỏ = hụt TĂNG so với lần trước (video MỚI bị ẩn); Vàng = hụt >= 1 nhưng không tăng. Đã trừ xoá tay ({len(xoa)} nick)")
print("mức\tpid\tusername\tfollower\tđã đăng\tcông khai\thụt\thụt trước\ttăng\tfolder\tlịch")
for d in dong: print(*d, sep="\t")
ten = os.path.splitext(os.path.basename(sys.argv[1]))[0]
ra = os.path.join(DA, "data", "sheet_tt_us", "video_an_" + ten + ".tsv")
os.makedirs(os.path.dirname(ra), exist_ok=True)
with open(ra, "w", encoding="utf-8-sig") as f:
    f.write("muc\tpid\tusername\tfollower\tda_dang\tcong_khai\thut\thut_truoc\ttang\tfolder\tlich\n")
    for d in dong: f.write("\t".join("" if x is None else str(x) for x in d) + "\n")
ds = [d[1] for d in dong if d[10] == "bật"]   # Bước 2 chỉ soi nick đang bật lịch (người dùng 11/11: trừ acc tắt lịch + đã bán)
ra_ds = os.path.join(DA, "data", "vi_pham_studio", "ds_hut_" + ten + ".txt")
os.makedirs(os.path.dirname(ra_ds), exist_ok=True)
open(ra_ds, "w", encoding="utf-8").write(",".join(map(str, ds)))
print(f"TỔNG: {len(dong)} nick hụt ({sum(d[0] == 'ĐỎ' for d in dong)} đỏ, {sum(d[0] == 'VÀNG' for d in dong)} vàng) / {len(moi)} nick đọc được; "
      f"{len(dong) - len(ds)} nick tắt lịch không đưa vào Bước 2")
print("-> bảng:", ra)
print(f"-> danh sách cho Bước 2 (soi Studio, {len(ds)} nick):", ra_ds)
