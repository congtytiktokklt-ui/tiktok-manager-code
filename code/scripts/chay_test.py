"""30/12 CHAY BAI THU: mot lenh cho ca cum. kho_chung.py goi truoc khi gui code sang may kia, nang_cap.py dung chung ham `rong`.
    py -X utf8 scripts/chay_test.py                  # moi test_*.py
    py -X utf8 scripts/chay_test.py web_nay cum      # chi bai thu nhac toi cac tep nay
Chay voi TTM_TU_DONG=nhap (nhu nang_cap): khong day kho, khong tat web that, khong gui tin."""
from __future__ import annotations

import glob, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
AN = 0x08000000 if os.name == "nt" else 0


def _chu(tep: str) -> str:
    with open(tep, encoding="utf-8-sig", errors="replace") as f: return f.read()


def rong(tep: str, ra: str) -> bool:
    """Tep co lop TestCase ma khong chay ca nao → coi la HONG (30/12: 9 tep thieu unittest.main() bao dat du khong chay gi)."""
    return "TestCase" in _chu(tep) and not re.search(r"^Ran [1-9]\d* test", ra, re.M)


def mot(ten: str, giay=240) -> tuple[int, str]:
    env = {**os.environ, "TTM_TU_DONG": "nhap", "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    r = subprocess.Popen([sys.executable.replace("pythonw.exe", "python.exe"), "-X", "utf8", "scripts/" + ten], cwd=DA, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, env=env, stdin=subprocess.DEVNULL, creationflags=AN)
    try: ra = r.communicate(timeout=giay)[0].decode("utf-8", "replace")
    except subprocess.TimeoutExpired:   # 30/12: Windows chi tat tien trinh cha → tat ca cay, khong de con cháu chay tiep
        subprocess.run(["taskkill", "/PID", str(r.pid), "/T", "/F"], capture_output=True, creationflags=AN); r.kill(); r.communicate()
        return 124, f"quá {giay} giây"
    return (5, "không chạy bài nào") if not r.returncode and rong(os.path.join(S, ten), ra) else (r.returncode, ra)


def lien_quan(ten_py) -> list[str]:
    """Bai thu nhac toi mot trong cac tep vua sua (hoac chinh no vua sua)."""
    ten = {os.path.basename(t).removesuffix(".py") for t in ten_py}
    if not ten: return []
    mau = re.compile(r"\b(" + "|".join(map(re.escape, sorted(ten))) + r")\b")
    return [t for t in tat_ca() if t[:-3] in ten or mau.search(_chu(os.path.join(S, t)))]


def tat_ca() -> list[str]: return sorted(os.path.basename(x) for x in glob.glob(os.path.join(S, "test_*.py")))


def chay(ds: list[str], song=6) -> dict[str, str]:
    if os.environ.get("TTM_TU_DONG") == "nhap": raise RuntimeError("Đang ở trong một bài thử, không chạy bài thử lồng nhau")
    """{tep hong: loi}. Hong lan dau thi chay lai mot minh, tranh bao nham vi may dang ban."""
    with ThreadPoolExecutor(song) as x: kq = dict(zip(ds, x.map(mot, ds)))
    return {t: ra.strip()[-600:] for t in ds if kq[t][0] for m, ra in [mot(t)] if m}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ds = lien_quan(sys.argv[1:]) if sys.argv[1:] else tat_ca()
    hong = chay(ds)
    for t, loi in hong.items(): print(f"HONG {t}\n{loi}\n")
    print(f"{len(ds) - len(hong)}/{len(ds)} tệp thử đạt"); sys.exit(1 if hong else 0)
