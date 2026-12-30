"""THU WEB NHU NGUOI DUNG (25/12): mo web o cong rieng, dung Chrome khong cua so co man hinh dien thoai + bo nho tam that (sw.js),
di tung trang, chup anh, bao loi JS / tran ngang / nut nho / khoi nhay / trang trong; roi bam tung nut loc, tab, quay lai. Chi doc, khong bam nut ghi.
    py -X utf8 scripts/thu_web.py                  # moi trang chinh
    py -X utf8 scripts/thu_web.py /app /nick       # vai trang; anh o data/thu_web/
    ... --luot=1 /app /nick   va   --luot=2 --bam   # chay song song nhieu luot, anh o data/thu_web_1, _2
"""
import json, os, shutil, subprocess, sys, threading, time, urllib.request
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
LUOT = next((int(x[7:]) for x in sys.argv[1:] if x.startswith("--luot=")), 0)   # chay song song: moi luot 1 cong + 1 thu muc anh rieng
CONG, RA = 8799 - LUOT, os.path.join(DA, "data", "thu_web" + (f"_{LUOT}" if LUOT else ""))
BAM = "--bam" in sys.argv   # chi thu bam nut, khong di tung trang
TRANG = ["/app", "/nick", "/nick?nhom=loc", "/nghien-cuu", "/nghien-cuu?muc=lv", "/nghien-cuu?muc=tn", "/nghien-cuu?muc=gm", "/nghien-cuu/chat", "/nick?muc=ra-soat", "/chi-tiet?muc=chu-de", "/can-quyet", "/them", "/thi-dua", "/ghi-chu", "/chi-tiet", "/lenh", "/quyen",
         "/may/{m}/chat", "/may/{m}/muc/lich", "/may/{m}/muc/giaithich"]


def mo_web():
    """Web thu trong chinh tien trinh nay, ve nhu khach vao tu Internet (thay ca cum)."""
    import web_app, web_bang
    ds, may = web_app.ds_may_json, web_app._may_dau
    web_app.ds_may_json = lambda q: ds(True); web_app._may_dau = lambda q: may(True)
    sv = web_bang.ThreadingHTTPServer(("127.0.0.1", CONG), web_bang.XuLy); sv.daemon_threads = True
    threading.Thread(target=sv.serve_forever, daemon=True).start()


def main() -> int:
    import cum
    ma = cum.may_nay()["ma_may"]
    chon = ["/" + x.replace("\\", "/").split("/Git/", 1)[1] if "/Git/" in x.replace("\\", "/") else x for x in sys.argv[1:] if not x.startswith("--")]   # Git Bash doi "/app" thanh "C:/Program Files/Git/app"
    ds = [x.replace("{m}", ma) for x in (chon or (TRANG[:1] if BAM else TRANG))]
    shutil.rmtree(RA, ignore_errors=True); os.makedirs(RA)
    mo_web(); urllib.request.urlopen(f"http://127.0.0.1:{CONG}/app", timeout=60).read(); time.sleep(6)
    if any("muc=gm" in x for x in ds): urllib.request.urlopen(f"http://127.0.0.1:{CONG}/app/api/gemini", timeout=60).read()   # 28/12: web that chay suot nen da co san so; web thu moi mo hoi han muc Gemini mat 4-12 giay → anh chi thay "Đang tải"
    try: return subprocess.run(["node", os.path.join(S, "thu_web.mjs"), f"http://localhost:{CONG}", RA, json.dumps(ds), "" if chon else "bam", str(9334 + LUOT)], timeout=600).returncode
    finally: shutil.rmtree(os.path.join(RA, "ho_so"), ignore_errors=True)


if __name__ == "__main__": sys.exit(main())
