"""NGHI TU KHOA MOI + CHU DE MOI moi dem bang Gemini 4 (tai khoan Pro) — 22/12/2026.

Vi sao: 41 chu de thieu kenh nhung tu khoa cu da tim het (key_xong.jsonl) → dem nao cung ra vai kenh;
viec tim CHU DE MOI (antigravity.py chu-de) khong con lich nao goi tu 14/12.
kho_kenh.tim goi script nay TRUOC tim_99_link:
  1. chu-de : ≤2 chu de lon moi/dem, chi khi con < TRAN_CHU_DE_CHO chu de dang cho tim kenh → thu_chu_de.json 'tim_kenh'
  2. tu-khoa: moi chu de thieu kenh them 4-10 tu khoa hep chua tung tim (chu de keo fl tot duoc nhieu hon) → tu_khoa_tim_kenh.json

    py -X utf8 scripts/nghi_tu_khoa.py                 # THU: in tu khoa, khong ghi
    py -X utf8 scripts/nghi_tu_khoa.py --that          # ghi (kho_kenh.tim goi)
    py -X utf8 scripts/nghi_tu_khoa.py --chi-tu-khoa --so-chu-de 8
"""
import concurrent.futures, datetime as dt, json, os, re, sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TEP_TK = os.path.join(DA, "data", "tu_khoa_tim_kenh.json")
PHIEN = "nghi_tu_khoa"
TRAN_CHU_DE_CHO = 8
MOI_LUOT = 6            # so chu de trong 1 cau hoi


def chuan_key(k: str) -> str:
    """tim_99_link tu them duoi 'shorts' → bo duoi de khong thanh 'x shorts shorts'."""
    k = re.sub(r"[^a-z0-9' ]+", " ", str(k or "").lower())
    k = re.sub(r"\s+", " ", k).strip()
    return re.sub(r"( shorts?| compilation)+$", "", k).strip()


def key_da_tim() -> set[str]:
    import tim_99_link as m
    return {chuan_key(x.get("key")) for x in m.t.tung_dong(m.t.KEY_XONG)}


def so_key(trong_so: float) -> int:
    return 10 if trong_so >= 1.5 else 7 if trong_so >= 0.9 else 4


def chon_key(kq, can: dict[str, int], bo: set[str]) -> dict[str, list[str]]:
    """Loc cau tra loi Gemini: dung chu de da hoi, 2-5 tu, chua tung tim, khong trung giua cac chu de."""
    ra, thay = {}, set(bo)
    for x in (kq.get("chu_de") if isinstance(kq, dict) else None) or []:
        cd = x.get("ten") if isinstance(x, dict) else None
        if cd not in can: continue
        for k in x.get("tu_khoa") or []:
            k = chuan_key(k)
            if 2 <= len(k.split()) <= 5 and k not in thay and len(ra.setdefault(cd, [])) < can[cd]:
                ra[cd].append(k); thay.add(k)
    return {a: b for a, b in ra.items() if b}


def hoi_nhom(nhom, can, mau, da_dung, bo):
    import gemini_youtube as g
    du_lieu = [{"ten": cd, "so_tu_khoa": can[cd] + 4, "tieu_de_kenh_tot": mau.get(cd, []), "da_tim_gan_day": da_dung.get(cd, [])} for cd in nhom]
    prompt = (
        "We look for YouTube channels that post many high-view faceless Shorts for a US audience, to study per topic. "
        "Our old search phrases are exhausted. For EACH topic below give the requested number of NEW English YouTube search phrases (2-4 words). "
        "Rules: each phrase targets one narrow sub-niche, object, job, technique or recurring video format real creators specialise in "
        "(good: 'gutter cleaning jet', 'epoxy river table', 'tugboat towing storm'; bad: 'satisfying video', 'cool facts'). "
        "Spread over many different sub-niches. Do not repeat or re-word phrases already searched. No brand, film, game, celebrity or league names, "
        "no kids content, no politics, no alcohol, no AI-generated content. Topic names are Vietnamese without accents; keep 'ten' exactly as given. "
        'Return ONLY JSON {"chu_de":[{"ten":"","tu_khoa":["",""]}]}.\n' + json.dumps(du_lieu, ensure_ascii=False))
    kq, _, nguon = g.gemini_goi([{"text": prompt}], schema_json=True, viec="hieu_chu_de")
    return chon_key(kq, can, bo), nguon


