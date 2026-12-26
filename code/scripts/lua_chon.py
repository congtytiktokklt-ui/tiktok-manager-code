"""TACH LUA CHON trong de xuat cua the "Can quyet" (26/12/2026).
Truoc: the ghi "Chọn 1: mua thêm acc Nord, HOẶC chuyển 46 nick sang máy 2" ma chi co 1 nut Dong y → bam xong may khong biet chon cach nao;
17 lan bam Dong y tren web (12–25/12, M1) o "ghi them" deu de trong. Nay moi cach 1 nut, nhieu viec thi 1 o danh dau moi viec.
Chi doc chu, khong doi du lieu. Khong chac la lua chon → None: the giu nut Dong y nhu cu.
    tach(de_xuat) → {"nhieu": False = chon 1 cach | True = nhieu viec, ds: [cac cach], dau, cuoi: chu con lai} | None"""
from __future__ import annotations

import re

TOI_DA, DAI = 6, 320   # nhieu hon / dai hon thi khong thanh nut
SO = re.compile(r"(?:(?<=\s)|^)\(?([1-9])\)\s+")
CHON = re.compile(r"(?:(?<=[\s.;])|^)(?:bạn\s+)?chọn(?:\s+(?:1|một)(?:\s+trong\s+\w+)?(?:\s+cách)?)?\s*:\s*", re.I)
KHAC = re.compile(r"(?:[.;]\s+|\s[—–-]\s+)(?:hoặc|cách khác)\b\s*:?\s*", re.I)
MO_DAU = re.compile(r"^(?:đề xuất|nên|mặc định)\s*:\s*", re.I)
DUYET_HET = re.compile(r"^duyệt cả \w+\s*:$", re.I)   # da co o danh dau thi cau nay thua
HOAC_CUOI = re.compile(r"[\s,;.]*\bhoặc\s*$", re.I)


def _che(s: str) -> str:
    """Che chu trong ngoac (giu do dai) de khong tach nham "(… hoặc …)"."""
    return re.sub(r"\([^()]*\)", lambda m: "_" * len(m.group()), s)


def _het_cau(s: str) -> int:
    """Vi tri het cau dau tien (". " roi chu hoa); khong co → het chuoi."""
    return next((m.start() for m in re.finditer(r"[.!?]\s+(?=(\w))", _che(s)) if m.group(1).isupper()), len(s))


def _gon(s: str) -> str:
    s = s.strip(" \t\r\n.,;"); return s[:1].upper() + s[1:]


def _ra(ds: list[str], nhieu: bool, dau: str = "", cuoi: str = "") -> dict | None:
    ds = [_gon(x) for x in ds]
    if not 2 <= len(ds) <= TOI_DA or any(not 3 <= len(x) <= DAI for x in ds) or len(set(ds)) < len(ds): return None
    return {"nhieu": nhieu, "ds": ds, "dau": DUYET_HET.sub("", dau.strip()), "cuoi": cuoi.lstrip(" .;!?").rstrip()}


def tach(de_xuat: str) -> dict | None:
    s = " ".join(str(de_xuat or "").split())
    so = list(SO.finditer(s))
    if len(so) >= 2:   # "(1) …; (2) …"
        if [int(m.group(1)) for m in so] != list(range(1, len(so) + 1)): return None
        doan = [s[m.end():(so[i + 1].start() if i + 1 < len(so) else len(s))] for i, m in enumerate(so)]
        het = _het_cau(doan[-1]); cuoi = doan[-1][het:]; doan[-1] = doan[-1][:het]; dau = s[:so[0].start()]
        mot = CHON.search(dau) or any(HOAC_CUOI.search(x) for x in doan[:-1])
        return _ra([HOAC_CUOI.sub("", x) for x in doan], not mot, CHON.sub("", dau), cuoi)
    m = CHON.search(s)
    if m:   # "Chọn 1: A, HOẶC B" · "Bạn chọn: A / B"
        sau = s[m.end():]; het = _het_cau(sau); than = sau[:het]; che = _che(than)
        cat = next((c for c in (list(re.finditer(p, che)) for p in (r",?\s+HOẶC\s+", r"\s/\s", r",?\s+hoặc\s+")) if c), [])
        moc = [0, *[x for c in cat for x in c.span()], len(than)]
        return _ra([than[a:b] for a, b in zip(moc[::2], moc[1::2])], False, s[:m.start()], sau[het:])
    che = _che(s); cat = list(KHAC.finditer(che))   # "A — hoặc B" · "Nên: A. Cách khác: B"
    if not cat: return None
    moc = [0, *[x for c in cat for x in c.span()], len(s)]
    ds = [s[a:b] for a, b in zip(moc[::2], moc[1::2])]; ds[0] = MO_DAU.sub("", ds[0])
    het = _het_cau(ds[-1]); cuoi = ds[-1][het:]; ds[-1] = ds[-1][:het]
    return _ra(ds, False, "", cuoi)
