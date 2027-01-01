"""KHO CHUNG (06/12/2026) — cac may NGANG HANG, hoc hoi nhau qua GitHub (thay cho "may chinh ghi de may phu").

Hinh dung: 1 quyen so chung tren GitHub (nhanh `chung`). Moi may:
  1) chep code + skill + bai hoc + tri thuc cua minh vao nhanh rieng `may-<ma>` (vd may-M2), commit
  2) GOP nhanh rieng vao `chung` bang git (gop 3 chieu: ai sua cho nao thi giu cho do, KHONG de nhau)
  3) day len GitHub, roi chep phan MOI cua may khac tu `chung` ve may minh (sao luu tep cu truoc)
Hai may cung sua 1 cho → XUNG DOT: dung lai, KHONG ghi gi vao may, ghi data/kho_chung/xung_dot.txt de nguoi/Claude xu ly.

Lenh (dung o thu muc du an):
  py -X utf8 scripts/kho_chung.py           # THU: lam trong ban sao rieng, in tep se doi o may nay, KHONG day, KHONG ghi
  py -X utf8 scripts/kho_chung.py --that    # lam that: day len GitHub + chep thay doi cua may khac ve

Trong nhanh `chung`:
  code/<tep>               scripts, tool_profile, tai_lieu, chay.py... (giong danh sach CODE cua cum.py)
  skill/<tep>              skill tiktok-manager-van-hanh
  bai_hoc/<ma>.md          tasks/lessons.md cua tung may → may khac nhan ve tasks/lessons_<ma>.md
  tri_thuc/<ma>/<tep>      tri thuc tung may (kho kenh duyet, tu khoa...) → may khac GOP vao ban cua minh
  bo_nho/<tep>             (12/12) bo nho Claude cua du an (~/.claude/projects/<du an>/memory), CHUNG moi may;
                           tep "may-nay-*" rieng tung may. Muc moi → tu them dong tro vao MEMORY.md may nhan.
  so_viec/<ma>.md          (12/12) ~130 dong cua tasks/todo.md tung may → may kia nhan tasks/todo_<ma>.md
Khong co: data/lo_*, mat khau, cookie, may.json, cum.json, .mcp.json, nhat ky.
Lich: 30 phut/lan moi may (12/12, truoc 3 tieng). KHONG chep tay tep sang may kia — sua xong chay kho_chung --that.

Luat:
- Xoa tep o 1 may KHONG lan sang may khac (chi them/sua). Muon bo tep: ghi duong vao scripts/luu_tru.txt (12/12)
  → moi may tu chuyen vao data/luu_tru/ + go khoi nhanh chung.
- Tep tri thuc > 2 MB khong dua len (vd tim_link_99/danh_gia.jsonl 36 MB) — chong trung kenh da co /api/kenh cua cum.py.
- Lan dau cua 1 may moi: nhanh rieng bat dau tu the `goc` (moc code chung 06/12 00:51) de chi tinh phan may do sua SAU moc.
- Tri thuc CO CHU (cum.CHU_TRI_THUC: chu de thu, diem chu de, tu khoa): may khac nhan NGUYEN BAN cua may dang phu trach
  viec do (cum.ai_phu_trach) — 1 nguoi ghi, khong lo ban cu de len.
- Tri thuc json khac GOP 3 CHIEU theo tung khoa: may kia SUA khoa nao (so voi lan dong bo truoc) thi may nay nhan khoa do,
  khoa may kia khong dong toi thi giu ban may nay. jsonl / danh sach: hop dong. (Truoc 06/12: trung khoa luon giu ban
  may nhan → diem chu de may kia cap nhat KHONG BAO GIO sang duoc.)
- Nhan vien AI: prompt cac task lap lai nam o tac_vu_ai/<taskId>.md (chung). Truoc khi gop: task o may nay vua bi sua
  (SKILL.md moi hon) → chep vao tac_vu_ai/. Sau khi gop: chep tac_vu_ai/ → SKILL.md cac task da co o may nay.
  Task chua co o may nay: Claude tao bang scheduled-tasks theo tac_vu_ai/tac_vu_ai.json (xem tai_lieu/cum/BAT_DAU_O_DAY.md).
- Hai may day cung luc → may sau lay lai ban moi, gop lai (toi da 3 lan).
- Code web (web_bang.py, cum.py, web_*.py) doi → tu khoi dong lai web 8686 de chay code moi.
- Truoc khi gop: hoi cac may khac, may moi bao danh o may nao thi may nay cung biet (cum.hop_ds_may).
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
import cum  # noqa: E402  (dung lai: danh sach CODE, TRI_THUC, GOP, SKILL, may_nay, _gop_duyet, _tep_code)

KHO = "https://github.com/congtytiktokklt-ui/tiktok-manager-code.git"
THU_MUC = os.path.join(DA, "data", "kho_chung")
GIT_DIR = os.path.join(THU_MUC, "git")
TEP_XUNG_DOT = os.path.join(THU_MUC, "xung_dot.txt")
CHUNG = "chung"
GOC = "goc"
GIOI_HAN = 2 * 1024 * 1024
# 18/12: kho kenh dung chung (kenh_dat_gon.jsonl = kenh dat ca cum) gop theo cid, tran rieng 8 MB (2 may ~5000 kenh ~4 MB)
GOP_THEO_CID = ("data/tim_link_99/kenh_dat_gon.jsonl",)
# 20/12: gia tri moi khoa la 1 BAN GHI (vd quyet dinh tich xanh [kl, tk, ghi]) — KHONG noi danh sach 2 may vao nhau
# (gop3 cu noi → 4-6 cot → kiem_tich_xanh.ket_qua vo, gan kenh nick moi dung). Ca 2 may cung sua 1 khoa: "bo" thang.
GOP_NGUYEN_KHOA = ("data/tich_xanh_2210/quyet_dinh.json",)
# 23/12: anh chup ket qua 1 lan chay → lay NGUYEN BAN moi hon theo "luc" (gop3 noi danh sach 2 may + ngay cu: web bao "dat 1" ma liet ke 5 kenh, co ca @BBC cu)
BAN_MOI_NHAT = ("data/nghien_cuu/san_kenh_no_moi_nhat.json",)
GIOI_HAN_KHO_KENH = 8 * 1024 * 1024
TEP_LON = ("data/gemini_yt/da_xem.json",)   # 25/12: vuot 2 MB nen lang le ngung dong bo → may kia khong biet Gemini da xem gi
BO_QUA = (".bak", ".pyc", ".log", ".tam")


def la_tep_bo_qua(ten: str) -> bool:
    """11/12: tep sao luu kieu `x.py.bak_1012_nord` / `.bak_0712` (khong ket thuc bang .bak) cung khong dong bo.
    16/12: chan tuyet doi thu muc bi_mat va tep api_keys.json."""
    chuan = ten.replace("\\", "/").lower()
    if "/bi_mat/" in chuan or chuan.startswith("bi_mat/") or os.path.basename(chuan) == "api_keys.json":
        return True
    return ten.endswith(BO_QUA) or ".bak_" in os.path.basename(ten) or ".bak." in os.path.basename(ten)


def ma_may() -> str:
    return cum.may_nay()["ma_may"]


def git(*a, ok=True, ra=False):
    ma = ma_may()
    lenh = ["git", "-c", f"user.name=Tiktok {ma}", "-c", "user.email=noreply@users.noreply.github.com",
            "-c", "core.autocrlf=false", *a]
    r = subprocess.run(lenh, cwd=GIT_DIR if os.path.isdir(GIT_DIR) else DA, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(a)} loi:\n{r.stdout}\n{r.stderr}")
    return r if ra else r.stdout.strip()


def co_nhanh_xa(ten: str) -> bool:
    return git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{ten}", ok=False, ra=True).returncode == 0


def co_the(ten: str) -> bool:
    return git("rev-parse", "--verify", "--quiet", f"refs/tags/{ten}", ok=False, ra=True).returncode == 0


# ---------- tep cua may nay → cay git ----------
# ---------- 12/12: LUU TRU chung (thay cho xoa) ----------
# scripts/luu_tru.txt (code chung): moi dong 1 duong (tu thu muc du an; skill → "skill/<tep>").
# Moi may: tep co ten trong do → chuyen vao data/luu_tru/<duong> (khong mat, lay lai duoc) + go khoi nhanh chung.
# Truoc day "xoa o 1 may khong lan sang may kia" → tep cu bi chep nguoc lai mai.
TEP_LUU_TRU = os.path.join(DA, "scripts", "luu_tru.txt")
THU_MUC_LUU_TRU = os.path.join(DA, "data", "luu_tru")


def ds_luu_tru() -> set[str]:
    try:
        return {d.strip().replace("\\", "/") for d in open(TEP_LUU_TRU, encoding="utf-8")
                if d.strip() and not d.lstrip().startswith("#")}
    except OSError: return set()


def _duong_that(rel: str) -> str:
    if rel.startswith("bo_nho/"): return os.path.join(BO_NHO, rel[7:])
    return os.path.join(cum.SKILL, rel[6:]) if rel.startswith("skill/") else os.path.join(DA, rel)


def _nhanh_cua(rel: str) -> str:
    if rel.startswith("bo_nho/"): return rel
    return rel if rel.startswith("skill/") else "code/" + rel


def luu_tru_cuc_bo(that: bool) -> list[str]:
    """Chuyen tep trong danh sach luu tru vao data/luu_tru/ (chi khi --that)."""
    da = []
    for rel in sorted(ds_luu_tru()):
        f = _duong_that(rel)
        if not os.path.isfile(f): continue
        da.append(rel)
        if that:
            dich = os.path.join(THU_MUC_LUU_TRU, rel)
            os.makedirs(os.path.dirname(dich), exist_ok=True)
            if os.path.exists(dich): os.remove(dich)
            shutil.move(f, dich)
    return da


def tep_may_nay() -> dict[str, str | bytes]:
    """{duong trong nhanh: duong tuyet doi o may nay (hoac noi dung bytes)}"""
    ma = ma_may(); ra = {}; bo = ds_luu_tru()
    for rel in cum._tep_code():
        if not la_tep_bo_qua(rel) and rel not in bo: ra["code/" + rel] = os.path.join(DA, rel)
    for r, ds_tm, ds_tep in os.walk(cum.SKILL):
        ds_tm[:] = [d for d in ds_tm if d != "__pycache__"]
        for t in ds_tep:
            if la_tep_bo_qua(t): continue
            f = os.path.join(r, t); k = "skill/" + os.path.relpath(f, cum.SKILL).replace("\\", "/")
            if k not in bo: ra[k] = f
    bh = os.path.join(DA, "tasks", "lessons.md")
    if os.path.exists(bh): ra[f"bai_hoc/{ma}.md"] = bh
    try:
        import kho_du_lieu
        if os.path.exists(kho_du_lieu.TEP_KENH):
            if not os.path.exists(kho_du_lieu.TEP_KENH_GON) or os.path.getmtime(kho_du_lieu.TEP_KENH) > os.path.getmtime(kho_du_lieu.TEP_KENH_GON) + 60:
                kho_du_lieu.xuat_kenh_dat_gon()
    except Exception:
        pass
    for rel in cum.TRI_THUC + cum.GOP:
        f = os.path.join(DA, rel)
        if os.path.isfile(f) and os.path.getsize(f) <= (GIOI_HAN_KHO_KENH if rel in GOP_THEO_CID + TEP_LON else GIOI_HAN): ra[f"tri_thuc/{ma}/{rel}"] = f
    ra.update(ai_xuat())   # prompt nhan vien AI vua sua o may nay (bytes, chua ghi vao du an)
    # 12/12: bo nho Claude CHUNG (truoc: M1 31 muc, M2 5 muc → phien may nay khong biet nguoi dung da dan gi o may kia)
    if os.path.isdir(BO_NHO):
        for t in os.listdir(BO_NHO):
            if t.endswith(".md") and t != "MEMORY.md" and not t.startswith(BO_NHO_RIENG) and not la_tep_bo_qua(t) and ("bo_nho/" + t) not in bo:
                ra["bo_nho/" + t] = os.path.join(BO_NHO, t)
    # 12/12: so viec (todo) moi may → may kia doc tai cho tasks/todo_<ma>.md (khong phai SSH). Chi ~120 dong cuoi.
    td = os.path.join(DA, "tasks", "todo.md")
    if os.path.exists(td):
        dong = open(td, encoding="utf-8", errors="replace").read().splitlines()
        ra[f"so_viec/{ma}.md"] = ("\n".join(dong if len(dong) <= 132 else dong[:12] + ["…"] + dong[-120:]) + "\n").encode("utf-8")
    return ra


def doc(f):
    if isinstance(f, bytes): return f
    return open(f, "rb").read() if f and os.path.exists(f) else None


# ---------- nhan vien AI: tac_vu_ai/<id>.md <-> ~/.claude/scheduled-tasks/<id>/SKILL.md ----------
TASK_AI = os.path.join(os.path.expanduser("~"), ".claude", "scheduled-tasks")
# bo nho Claude cua du an nay (ten thu muc = duong dan du an, ':' '\' ' ' → '-'); tep "may-nay-*" la rieng tung may
BO_NHO = os.path.join(os.path.expanduser("~"), ".claude", "projects",
                      DA.replace(":", "-").replace("\\", "-").replace("/", "-").replace(" ", "-"), "memory")
BO_NHO_RIENG = ("may-nay-",)
TV_AI = os.path.join(DA, "tac_vu_ai")
NHA = os.path.expanduser("~")


def _tach_skill(nd: str) -> tuple[str, str]:
    """SKILL.md → (dau '---...---\n\n', than)."""
    if nd.startswith("---"):
        k = nd.find("\n---", 3)
        if k > 0:
            j = k + 4
            while j < len(nd) and nd[j] == "\n": j += 1
            return nd[:j], nd[j:]
    return "", nd


def _chuan(than: str) -> str:
    """Bo duong dan rieng may (C:\\Users\\<ten>) → %USERPROFILE%, bo khoang trang cuoi."""
    return than.replace(NHA, "%USERPROFILE%").replace(NHA.replace("\\", "/"), "%USERPROFILE%").rstrip() + "\n"


def ds_ai() -> list[dict]:
    try:
        with open(os.path.join(TV_AI, "tac_vu_ai.json"), encoding="utf-8") as f: return json.load(f).get("ds", [])
    except (OSError, ValueError): return []


def ai_xuat() -> dict[str, bytes]:
    """Task AI o may nay MOI SUA (SKILL.md moi hon tac_vu_ai/<id>.md, noi dung khac) → {duong code: noi dung moi}."""
    ra = {}
    for t in ds_ai():
        sk = os.path.join(TASK_AI, t["taskId"], "SKILL.md"); tv = os.path.join(TV_AI, t["taskId"] + ".md")
        if not os.path.exists(sk): continue
        than = _chuan(_tach_skill(open(sk, encoding="utf-8").read())[1])
        cu = open(tv, encoding="utf-8").read() if os.path.exists(tv) else None
        if cu is None or (than != cu and os.path.getmtime(sk) > os.path.getmtime(tv) + 5):
            ra["code/tac_vu_ai/" + t["taskId"] + ".md"] = than.encode("utf-8")
    return ra


def ai_nhap(that: bool) -> list[str]:
    """tac_vu_ai/<id>.md → than SKILL.md cac task DA CO o may nay (giu phan dau). Tra ve ds task da/se doi."""
    doi = []
    for t in ds_ai():
        sk = os.path.join(TASK_AI, t["taskId"], "SKILL.md"); tv = os.path.join(TV_AI, t["taskId"] + ".md")
        if not (os.path.exists(sk) and os.path.exists(tv)): continue
        dau, than = _tach_skill(open(sk, encoding="utf-8").read())
        moi = open(tv, encoding="utf-8").read()
        if _chuan(than) == moi: continue
        doi.append(t["taskId"])
        if that:
            sl = os.path.join(DA, "data", "sao_luu_code", "ai_" + time.strftime("%Y%m%d"), t["taskId"] + ".md")
            os.makedirs(os.path.dirname(sl), exist_ok=True); shutil.copy2(sk, sl)
            with open(sk + ".tam", "w", encoding="utf-8") as f: f.write(dau + moi)
            os.replace(sk + ".tam", sk)
    return doi


def ai_thieu() -> list[str]:
    """Task AI trong tac_vu_ai.json ma may nay chua tao (Claude can tao bang scheduled-tasks)."""
    # 12/12: task 'may': 'dien_thoai' chi may cam dien thoai (co C:\code\phone_tiktok) tao → may khac bo qua
    # (truoc day M1 bi nhac thieu 'bac-si-dien-thoai' moi lan chay)
    co_dt = os.path.isdir(r"C:\code\phone_tiktok")
    return [t["taskId"] for t in ds_ai()
            if not t.get("tam_dung") and (co_dt or t.get("may") != "dien_thoai")
            and not os.path.exists(os.path.join(TASK_AI, t["taskId"], "SKILL.md"))]


THUOC_TINH_GIT = (b"# 07/12: luu LF trong kho (M1 CRLF / M2 LF tung lam xung dot ca tep)\n* text=auto\n*.bat text eol=crlf\n*.cmd text eol=crlf\n*.ps1 text eol=crlf\n"
                  # 08/12: so CHI VIET THEM (2 may cung them dong cuoi so → xung dot moi sang, M2 ket 07-08/12)
                  # → merge=union: giu dong cua CA HAI may. Chi dung cho so/nhat ky, KHONG dung cho code.
                  b"code/tai_lieu/cong_ty/03_so_thi_nghiem.md merge=union\n"
                  b"code/tai_lieu/cong_ty/04_so_tri_thuc*.md merge=union\n"
                  b"bai_hoc/*.md merge=union\n"
                  b"bo_nho/*.md merge=union\n"   # 12/12: 2 may cung sua 1 muc nho → giu ca hai, khong ket dong bo
                  b"*.jsonl merge=union\n")


def giong(a, b) -> bool:
    """Bang nhau, khong tinh khac biet xuong dong CRLF / LF."""
    if a is None or b is None: return a is b
    return a == b or a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n")


def ghi_vao_cay(ds: dict[str, str]) -> int:
    n = 0
    for rel, f in ds.items():
        dich = os.path.join(GIT_DIR, rel); moi = doc(f)
        if moi is None or giong(doc(dich), moi): continue
        os.makedirs(os.path.dirname(dich), exist_ok=True)
        open(dich, "wb").write(moi); n += 1
    return n


# ---------- nhanh chung → may nay ----------
def gop3(goc, toi, ho):
    """Gop 3 chieu: `ho` (may kia) SUA gi so voi `goc` (ban may kia lan dong bo truoc) thi lay, con lai giu `toi`."""
    if isinstance(toi, dict) and isinstance(ho, dict):
        goc = goc if isinstance(goc, dict) else {}
        moi = dict(toi)
        for k, v in ho.items():
            if k not in goc or goc[k] != v:   # may kia them / sua khoa k
                moi[k] = gop3(goc.get(k), toi[k], v) if k in toi else v
        return moi   # may kia xoa khoa → khong lan sang (giong luat xoa tep)
    if isinstance(toi, list) and isinstance(ho, list):
        return toi + [x for x in ho if x not in toi]
    return ho if ho != goc else toi


def gon_viec_gemini(ds: list) -> list:
    """1 viec giao Gemini con nhieu ban (cho / dang_chay / xong) sau khi gop 2 may → giu ban moi nhat: xong > lan thu cao > dang chay."""
    tot = {}
    for i, x in enumerate(ds):
        k = (x.get("noi_dung"), x.get("luc") or x.get("ly_do"))
        diem = (x.get("trang_thai") == "xong", x.get("xong_luc") or "", int(x.get("lan_thu") or 0), x.get("trang_thai") == "dang_chay", bool(x.get("phan_bien")), i)
        if k not in tot or diem > tot[k][0]: tot[k] = (diem, tot[k][1] if k in tot else i, x)
    return [v[2] for v in sorted(tot.values(), key=lambda v: v[1])]


def _gop_tri_thuc(rel: str, cua_toi: bytes | None, cua_ho: bytes, goc: bytes | None = None) -> bytes | None:
    """Tra ban moi cho may nay (None = giu nguyen). goc = ban cua may kia o lan dong bo truoc (de biet may kia SUA gi)."""
    if cua_toi is None: return cua_ho
    try:
        if rel in cum.GOP:
            moi = cum._gop_duyet(json.loads(cua_toi), json.loads(cua_ho))
            return json.dumps(moi, ensure_ascii=False, indent=1).encode("utf-8")
        if rel in GOP_THEO_CID:   # 18/12: gop theo cid (truoc gop theo dong → trung cid, tep phinh qua 2 MB, ngung dong bo)
            dong = [d for d in cua_toi.decode("utf-8").splitlines() if d.strip()]; co = set()
            for d in dong:
                try: co.add(json.loads(d).get("cid"))
                except ValueError: pass
            them = {}
            for d in cua_ho.decode("utf-8").splitlines():
                try: cid = json.loads(d).get("cid")
                except ValueError: continue
                if cid and cid not in co: them[cid] = d
            return ("\n".join(dong + list(them.values())) + "\n").encode("utf-8") if them else None
        if rel in BAN_MOI_NHAT:
            a, b = json.loads(cua_toi), json.loads(cua_ho)
            return cua_ho if str(b.get("luc") or "") > str(a.get("luc") or "") else None
        if rel in GOP_NGUYEN_KHOA:
            a, b = json.loads(cua_toi), json.loads(cua_ho)
            if not (isinstance(a, dict) and isinstance(b, dict)): return None
            g = json.loads(goc) if goc else {}
            g = g if isinstance(g, dict) else {}
            moi = dict(a)
            for k, v in b.items():
                if k in g and g[k] == v: continue          # may kia khong sua khoa nay
                if k in a and a[k] != v and k in g and a[k] != g[k]:   # ca 2 may cung sua → "bo" thang
                    if isinstance(a[k], list) and a[k][:1] == ["bo"]: continue
                moi[k] = v
            return None if moi == a else json.dumps(moi, ensure_ascii=False, indent=1).encode("utf-8")
        if rel.endswith(".jsonl"):
            dong = cua_toi.decode("utf-8").splitlines(); co = set(dong)
            them = [d for d in cua_ho.decode("utf-8").splitlines() if d.strip() and d not in co]
            return ("\n".join(dong + them) + "\n").encode("utf-8") if them else None
        if rel.endswith(".json"):
            a, b = json.loads(cua_toi), json.loads(cua_ho)
            if type(a) is not type(b) or not isinstance(a, (dict, list)): return None
            if goc: moi = gop3(json.loads(goc), a, b)
            elif isinstance(a, dict): moi = {**b, **a}   # chua co ban truoc de so → an toan: chi them khoa moi
            else: moi = a + [x for x in b if x not in a]
            if rel.replace("\\", "/").endswith("gemini_yt/hang_doi.json") and isinstance(moi, dict):
                moi["ds"] = gon_viec_gemini(moi.get("ds") or [])
            return None if moi == a else json.dumps(moi, ensure_ascii=False, indent=1).encode("utf-8")
    except Exception as loi:
        print(f"  [!] khong gop duoc {rel}: {loi} → giu ban may nay")
    return None


def _ban_goc(nhanh: str, rel: str) -> bytes | None:
    """Noi dung 1 tep trong nhanh rieng cua may nay (= ban chung o lan dong bo truoc)."""
    r = subprocess.run(["git", "show", f"{nhanh}:{rel}"], cwd=GIT_DIR, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def thay_doi_ve_may(goc_nhanh: str | None = None) -> list[tuple[str, bytes]]:
    """Doc cay `chung` dang checkout, tra [(duong tuyet doi o may nay, du lieu moi)].
    goc_nhanh: commit cua lan dong bo truoc (de gop tri thuc 3 chieu)."""
    ma = ma_may(); doi = {}; bo = {_nhanh_cua(x) for x in ds_luu_tru()}
    for r, ds_tm, ds_tep in os.walk(GIT_DIR):
        ds_tm[:] = [d for d in ds_tm if d != ".git"]
        for t in ds_tep:
            f = os.path.join(r, t); rel = os.path.relpath(f, GIT_DIR).replace("\\", "/")
            if rel in bo: continue
            loai, _, con = rel.partition("/")
            moi = doc(f)
            if loai == "code": dich = os.path.join(DA, con)
            elif loai == "skill": dich = os.path.join(cum.SKILL, con)
            elif loai == "bai_hoc":
                khac = con[:-3]
                if khac == ma: continue
                dich = os.path.join(DA, "tasks", f"lessons_{khac}.md")
            elif loai == "so_viec":
                khac = con[:-3]
                if khac == ma: continue
                dich = os.path.join(DA, "tasks", f"todo_{khac}.md")
            elif loai == "bo_nho":
                if con.startswith(BO_NHO_RIENG): continue
                dich = os.path.join(BO_NHO, con)
            elif loai == "tri_thuc":
                khac, _, tep = con.partition("/")
                if khac == ma or tep not in cum.TRI_THUC + cum.GOP: continue
                dich = os.path.join(DA, tep)
                if tep in cum.CHU_TRI_THUC:   # tri thuc co chu: chi nhan nguyen ban tu may dang phu trach
                    chu = cum.ai_phu_trach(cum.CHU_TRI_THUC[tep])
                    if khac != chu or chu == ma: continue
                    if not giong(doc(dich), moi): doi[dich] = moi
                    continue
                goc = _ban_goc(goc_nhanh, rel) if goc_nhanh else None
                moi = _gop_tri_thuc(tep, doi.get(dich, doc(dich)), moi, goc)   # 2+ may → gop lan luot
                if moi is None: continue
            else: continue
            if not giong(doc(dich), moi): doi[dich] = moi
    return list(doi.items())


def muc_luc_bo_nho() -> list[str]:
    """Muc nho moi nhan tu may kia ma MEMORY.md may nay chua tro toi → them 1 dong tro (ten + description)."""
    ml = os.path.join(BO_NHO, "MEMORY.md")
    if not os.path.isdir(BO_NHO): return []
    cu = open(ml, encoding="utf-8").read() if os.path.exists(ml) else ""
    them = []
    bo = ds_luu_tru()
    for t in sorted(os.listdir(BO_NHO)):
        if not t.endswith(".md") or t == "MEMORY.md" or f"({t})" in cu or ("bo_nho/" + t) in bo: continue
        nd = open(os.path.join(BO_NHO, t), encoding="utf-8", errors="replace").read()
        ten = next((d.split(":", 1)[1].strip() for d in nd.splitlines() if d.startswith("name:")), t[:-3])
        mo_ta = next((d.split(":", 1)[1].strip() for d in nd.splitlines() if d.startswith("description:")), "")
        them.append(f"- [{ten}]({t}) — {mo_ta}")
    if them:
        with open(ml, "a", encoding="utf-8") as f: f.write(("" if cu.endswith("\n") or not cu else "\n") + "\n".join(them) + "\n")
    return them


def _hong(d, moi) -> str:
    """20/12: kiem tep nhan tu may kia TRUOC khi ghi — .py phai bien dich duoc, .json phai doc duoc (tranh 1 tep hong lam ca cum hong)."""
    try:
        if d.endswith(".py"): compile(moi.decode("utf-8-sig"), d, "exec")
        elif d.endswith(".json"): json.loads(moi.decode("utf-8-sig"))
    except Exception as loi:
        return f"{type(loi).__name__}: {str(loi)[:120]}"
    return ""


def _khoa_duong(p: str) -> str: return os.path.normcase(os.path.normpath(p))


def _ban_chup(ds: dict) -> dict:
    """{duong dan that: noi dung vua chep vao cay git} cho code, skill, bo nho (tri thuc thi gop bang ban doc ngay luc do)."""
    return {_khoa_duong(f): doc(os.path.join(GIT_DIR, rel)) for rel, f in ds.items() if isinstance(f, str) and rel.startswith(("code/", "skill/", "bo_nho/"))}


def sua_giua_chung(doi, chup: dict) -> tuple[list, list, list]:
    """26/12: tep nguoi/phien khac vua sua SAU luc chup thi KHONG ghi de (23/12 tai_truoc.py, 24/12 loi_bao.py bi mat phan vua sua).
    chup = {duong dan that: noi dung luc chup}. → (ghi duoc, giu: chi may nay sua, lech: ca 2 may cung sua)."""
    ghi, giu, lech = [], [], []
    for d, moi in doi:
        k = _khoa_duong(d)
        if k not in chup or giong(doc(d), chup[k]): ghi.append((d, moi))
        elif giong(moi, chup[k]): giu.append(d)
        else: lech.append(d)
    return ghi, giu, lech


def cho_ap_nang_cap(phut=12) -> bool:
    """26/12: nang_cap.py dang thu ban moi tren ma that (vai phut) → doi xong moi chup, khong day ban chua biet dat hay hong."""
    import khoa_viec
    het = time.time() + phut * 60
    while any(str(x.get("phien", "")).startswith("nang-cap-") for x in khoa_viec._doc()):
        if time.time() > het: return False
        time.sleep(10)
    return True


def ghi_ve_may(doi, sot: list | None = None) -> str:
    """sot: nhan ten tep KHONG ghi vi vua bi sua trong luc nen ban sao (may giay) — doc lai ngay truoc khi thay tung tep."""
    import gon_may
    truoc = {d: doc(d) for d, _ in doi}
    hong = [(d, _hong(d, moi)) for d, moi in doi]
    hong = [(d, l) for d, l in hong if l]
    if hong:
        with open(os.path.join(DA, "data", "kho_chung", "xung_dot.txt"), "a", encoding="utf-8") as f:
            for d, l in hong: f.write(f"{time.strftime('%d/%m %H:%M')} BO QUA tep hong tu may kia (giu ban cu): {d} — {l}\n")
        print(f"  ⚠ Bo qua {len(hong)} tep hong (giu ban cu): " + ", ".join(os.path.basename(d) for d, _ in hong))
        bo = {d for d, _ in hong}; doi = [(d, m) for d, m in doi if d not in bo]
    moc = os.path.join(DA, "data", "sao_luu_code", "kho_chung_" + time.strftime("%Y%m%d_%H%M%S") + "_" + str(os.getpid()))
    ds = []
    for d, moi in doi:
        if os.path.exists(d):
            if d.startswith(DA): sl = os.path.join(moc, os.path.relpath(d, DA))
            elif d.startswith(BO_NHO): sl = os.path.join(moc, "_bo_nho", os.path.basename(d))
            else: sl = os.path.join(moc, "_skill", os.path.relpath(d, cum.SKILL))
            ten = os.path.relpath(sl, moc).replace(os.sep, "/")
            if ten.startswith("../"):
                raise ValueError("Đường dẫn bản sao nằm ngoài kho")
            ds.append((d, ten))
    if len({ten for _,ten in ds}) != len(ds):
        raise ValueError("Trùng tên trong bản sao, chưa ghi tệp mới")
    ban_cu = gon_may.sao_code(moc, ds) if ds else "không có tệp cũ"
    for d, moi in doi:
        os.makedirs(os.path.dirname(d), exist_ok=True)
        tam = d + ".tam"
        with open(tam, "wb") as f: f.write(moi)
        if not giong(doc(d), truoc[d]):
            os.remove(tam)
            if sot is not None: sot.append(d)
            continue
        os.replace(tam, d)
    return ban_cu


CODE_WEB = ("scripts/web_bang.py", "scripts/cum.py", "scripts/web_tong_quan.py", "scripts/web_video.py", "scripts/xuat_web_tinh.py")


def tep_web_dung() -> set[str]:
    """29/12: moi tep scripts/*.py ma web_*.py goi thang (thi_dua, phat_hien, so_thi_nghiem…). Truoc: chi nap lai khi doi web_*.py → sua cach tinh so ma web van tra so cu."""
    ten = set(); web = [f for f in os.listdir(S) if f.startswith("web_") and f.endswith(".py")]
    for f in web:
        try: chu = open(os.path.join(S, f), encoding="utf-8").read()
        except OSError: continue
        for m in re.finditer(r"^\s*(?:from (\w+) import|import ([\w, ]+))|; import (\w+)", chu, re.M):
            ten |= {x.split(" as ")[0].strip() for x in (m[1] or m[2] or m[3]).split(",")}
    return set(CODE_WEB) | {"scripts/" + f for f in web} | {f"scripts/{t}.py" for t in ten if os.path.exists(os.path.join(S, t + ".py"))}


def _gop_vao_chung(ma: str, rieng: str) -> int:
    """Checkout `chung` moi nhat roi gop nhanh rieng vao. 0 = ok, 2 = xung dot (da ghi tep xung dot)."""
    git("checkout", "--quiet", "-B", CHUNG, f"origin/{CHUNG}")
    # 07/12: -Xrenormalize — M1 tung commit CRLF, M2 commit LF → git thay "ca tep bi sua" → xung dot moi sang.
    # Nhanh chung co .gitattributes (* text=auto) de tu nay ca 2 may deu luu LF; renormalize lo cac commit cu.
    r = git("merge", "-Xrenormalize", "--no-edit", "-m", f"{ma}: gop vao chung {time.strftime('%d/%m %H:%M')}", rieng, ok=False, ra=True)
    if r.returncode == 0:
        if os.path.exists(TEP_XUNG_DOT): os.remove(TEP_XUNG_DOT)
        return 0
    xd = git("diff", "--name-only", "--diff-filter=U")
    git("merge", "--abort", ok=False)
    open(TEP_XUNG_DOT, "w", encoding="utf-8").write(
        f"{time.strftime('%d/%m/%Y %H:%M')} may {ma}: XUNG DOT khi gop {rieng} vao {CHUNG}. Khong ghi gi vao may.\n"
        f"Tep xung dot (2 may cung sua 1 cho):\n{xd}\n\nXu ly: mo {GIT_DIR}, git checkout {CHUNG}, git merge {rieng}, sua tay, commit, push.\n")
    print(f"  [XUNG DOT] {xd.replace(chr(10), ', ')} → dung, xem {TEP_XUNG_DOT}")
    return 2


def kiem_kho():
    # Khong tu dong don thu muc Git: co the co tep sua tay hoac dang gop do.
    if git("status", "--porcelain", "--untracked-files=all"):
        print("  DUNG: kho dong bo co tep chua luu. Giu nguyen de kiem tra.")
        return False
    for ten in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply", "rebase-merge"):
        if os.path.exists(os.path.join(GIT_DIR, ".git", ten)):
            print("  DUNG: Git dang xu ly", ten)
            return False
    return True


def giu_nhanh(nhanh):
    # Luu dau nhanh chua day (vd ket qua chay thu) truoc khi bat dau vong moi.
    cu = git("rev-parse", "--verify", "--quiet", "refs/heads/" + nhanh, ok=False)
    if cu and (not co_nhanh_xa(nhanh) or git("merge-base", "--is-ancestor", cu,
            "origin/" + nhanh, ok=False, ra=True).returncode):
        git("update-ref", "refs/luu-tru/" + nhanh + "/" + cu, cu)


def giu_code_hong(ds: dict) -> list[str]:
    """30/12: chay bai thu lien quan truoc khi gui .py vua sua sang may kia. Hong → giu lai moi .py vua sua o may nay, phan con lai van dong bo."""
    if os.environ.get("TTM_TU_DONG") == "nhap": return []   # dang o trong mot bai thu → khong goi bai thu long nhau
    doi = [r for r, f in ds.items() if r.startswith("code/scripts/") and r.count("/") == 2 and r.endswith(".py") and isinstance(f, str) and not giong(doc(os.path.join(GIT_DIR, r)), doc(f))]
    bao = os.path.join(THU_MUC, "code_giu_lai.txt")
    if doi:
        import chay_test
        hong = {os.path.basename(r): l for r in doi if (l := _hong(r, doc(ds[r])))} or chay_test.chay(chay_test.lien_quan(doi))
        if hong:
            print(f"  [!] Bai thu HONG → chua gui {len(doi)} tep code: " + ", ".join(hong))
            with open(bao, "w", encoding="utf-8") as f: f.write(time.strftime("%d/%m %H:%M") + "\nGiữ lại: " + ", ".join(map(os.path.basename, doi)) + "\n\n" + "\n\n".join(f"{t}\n{l}" for t, l in hong.items()))
            return doi
        print(f"  Thu {len(doi)} tep code vua sua: dat")
    if os.path.exists(bao): os.remove(bao)
    return []


CHO_LUOT_TRUOC = 15 * 60   # giay; task Windows bi cat sau 30 phut nen khong cho lau hon


@contextlib.contextmanager
def _mot_luot():
    """01/01: 2 luot chay chong nhau (cach 12 giay) cung dung 1 thu muc git → 1 luot bi tu choi, bao loi.
    Moi luc chi 1 luot; luot sau CHO. Khoa tep cua Windows tu nha khi tien trinh chet → khong bao gio ket khoa.
    yield False = cho qua lau ma luot truoc chua xong."""
    import msvcrt
    os.makedirs(THU_MUC, exist_ok=True)
    with open(os.path.join(THU_MUC, "dang_chay.lock"), "a+b") as f:
        het = time.time() + CHO_LUOT_TRUOC; bao = False
        while True:
            f.seek(0)
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
            except OSError:
                if time.time() >= het:
                    yield False; return
                if not bao: print("  Luot dong bo khac dang chay → cho no xong.", flush=True); bao = True
                time.sleep(1)
        try:
            yield True
        finally:
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def chay(that=False) -> int:
    with _mot_luot() as duoc:
        if duoc: return _chay(that)
    print(f"  [!] Cho {CHO_LUOT_TRUOC // 60} phut ma luot dong bo truoc chua xong (co the bi treo) → bo luot nay.")
    return 1


def _chay(that=False) -> int:
    if cum.la_ban_nhap(): print("Bản nháp nâng cấp không được đồng bộ sang máy khác."); return 3   # 25/12
    ma = ma_may(); rieng = f"may-{ma}"
    print(f"[{time.strftime('%d/%m %H:%M')}] KHO CHUNG — may {ma} ({'THAT' if that else 'THU'})")
    os.makedirs(THU_MUC, exist_ok=True)
    try: cum.hop_ds_may(that)   # may moi bao danh o may khac → may nay cung biet
    except Exception as loi: print(f"  [!] khong hop duoc danh sach may: {loi}")
    if not os.path.isdir(os.path.join(GIT_DIR, ".git")):
        subprocess.run(["git", "clone", "--quiet", KHO, GIT_DIR], check=True)
    if not kiem_kho(): return 2
    if that and not cho_ap_nang_cap(): print("  Đang áp bản nâng cấp quá lâu → để lượt sau."); return 0
    for lan_f in range(4):   # 11/12: 10/12 + 11/12 luc 06:00/06:15 ca 2 may sap o buoc nay (nghi mang/GitHub chap chon) → thu lai, khong bo cuoc ngay
        try:
            git("fetch", "--quiet", "origin"); break
        except RuntimeError as loi:
            print(f"  [!] fetch loi lan {lan_f + 1}/4: {str(loi)[:300]}", flush=True)
            if lan_f == 3: raise
            time.sleep(90)
    if not kiem_kho(): return 2
    for nh in (rieng, CHUNG): giu_nhanh(nh)

    # 1) nhanh rieng cua may nay
    lan_dau_ca_kho = not co_nhanh_xa(CHUNG)
    if co_nhanh_xa(rieng): git("checkout", "--quiet", "-B", rieng, f"origin/{rieng}")
    elif lan_dau_ca_kho: git("switch", "--quiet", "--orphan", rieng)
    else: git("checkout", "--quiet", "-B", rieng, GOC if co_the(GOC) else f"origin/{CHUNG}")
    goc_nhanh = git("rev-parse", "HEAD", ok=False) or None     # = ban chung lan dong bo truoc (goc gop 3 chieu)
    try:   # 12/12: so viec > 25 KB → tu chuyen phan cu sang tasks/cu/ (phien AI doc it hon)
        import gon_so
        g = gon_so.gon(that)
        if g: print(f"  Gon so viec: {g} dong cu → tasks/cu/")
    except Exception as loi: print(f"  [!] gon so loi: {loi}")
    lt = luu_tru_cuc_bo(that)
    if lt: print(f"  Luu tru (data/luu_tru/): {len(lt)} tep{'' if that else ' (THU: chua chuyen)'}")
    may_nay_co = tep_may_nay(); giu_code = [may_nay_co.pop(r) for r in giu_code_hong(may_nay_co)]; n = ghi_vao_cay(may_nay_co)
    chup = _ban_chup(may_nay_co)
    for rel in ds_luu_tru():   # go khoi nhanh → gop vao chung = xoa o chung → may kia cung luu tru
        if os.path.isfile(os.path.join(GIT_DIR, _nhanh_cua(rel))):
            git("rm", "-q", "--cached", "--ignore-unmatch", _nhanh_cua(rel)); os.remove(os.path.join(GIT_DIR, _nhanh_cua(rel))); n += 1
    # 07/12: M1 commit CRLF, M2 commit LF → git thay ca tep bi sua → xung dot moi sang. Chuan hoa: luu LF trong kho.
    ga = os.path.join(GIT_DIR, ".gitattributes")
    if doc(ga) != THUOC_TINH_GIT:
        open(ga, "wb").write(THUOC_TINH_GIT); git("add", ".gitattributes"); git("add", "--renormalize", ".")
    git("add", "-A")
    if git("status", "--porcelain"):
        git("commit", "--quiet", "-m", f"{ma}: code/tri thuc {time.strftime('%d/%m %H:%M')}")
    print(f"  May nay: {n} tep moi/sua so voi lan truoc")

    # 2) gop vao chung + day (may khac vua day truoc → lay lai, gop lai, toi da 3 lan)
    for lan in range(3):
        if lan_dau_ca_kho:
            git("checkout", "--quiet", "-B", CHUNG, rieng); git("tag", "-f", GOC)
            print(f"  Kho chua co nhanh `{CHUNG}` → tao tu may {ma}, danh dau the `{GOC}`")
        elif _gop_vao_chung(ma, rieng): return 2
        if not that: break
        r = git("push", "--quiet", "origin", rieng, CHUNG, ok=False, ra=True)
        if r.returncode == 0: break
        if any(x in r.stderr.lower() for x in ("wincredman", "could not read username", "authentication failed")):
            print("  Git chưa xác thực ở phiên này. Chạy tác vụ Windows kho chung 6h00 trong phiên của chủ máy.")
            return 1
        print(f"  Day chua duoc (may khac vua day?) → lay lai ban moi, gop lai ({lan + 1}/3)")
        git("fetch", "--quiet", "origin")
    else:
        print("  [!] Day that bai 3 lan → de lan sau."); return 1
    if that and lan_dau_ca_kho: git("push", "--quiet", "origin", f"refs/tags/{GOC}")

    # 3) phan moi ve may nay
    doi = thay_doi_ve_may(goc_nhanh)
    print(f"  Tu may khac ve may nay: {len(doi)} tep")
    for d, _ in doi[:40]: print("   ~", os.path.relpath(d, DA) if d.startswith(DA) else d)
    if not that:
        ai = ai_nhap(False)
        if ai: print(f"  Nhan vien AI se cap nhat loi dan: {ai}")
        print("  (THU) chua day GitHub, chua ghi gi. Them --that de lam that.")
        return 0
    kg = {_khoa_duong(f) for f in giu_code}; doi = [(d, m) for d, m in doi if _khoa_duong(d) not in kg]   # tep dang giu: khong de ban chung ghi de
    doi, giu, lech = sua_giua_chung(doi, chup); lech += giu_code   # doc lai NGAY truoc khi ghi; con tep giu → nhanh rieng dung cho cu
    sot = []; ban_cu = ghi_ve_may(doi, sot) if doi else ""
    lech += sot; doi = [(d, m) for d, m in doi if d not in sot]   # sot = ca 2 may cung sua → luot sau git gop
    if giu or lech: print("  Giu ban vua sua tren may nay (luot sau gui): " + ", ".join(os.path.basename(x) for x in giu + lech))
    if doi: print(f"  Da ghi {len(doi)} tep. Ban cu: {ban_cu}")
    ml = muc_luc_bo_nho()
    if ml: print(f"  Bo nho Claude: them {len(ml)} muc vao MEMORY.md")
    ai = ai_nhap(True)
    if ai: print(f"  Da cap nhat loi dan nhan vien AI: {ai}")
    thieu = ai_thieu()
    if thieu:
        print(f"  [VIEC CHO CLAUDE] may nay chua co nhan vien AI: {thieu} → tao theo tac_vu_ai/tac_vu_ai.json")
        with open(os.path.join(THU_MUC, "ai_thieu.txt"), "w", encoding="utf-8") as f: f.write("\n".join(thieu) + "\n")
    elif os.path.exists(os.path.join(THU_MUC, "ai_thieu.txt")): os.remove(os.path.join(THU_MUC, "ai_thieu.txt"))
    # nhanh rieng theo kip chung (lan sau chi tinh phan may nay MOI sua)
    # Ca 2 may cung sua 1 tep trong luc chay → de nhanh rieng dung cho cu, luot sau git gop 3 chieu (theo kip ngay = xoa phan may kia)
    if not lech:
        git("checkout", "--quiet", rieng); git("merge", "--quiet", "--ff-only", CHUNG)
        git("push", "--quiet", "origin", rieng)
    # 12/12: moi scripts/web_*.py (web_app, web_quyen, web_chat…) cung can khoi dong lai, khong chi CODE_WEB
    dung = tep_web_dung()
    if any(os.path.relpath(d, DA).replace("\\", "/") in dung for d, _ in doi if d.startswith(DA)):
        print("  " + cum.khoi_dong_lai_web())
    try:   # 14/12: chu de Antigravity de xuat (o bat ky may nao) → may chu viec nghien_cuu_chu_de them vao thu_chu_de (tim_kenh)
        import antigravity
        n_ag = antigravity.nhan_chu_de_moi(True)
        if n_ag: print(f"  Nhan {n_ag} chu de moi tu Antigravity → thu_chu_de.json (tim_kenh)")
    except Exception as loi: print(f"  [!] nhan chu de Antigravity loi: {loi}")
    print("  XONG." if not giu_code else "  XONG, tru code dang giu (data/kho_chung/code_giu_lai.txt).")
    return 4 if giu_code else 0   # khac 0 → den do, may tu goi AI sua


if __name__ == "__main__":
    try:
        sys.exit(chay("--that" in sys.argv[1:]))
    except SystemExit: raise
    except BaseException:
        import traceback
        print("  [LOI] kho_chung sap:\n" + traceback.format_exc(), flush=True)   # 11/12: ghi ca nguyen nhan vao log de lan sau tra duoc
        sys.exit(1)
