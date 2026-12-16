"""14/12 (nguoi dung duyet "sua bo loc"): chan kenh TRE EM / SUNG THAT - SAN BAN / PHIM - TRUYEN HINH - THUONG HIEU /
KHONG PHAI KHAN GIA MY / PHAN CAM theo handle, ten va tieu de video mau. kho_kenh.kho() goi ly_do(k).
Ten/handle dinh → loai. Tieu de: >= 2 bai VA >= 15% so bai mau dinh → loai.
Luat rut tu 90 kenh Claude doc tay 13-14/12; khong bat duoc het (vd kenh nuoc ngoai viet tieng Anh).
"""
import re

_R = lambda s: re.compile(s, re.I)
LUAT = {
    "tre em": (
        _R(r"g[- ]?mod|garry ?s?mod|nextbot|skibidi|poppy|huggy|baldi|gacha|toca(?![a-z])|toca_|barbie|gabbysdollhouse|froggystuff|bubble ?guppies|paw ?patrol|peppa|kpop|k-pop"),
        _R(r"gmod|garrysmod|garry'?s mod|nextbot|skibidi|poppy ?playtime|huggy ?wuggy|catnap|craftycorn|obunga|baldi|cocomelon|gacha|toca ?boca|tung tung|"
           r"demon hunters|huntrix|saja boys|\bbarbie|\bdolls?\b|prison escape|squishy|paw patrol|peppa|bubble guppies|therian|#roblox.*(mio|bacon)|\byuta\b"),
    ),
    "sung that": (
        _R(r"firearm|\bgun(s)?(?![a-z])|gunman|armandgun|gunsmith|firepower|girlswithguns|\bammo\b|hunting"),
        _R(r"\bguns?\b|firearm|pistol|revolver|rifle|shotgun|\bar-?1[25]\b|\bar22\b|glock|\.?\b50 ?(cal|bmg)\b|machine gun|full auto|\bammo\b|suppressor|"
           r"\bcarry gun|\bedc\b.*(gun|pistol)|deer hunt|dove hunt|hunting in action|\b(243|300 blk|9mm|5\.56)\b"),
    ),
    "phim / thuong hieu": (
        _R(r"movie|cinema|cinebinge|anime|jojomemes|naruto|caseoh|star ?trek|\ba-?team\b|botched"),
        _R(r"#anime|#jojo|#jjba|#naruto|movie (scene|clip)|#movie|star trek|the a-team|#theateam|full episode|#botched|#jailer|transformers|optimus prime|turtle talk with crush|caseoh|spongebob|family guy|#simpsons"),
    ),
    "khong phai khan gia My": (
        _R(r"bajaj|haryana|sakshi|harshit"),
        _R(r"\bwala\b|bajaj|dilruba|kannazhaki|\bmummy\b|\bchai\b|taj mahal|\bindian?\b|pakistan|bhai|#chineseculture|como |c[oó]mo "),
    ),
    "phan cam": (_R(r"stripper"), _R(r"hitler|slavery|stripper")),
}
# tu "gun" vo hai va game ban sung / airsoft → khong tinh la sung that
_VO_HAI = _R(r"glue gun|nail gun|heat gun|water gun|spray gun|grease gun|airsoft|gbbr|nerf|fortnite|valorant|warzone|call of duty|gunpla|gundam|modern ?warships")
_QUAN_SU_SACH = _R(r"\b(military|us army|navy|marines|air force|fighter jet|aircraft carrier|submarine|tank|veteran|boot camp|drill sergeant|special forces|navy seal|warship|parade|ww2|world war)\b")
_SUNG_DAN_SU = _R(r"firearm|gunsmith|girlswithguns|glock|pistol|revolver|shotgun|\bar-?1[25]\b|\bar22\b|carry gun|\bedc\b.*(gun|pistol)|deer hunt|dove hunt|hunting in action|\b(243|300 blk|9mm|5\.56)\b")


def ly_do(k):
    """k: dict danh_gia (handle, ten, mau). → chuoi ly do loai, hoac None."""
    ten = f"{k.get('handle') or ''} {k.get('ten') or ''}"
    mau = [str(x[1] if isinstance(x, (list, tuple)) else x) for x in (k.get("mau") or k.get("mau_ai") or [])]
    for nhom, (re_ten, re_tit) in LUAT.items():
        bai = mau
        if nhom == "sung that":
            if _VO_HAI.search(ten): continue
            if mau and sum(bool(_QUAN_SU_SACH.search(s)) for s in mau) >= max(2, len(mau) // 4):
                if not _SUNG_DAN_SU.search(ten) and not any(_SUNG_DAN_SU.search(s) for s in mau):
                    continue
            if re_ten.search(ten): return f"{nhom} (ten kenh)"
            if sum(bool(_VO_HAI.search(s)) for s in mau) >= max(2, len(mau) // 5): continue
            bai = [s for s in mau if not _VO_HAI.search(s)]
        if re_ten.search(ten): return f"{nhom} (ten kenh)"
        n = sum(bool(re_tit.search(s)) for s in bai)
        if n >= 2 and n * 100 >= 15 * len(mau): return f"{nhom} ({n}/{len(mau)} tieu de)"
    return None
