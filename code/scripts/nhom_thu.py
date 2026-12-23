"""Doc danh sach thu nghiem cho web va tac vu, khong can cua so lenh."""
import datetime as dt
import re, json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

TN_FILES = ["thi_nghiem_tai_truoc_2312.json", "thi_nghiem_clip_dai_2312.json", "thi_nghiem_hashtag_cu_0612.json", "thi_nghiem_hashtag_tran75.json", "thi_nghiem_kenh_nho.json",
            "thi_nghiem_gio_0812.json", "thi_nghiem_chu_de_lon_0712.json"]

def tn_dang_chay(tep=None):
    """19/12: pid trong thi nghiem CON CHAY (TN_FILES) — luat tang bai / doi kenh / doi nguon bo qua cac nick nay.
    Thi nghiem DA CHOT (trang_thai da_chot*/xong*/huy*/dong*) hoac da qua ngay so_ket_qua → THA nick ve luat thuong.
    Truoc 19/12 loai MOI pid trong tep bat ke trang thai → M1 152 nick ket 1 bai/ngay, khong doi kenh (hashtag_tran75 chot 14/12,
    kenh_nho chot 14/12, gio_0812 xong 18/12)."""
    hom, tn = f"{dt.date.today()}", set()
    if tep is None:
        # So chung co ca nhom T/C khong co truong pid. Van doc tep cu neu chua vao so.
        import so_thi_nghiem
        for x in so_thi_nghiem.doc(str(DATA))[0]:
            if not x["da_chot"] and (not x["ngay_so"] or x["ngay_so"] >= hom):
                tn.update(int(p) for p in x["T"]+x["C"] if str(p).isdigit())
    for f in TN_FILES if tep is None else tep:
        try:
            d = json.loads((DATA / f).read_text(encoding="utf8"))
        except FileNotFoundError:
            continue
        if not isinstance(d, dict): continue
        if str(d.get("trang_thai") or "").startswith(("da_chot", "xong", "huy", "dong")): continue
        if str(d.get("so_ket_qua") or "9999")[:10] < hom: continue
        tn |= {int(x) for x in re.findall(r'"pid": (\d+)', json.dumps(d))}
    return tn