def tu_khoa(that=False, so_chu_de=60) -> dict[str, list[str]]:
    import kho_kenh as kk, tim_99_link as m, gemini_youtube as g
    import lua_chu_de
    ts = lua_chu_de.uu_tien(kk.doc_danh_gia_cd()["trong_so"], lua_chu_de.so_moi())
    thieu = sorted(kk.thieu_theo_chu_de(), key=lambda cd: -float(ts.get(cd, 1.0)))[:so_chu_de]
    if not thieu: print("Khong chu de nao thieu kenh."); return {}
    bo = key_da_tim() | {chuan_key(k) for ks in m.CHU_DE.values() for k in ks}
    can = {cd: so_key(float(ts.get(cd, 1.0))) for cd in thieu}
    mau = {}
    for k in m.t.tung_dong(m.t.DANH_GIA):      # tieu de that cua kenh dat (moi nhat) → Gemini hieu dung chu de
        if k.get("dat") and k.get("mau"):
            cd = m.chu_de_cua(k)
            if cd in can: mau[cd] = ([s[:70] for s in k["mau"][:3]] + mau.get(cd, []))[:9]
    da_dung = {cd: m.CHU_DE.get(cd, [])[-40:] for cd in thieu}
    nhom = [thieu[i:i + MOI_LUOT] for i in range(0, len(thieu), MOI_LUOT)]
    cu, g._viec_giao[0] = g._viec_giao[0], True       # dung Gemini 4 Pro (it lan goi, can nghi ky)
    try:
        with concurrent.futures.ThreadPoolExecutor(3) as px:
            kq = list(px.map(lambda n: hoi_nhom(n, can, mau, da_dung, bo), nhom))
    finally:
        g._viec_giao[0] = cu
    moi, thay = {}, set()
    for ks, _ in kq:
        for cd, ds in ks.items():
            ds = [k for k in ds if k not in thay]; thay |= set(ds)
            if ds: moi[cd] = ds
    print(f"{len(nhom)} cau hoi ({', '.join(sorted({n for _, n in kq}))}) → {sum(map(len, moi.values()))} tu khoa moi / {len(moi)} chu de")
    for cd, ds in moi.items(): print(f"  [{ts.get(cd, '-')}] {cd}: {', '.join(ds)}")
    if that and moi:
        import khoa_viec
        if not khoa_viec.giu(PHIEN, "them tu khoa moi", file=["data/tu_khoa_tim_kenh.json"], gio=0.2):
            print("Phien khac dang giu tu_khoa_tim_kenh.json → bo qua."); return {}
        try:
            tk = g._doc_json(TEP_TK, None)
            if not isinstance(tk, dict): print("Khong doc duoc tu_khoa_tim_kenh.json → khong ghi."); return {}
            for cd, ds in moi.items(): tk[cd] = (tk.get(cd) or []) + ds
            import ghi_ben
            ghi_ben.ghi_json(TEP_TK, tk)
        finally:
            khoa_viec.tha(PHIEN)
    return moi


def chu_de_moi(that=False) -> None:
    import antigravity as ag, kho_kenh as kk
    thu = (kk.doc_json("thu_chu_de.json", {}) or {}).get("chu_de") or {}
    cho = [cd for cd, x in thu.items() if x.get("trang_thai") == "tim_kenh"]
    if len(cho) >= TRAN_CHU_DE_CHO:
        print(f"Con {len(cho)} chu de dang cho kenh → chua them chu de moi."); return
    try:
        ag.chu_de(min(2, TRAN_CHU_DE_CHO - len(cho)), that)
    except SystemExit as loi:
        print("Khong hoi duoc chu de moi:", loi)


if __name__ == "__main__":
    a = sys.argv[1:]; that = "--that" in a
    print(f"[{dt.datetime.now():%d/%m %H:%M}] NGHI TU KHOA ({'THAT' if that else 'THU'})")
    if "--chi-tu-khoa" not in a: chu_de_moi(that)
    if "--chi-chu-de" not in a: tu_khoa(that, int(a[a.index("--so-chu-de") + 1]) if "--so-chu-de" in a else 60)
