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
Khong co: data/lo_*, mat khau, cookie, may.json, cum.json, .mcp.json, nhat ky, todo.md.

Luat:
- Xoa tep o 1 may KHONG lan sang may khac (chi them/sua). Muon xoa han: xoa tay trong nhanh chung.
- Tep tri thuc > 2 MB khong dua len (vd tim_link_99/danh_gia.jsonl 36 MB) — chong trung kenh da co /api/kenh cua cum.py.
- Lan dau cua 1 may moi: nhanh rieng bat dau tu the `goc` (moc code chung 06/12 00:51) de chi tinh phan may do sua SAU moc.
"""
from __future__ import annotations

import json
import os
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
BO_QUA = (".bak", ".pyc", ".log", ".tam")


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
def tep_may_nay() -> dict[str, str]:
    """{duong trong nhanh: duong tuyet doi o may nay}"""
    ma = ma_may(); ra = {}
    for rel in cum._tep_code():
        if not rel.endswith(BO_QUA): ra["code/" + rel] = os.path.join(DA, rel)
    for r, ds_tm, ds_tep in os.walk(cum.SKILL):
        ds_tm[:] = [d for d in ds_tm if d != "__pycache__"]
        for t in ds_tep:
            if t.endswith(BO_QUA): continue
            f = os.path.join(r, t); ra["skill/" + os.path.relpath(f, cum.SKILL).replace("\\", "/")] = f
    bh = os.path.join(DA, "tasks", "lessons.md")
    if os.path.exists(bh): ra[f"bai_hoc/{ma}.md"] = bh
    for rel in cum.TRI_THUC + cum.GOP:
        f = os.path.join(DA, rel)
        if os.path.isfile(f) and os.path.getsize(f) <= GIOI_HAN: ra[f"tri_thuc/{ma}/{rel}"] = f
    return ra


def doc(f):
    return open(f, "rb").read() if os.path.exists(f) else None


def ghi_vao_cay(ds: dict[str, str]) -> int:
    n = 0
    for rel, f in ds.items():
        dich = os.path.join(GIT_DIR, rel); moi = doc(f)
        if moi is None or doc(dich) == moi: continue
        os.makedirs(os.path.dirname(dich), exist_ok=True)
        open(dich, "wb").write(moi); n += 1
    return n


# ---------- nhanh chung → may nay ----------
def _gop_tri_thuc(rel: str, cua_toi: bytes | None, cua_ho: bytes) -> bytes | None:
    """Tra ban moi cho may nay (None = giu nguyen)."""
    if cua_toi is None: return cua_ho
    try:
        if rel in cum.GOP:
            moi = cum._gop_duyet(json.loads(cua_toi), json.loads(cua_ho))
            return json.dumps(moi, ensure_ascii=False, indent=1).encode("utf-8")
        if rel.endswith(".jsonl"):
            dong = cua_toi.decode("utf-8").splitlines(); co = set(dong)
            them = [d for d in cua_ho.decode("utf-8").splitlines() if d.strip() and d not in co]
            return ("\n".join(dong + them) + "\n").encode("utf-8") if them else None
        if rel.endswith(".json"):
            a, b = json.loads(cua_toi), json.loads(cua_ho)
            if isinstance(a, dict) and isinstance(b, dict): moi = {**b, **a}          # trung khoa → giu cua may nay
            elif isinstance(a, list) and isinstance(b, list): moi = a + [x for x in b if x not in a]
            else: return None
            return None if moi == a else json.dumps(moi, ensure_ascii=False, indent=1).encode("utf-8")
    except Exception as loi:
        print(f"  [!] khong gop duoc {rel}: {loi} → giu ban may nay")
    return None


def thay_doi_ve_may() -> list[tuple[str, bytes]]:
    """Doc cay `chung` dang checkout, tra [(duong tuyet doi o may nay, du lieu moi)]."""
    ma = ma_may(); doi = {}
    for r, ds_tm, ds_tep in os.walk(GIT_DIR):
        ds_tm[:] = [d for d in ds_tm if d != ".git"]
        for t in ds_tep:
            f = os.path.join(r, t); rel = os.path.relpath(f, GIT_DIR).replace("\\", "/")
            loai, _, con = rel.partition("/")
            moi = doc(f)
            if loai == "code": dich = os.path.join(DA, con)
            elif loai == "skill": dich = os.path.join(cum.SKILL, con)
            elif loai == "bai_hoc":
                khac = con[:-3]
                if khac == ma: continue
                dich = os.path.join(DA, "tasks", f"lessons_{khac}.md")
            elif loai == "tri_thuc":
                khac, _, tep = con.partition("/")
                if khac == ma or tep not in cum.TRI_THUC + cum.GOP: continue
                dich = os.path.join(DA, tep)
                moi = _gop_tri_thuc(tep, doi.get(dich, doc(dich)), moi)   # 2+ may → gop lan luot
                if moi is None: continue
            else: continue
            if doc(dich) != moi: doi[dich] = moi
    return list(doi.items())


def ghi_ve_may(doi) -> str:
    moc = os.path.join(DA, "data", "sao_luu_code", "kho_chung_" + time.strftime("%Y%m%d_%H%M%S"))
    for d, moi in doi:
        if os.path.exists(d):
            sl = os.path.join(moc, os.path.relpath(d, DA) if d.startswith(DA) else os.path.join("_skill", os.path.relpath(d, cum.SKILL)))
            os.makedirs(os.path.dirname(sl), exist_ok=True); shutil.copy2(d, sl)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        tam = d + ".tam"; open(tam, "wb").write(moi); os.replace(tam, d)
    return moc


def chay(that=False) -> int:
    ma = ma_may(); rieng = f"may-{ma}"
    print(f"[{time.strftime('%d/%m %H:%M')}] KHO CHUNG — may {ma} ({'THAT' if that else 'THU'})")
    os.makedirs(THU_MUC, exist_ok=True)
    if not os.path.isdir(os.path.join(GIT_DIR, ".git")):
        subprocess.run(["git", "clone", "--quiet", KHO, GIT_DIR], check=True)
    git("fetch", "--quiet", "--prune", "--prune-tags", "--tags", "--force", "origin")
    git("reset", "--quiet", "--hard"); git("clean", "-fdq")
    git("checkout", "--quiet", "--detach", ok=False)           # bo nhanh cuc bo cu (ban THU lan truoc)
    for nh in (rieng, CHUNG): git("branch", "-D", nh, ok=False)

    # 1) nhanh rieng cua may nay
    lan_dau_ca_kho = not co_nhanh_xa(CHUNG)
    if co_nhanh_xa(rieng): git("checkout", "--quiet", "-B", rieng, f"origin/{rieng}")
    elif lan_dau_ca_kho: git("checkout", "--quiet", "--orphan", rieng); git("rm", "-rfq", "--ignore-unmatch", ".")
    else: git("checkout", "--quiet", "-B", rieng, GOC if co_the(GOC) else f"origin/{CHUNG}")
    n = ghi_vao_cay(tep_may_nay())
    git("add", "-A")
    if git("status", "--porcelain"):
        git("commit", "--quiet", "-m", f"{ma}: code/tri thuc {time.strftime('%d/%m %H:%M')}")
    print(f"  May nay: {n} tep moi/sua so voi lan truoc")

    # 2) gop vao chung
    if lan_dau_ca_kho:
        git("checkout", "--quiet", "-B", CHUNG, rieng); git("tag", "-f", GOC)
        print(f"  Kho chua co nhanh `{CHUNG}` → tao tu may {ma}, danh dau the `{GOC}`")
    else:
        git("checkout", "--quiet", "-B", CHUNG, f"origin/{CHUNG}")
        r = git("merge", "--no-edit", "-m", f"{ma}: gop vao chung {time.strftime('%d/%m %H:%M')}", rieng, ok=False, ra=True)
        if r.returncode != 0:
            xd = git("diff", "--name-only", "--diff-filter=U")
            git("merge", "--abort", ok=False)
            open(TEP_XUNG_DOT, "w", encoding="utf-8").write(
                f"{time.strftime('%d/%m/%Y %H:%M')} may {ma}: XUNG DOT khi gop {rieng} vao {CHUNG}. Khong ghi gi vao may.\n"
                f"Tep xung dot (2 may cung sua 1 cho):\n{xd}\n\nXu ly: mo {GIT_DIR}, git checkout {CHUNG}, git merge {rieng}, sua tay, commit, push.\n")
            print(f"  [XUNG DOT] {xd.replace(chr(10), ', ')} → dung, xem {TEP_XUNG_DOT}")
            return 2
        if os.path.exists(TEP_XUNG_DOT): os.remove(TEP_XUNG_DOT)

    # 3) phan moi ve may nay
    doi = thay_doi_ve_may()
    print(f"  Tu may khac ve may nay: {len(doi)} tep")
    for d, _ in doi[:40]: print("   ~", os.path.relpath(d, DA) if d.startswith(DA) else d)
    if not that:
        print("  (THU) chua day GitHub, chua ghi gi. Them --that de lam that.")
        return 0
    git("push", "--quiet", "origin", rieng, CHUNG)
    if lan_dau_ca_kho: git("push", "--quiet", "origin", f"refs/tags/{GOC}")
    if doi: print(f"  Da ghi {len(doi)} tep. Ban cu: {ghi_ve_may(doi)}")
    # nhanh rieng theo kip chung (lan sau chi tinh phan may nay MOI sua)
    git("checkout", "--quiet", rieng); git("merge", "--quiet", "--ff-only", CHUNG)
    git("push", "--quiet", "origin", rieng)
    print("  XONG.")
    return 0


if __name__ == "__main__":
    sys.exit(chay("--that" in sys.argv[1:]))
