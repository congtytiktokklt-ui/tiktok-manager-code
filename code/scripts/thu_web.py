"""THU WEB NHU NGUOI DUNG (25/12): mo web o cong rieng, dung Chrome khong cua so co man hinh dien thoai + bo nho tam that (sw.js),
di tung trang, chup anh, bao loi JS / tran ngang / nut nho / khoi nhay / trang trong; roi bam tung nut loc, tab, quay lai. Chi doc, khong bam nut ghi.
    py -X utf8 scripts/thu_web.py                  # moi trang chinh
    py -X utf8 scripts/thu_web.py /app /nick       # vai trang; anh o data/thu_web/
"""
import json, os, shutil, subprocess, sys, threading, time, urllib.request
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
CONG, RA = 8799, os.path.join(DA, "data", "thu_web")
TRANG = ["/app", "/nick", "/nghien-cuu?muc=key&phan=lam", "/nghien-cuu?muc=key&phan=test", "/nghien-cuu?muc=key&phan=moi", "/nghien-cuu?muc=cd", "/nghien-cuu?muc=tn", "/nghien-cuu?muc=ph", "/nghien-cuu?muc=gm", "/nghien-cuu/chat", "/can-quyet", "/them", "/chi-tiet", "/lenh", "/quyen",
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
    ds = [x.replace("{m}", ma) for x in (sys.argv[1:] or TRANG)]
    shutil.rmtree(RA, ignore_errors=True); os.makedirs(RA)
    mo_web(); urllib.request.urlopen(f"http://127.0.0.1:{CONG}/app", timeout=60).read(); time.sleep(6)
    try: return subprocess.run(["node", os.path.join(S, "thu_web.mjs"), f"http://localhost:{CONG}", RA, json.dumps(ds), "" if sys.argv[1:] else "bam"], timeout=600).returncode
    finally: shutil.rmtree(os.path.join(RA, "ho_so"), ignore_errors=True)


if __name__ == "__main__": sys.exit(main())
