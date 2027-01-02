"""Truyen so giua cac may. Chi thu lai nhung duong doc co ten ro rang."""
import gzip
import http.client
import time
import urllib.error
import urllib.request

DOC = frozenset(('/api/may','/api/cum','/api/kenh','/api/tom-tat',
                 '/app/api/live','/app/api/nay','/app/api/do','/app/api/lo','/app/api/chu-de',
                 '/app/api/thi-nghiem', '/app/api/thi-dua?rieng=1'))


def lay(dia_chi, duong, cho, tieu_de=None):
    rq = urllib.request.Request(f"http://{dia_chi}{duong}", headers=dict(tieu_de or {}))
    doc = duong in DOC
    rq.add_header("Accept-Encoding", "gzip")   # 02/01: moi duong (truoc chi DOC); hai may noi vong Hong Kong, 46 KB mat 0,4 giay
    han = time.monotonic() + cho
    for lan in range(2):
        try:
            with urllib.request.urlopen(rq, timeout=max(0.1, han - time.monotonic())) as r:
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    b = gzip.decompress(b)
                return b, r.headers.get("Content-Type", "text/html; charset=utf-8")
        except (OSError, EOFError, http.client.IncompleteRead) as loi:
            if isinstance(loi, urllib.error.HTTPError) and loi.code not in (502,503,504):
                raise
            if not doc or lan or han - time.monotonic() < 0.5:
                raise
            time.sleep(0.2)


def mo(dia_chi, duong, cho, tieu_de=None):
    """02/01: mo ma KHONG doc het (video): noi goi tu doc tung khuc roi dong. May kia bao loi (404, 416) cung tra ve de chuyen nguyen."""
    try: return urllib.request.urlopen(urllib.request.Request(f"http://{dia_chi}{duong}", headers=dict(tieu_de or {})), timeout=cho)
    except urllib.error.HTTPError as loi: return loi


if __name__ == "__main__":
    import cum
    for m in cum.ds_may():
        for duong in ("/api/may", "/app/api/live", "/app/api/chu-de"):
            for nen in (False, True):
                luc = time.monotonic()
                rq = urllib.request.Request("http://" + m["dia_chi"] + duong,
                                            headers={"Accept-Encoding": "gzip" if nen else "identity"})
                with urllib.request.urlopen(rq, timeout=20) as r:
                    b = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        gzip.decompress(b)
                print(m["ma"], duong, "nén" if nen else "gốc", len(b), "byte", round(1000*(time.monotonic()-luc)), "ms")
