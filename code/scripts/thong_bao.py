"""THONG BAO DAY len dien thoai (23/12) — app web da cai ra man hinh chinh nhan duoc ca khi dang dong. 0 luot AI.

Web Push chuan (RFC 8291 + VAPID), gui thang toi Apple/Google, khong qua dich vu thu ba. Noi dung duoc ma hoa.
Khoa + danh sach dien thoai: data/bi_mat/thong_bao.json (KHONG vao GitHub), hai may tu chep cho nhau qua Tailscale (/api/thong-bao).
Khoa do may dau trong cum tao; may khac keo ve.

    py -X utf8 scripts/thong_bao.py                    # co may dien thoai dang nhan
    py -X utf8 scripts/thong_bao.py thu --that         # gui 1 tin thu
Trong code: thong_bao.bao("ma", *loi_bao.<ham>(...), nhan="...") — cung ma chi gui 1 lan trong `nghi_gio` gio. LOI TIN viet o loi_bao.py.
nhan: tin moi cung nhan THAY tin cu tren dien thoai (may ngung dang → da dang lai), khong chong dong.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import ssl
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import urlparse

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
TEP = os.path.join(DA, "data", "bi_mat", "thong_bao.json")
NHO = os.path.join(DA, "data", "canh_app", "thong_bao_da_gui.json")
GAN = os.path.join(DA, "data", "canh_app", "thong_bao_gan_day.jsonl")   # tin da gui tu may nay (trang Them cho xem lai)
HEN = os.path.join(DA, "data", "canh_app", "thong_bao_hen")   # tin cho toi sang
LIEN_HE = "https://congty.kienhieu.id.vn"
# Chi gui toi may chu day cua trinh duyet that (dia chi do dien thoai gui len → khong cho tro di noi khac)
MAY_CHU = ("push.apple.com", "fcm.googleapis.com", "push.services.mozilla.com", "notify.windows.com")
TOI_DA_MAY = 20
_khoa = threading.Lock()


def _b64(b: bytes) -> str: return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def _giai(s: str) -> bytes: return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _doc(tep=None) -> dict:
    try:
        with open(tep or TEP, encoding="utf-8") as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}


def _ghi(d: dict, tep=None) -> None:
    tep = tep or TEP
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    tam = f"{tep}.{os.getpid()}.tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, tep)


def _tao_khoa() -> str:
    from cryptography.hazmat.primitives.asymmetric import ec
    return _b64(ec.generate_private_key(ec.SECP256R1()).private_numbers().private_value.to_bytes(32, "big"))


def _khoa_rieng(s: str):
    from cryptography.hazmat.primitives.asymmetric import ec
    return ec.derive_private_key(int.from_bytes(_giai(s), "big"), ec.SECP256R1())


def _diem(khoa_cong) -> bytes:
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    return khoa_cong.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)


def khoa_cong() -> str | None:
    """Khoa cong cho dien thoai dang ky. Chi may dau cum duoc TAO khoa; may khac chua co thi keo ve."""
    d = _doc()
    if not d.get("khoa"):
        dong_bo()
        d = _doc()
    if not d.get("khoa"):
        import cum
        ds = cum.ds_may(ca_may_nay=True)
        if ds and ds[0]["ma"] != cum.may_nay()["ma_may"]: return None
        with _khoa:
            d = _doc()
            if not d.get("khoa"): d["khoa"] = _tao_khoa(); _ghi(d)
    return _b64(_diem(_khoa_rieng(d["khoa"]).public_key()))


def _hop_le(x) -> bool:
    try:
        u = urlparse(x["endpoint"]); h = (u.hostname or "").lower()
        return (u.scheme == "https" and u.port in (None, 443) and any(h == m or h.endswith("." + m) for m in MAY_CHU) and len(x["endpoint"]) < 1000
                and len(_giai(x["p256dh"])) == 65 and len(_giai(x["auth"])) == 16)
    except (KeyError, TypeError, ValueError, AttributeError): return False


def _gop(d: dict, moi: dict) -> bool:
    ds, doi = d.setdefault("may", {}), False
    for k, x in (moi or {}).items():
        if not isinstance(x, dict) or not (x.get("bo") or _hop_le(x)): continue
        if x.get("sua", 0) > ds.get(k, {}).get("sua", 0): ds[k] = x; doi = True
    return doi


def dang_ky(endpoint: str, p256dh: str, auth: str, ten: str = "") -> str:
    x = {"endpoint": endpoint, "p256dh": p256dh, "auth": auth, "ten": ten[:40], "sua": time.time()}
    if not _hop_le(x): return "Địa chỉ nhận thông báo không hợp lệ."
    k = hashlib.sha256(endpoint.encode()).hexdigest()[:16]
    with _khoa:
        d = _doc()
        if k not in d.get("may", {}) and sum(not v.get("bo") for v in d.get("may", {}).values()) >= TOI_DA_MAY: return "Đã đủ số thiết bị nhận."
        _gop(d, {k: x}); _ghi(d)
    return ""


def _bo(k: str) -> None:
    with _khoa:
        d = _doc()
        if k in d.get("may", {}): d["may"][k] = {"bo": True, "sua": time.time()}; _ghi(d)


def dong_bo() -> None:
    """Keo khoa + danh sach tu may khac (web_bang goi moi 2 phut). Trung khoa khac nhau: giu khoa may dau cum."""
    import cum, web_quyen
    dau = (cum.ds_may(ca_may_nay=True) or [{}])[0].get("dia_chi")
    for dc in web_quyen._may_khac():
        try:
            with urllib.request.urlopen(f"http://{dc}/api/thong-bao", timeout=4) as r: ho = json.loads(r.read())
        except (OSError, ValueError): continue
        if isinstance(ho.get("gan"), list): _ghi({**_doc(GAN + ".may_khac"), dc: ho["gan"]}, GAN + ".may_khac")
        with _khoa:
            d = _doc(); doi = _gop(d, ho.get("may"))
            if ho.get("khoa") and ho["khoa"] != d.get("khoa") and (not d.get("khoa") or dc == dau): d["khoa"] = ho["khoa"]; doi = True
            if doi: _ghi(d)


def ma_hoa(noi: bytes, p256dh: str, auth: str) -> bytes:
    """RFC 8291 (aes128gcm)."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    ho = _giai(p256dh); tam = ec.generate_private_key(ec.SECP256R1()); toi = _diem(tam.public_key()); muoi = os.urandom(16)
    chung = tam.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ho))
    ra = lambda dai, salt, info, vao: HKDF(hashes.SHA256(), dai, salt, info).derive(vao)
    ikm = ra(32, _giai(auth), b"WebPush: info\0" + ho + toi, chung)
    than = AESGCM(ra(16, muoi, b"Content-Encoding: aes128gcm\0", ikm)).encrypt(ra(12, muoi, b"Content-Encoding: nonce\0", ikm), noi + b"\2", None)
    return muoi + struct.pack("!IB", 4096, len(toi)) + toi + than


def _the(endpoint: str, khoa: str) -> str:
    """Header VAPID (JWT ES256)."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    u, rieng = urlparse(endpoint), _khoa_rieng(khoa)
    js = lambda o: _b64(json.dumps(o, separators=(",", ":")).encode())
    chu = js({"typ": "JWT", "alg": "ES256"}) + "." + js({"aud": f"{u.scheme}://{u.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": LIEN_HE})
    r, s = decode_dss_signature(rieng.sign(chu.encode(), ec.ECDSA(hashes.SHA256())))
    return f"vapid t={chu}.{_b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={_b64(_diem(rieng.public_key()))}"


def _tls() -> ssl.SSLContext:
    """24/12: kho chung chi cua Windows thieu goc COMODO ECC ma Apple dung → 23–24/12 moi tin toi iPhone deu hong (URLError).
    Nap them bo goc cua certifi, van kiem chung chi day du."""
    c = ssl.create_default_context()
    try:
        import certifi
        c.load_verify_locations(certifi.where())
    except (ImportError, OSError) as loi: print("thong bao: khong nap duoc certifi", type(loi).__name__)
    return c


def gui(tieu_de: str, noi: str, duong: str = "/app", chi: str = "", nhan: str = "") -> tuple[int, int]:
    """→ (so may nhan duoc, so may dang ky). chi = chi gui toi 1 endpoint (nut thu)."""
    if os.environ.get("TTM_TU_DONG") == "nhap": return 0, 0   # 25/12: ban nhap nang cap khong duoc nhan tin cho nguoi dung
    d = _doc(); ds = [(k, x) for k, x in d.get("may", {}).items() if not x.get("bo") and (not chi or x["endpoint"] == chi)]
    if not d.get("khoa") or not ds: return 0, len(ds)
    than = json.dumps({"t": tieu_de[:80], "n": noi[:400], "u": duong, "k": nhan, "l": int(time.time() * 1000)}, ensure_ascii=False).encode()
    ok = 0; tls = _tls()
    for k, x in ds:
        try:
            rq = urllib.request.Request(x["endpoint"], data=ma_hoa(than, x["p256dh"], x["auth"]), method="POST", headers={
                "Authorization": _the(x["endpoint"], d["khoa"]), "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
                "TTL": "43200", "Urgency": "high"})
            with urllib.request.urlopen(rq, timeout=15, context=tls): ok += 1
        except urllib.error.HTTPError as loi:
            if loi.code in (404, 410): _bo(k)   # dien thoai da go app / tat thong bao
            else: print("thong bao loi", loi.code)
        except (OSError, ValueError) as loi: print("thong bao loi", type(loi).__name__, str(getattr(loi, "reason", ""))[:120])
    if ok and not chi: _nho_gan(tieu_de, noi, duong)
    return ok, len(ds)


def _nho_gan(tieu_de, noi, duong) -> None:
    try:
        with open(GAN, "a", encoding="utf-8") as f: f.write(json.dumps({"t": tieu_de, "n": noi, "u": duong, "luc": time.time()}, ensure_ascii=False) + "\n")
    except OSError as loi: print("thong bao: khong ghi duoc tin gan day", type(loi).__name__)


def gan_day_may_nay(so: int = 30) -> list:
    try:
        with open(GAN, encoding="utf-8") as f: dong = f.readlines()
    except OSError: return []
    ra = []
    for x in dong[-so:]:
        try: ra.append(json.loads(x))
        except ValueError: pass
    return ra


def gan_day(so: int = 20) -> list:
    """Tin da gui cua ca cum, moi truoc. Tin may kia lay tu ban dong_bo() keo ve (cham toi da 2 phut)."""
    ds = gan_day_may_nay()
    for x in _doc(GAN + ".may_khac").values(): ds += [t for t in x if isinstance(t, dict)] if isinstance(x, list) else []
    return sorted(reversed(ds), key=lambda t: -(t.get("luc") or 0))[:so]


def bao(ma: str, tieu_de: str, noi: str, duong: str = "/app", nghi_gio: float = 3, nhan: str = "") -> bool:
    """Gui 1 tin, cung `ma` khong lap lai trong nghi_gio gio. Khong bao gio lam hong script goi no."""
    try:
        nho = _doc(NHO)
        if time.time() - nho.get(ma, 0) < nghi_gio * 3600: return False
        ok, _ = gui(tieu_de, noi, duong, nhan=nhan)
        if ok: nho[ma] = time.time(); _ghi({k: v for k, v in nho.items() if time.time() - v < 7 * 86400}, NHO)
        return ok > 0
    except Exception as loi:
        print("thong bao loi", type(loi).__name__); return False


def dem_khuya(nay: float | None = None) -> bool:
    """24/12 nguoi dung duyet: 23h–7h chi bao ngung dang lau, app chet, mat lien lac may."""
    h = time.localtime(nay).tm_hour
    return h >= 23 or h < 7


def tin(tieu_de: str, noi: str, duong: str = "/app", ngay: bool = False, nhan: str = "") -> bool:
    """Tin KHONG gap: ban ngay gui luon; dem khuya hoac gui hong → cat vao HEN, canh_dang.py (5 phut/lan) gui sau 7h.
    ngay=True: nguoi dung dang cho (vua giao viec) → gui ke ca dem. Khong bao gio lam hong script goi no."""
    try:
        if (ngay or not dem_khuya()) and gui(tieu_de, noi, duong, nhan=nhan)[0]: return True
        os.makedirs(HEN, exist_ok=True)
        _ghi({"t": tieu_de, "n": noi, "u": duong, "k": nhan, "luc": time.time()}, os.path.join(HEN, f"{time.time_ns()}_{os.getpid()}.json"))
    except Exception as loi: print("thong bao loi", type(loi).__name__)
    return False


def xa_hen() -> int:
    """Gui cac tin da cat (toi da 5 tin/luot). Qua 24 gio ma chua gui duoc thi bo."""
    if dem_khuya() or not os.path.isdir(HEN): return 0
    n = 0
    for f in sorted(x for x in os.listdir(HEN) if x.endswith(".json"))[:5]:
        tep = os.path.join(HEN, f); d = _doc(tep)
        cu = time.time() - d.get("luc", 0) > 86400
        ok = not cu and gui(d["t"], d["n"], d.get("u") or "/app", nhan=d.get("k") or "")[0]
        if ok or cu: os.remove(tep); n += bool(ok)
    return n


def quen(ma: str) -> bool:
    """Su co da qua: xoa dau de lan sau bao ngay. True = truoc do co bao."""
    nho = _doc(NHO)
    if ma not in nho: return False
    nho.pop(ma); _ghi(nho, NHO); return True


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    n = sum(not x.get("bo") for x in _doc().get("may", {}).values())
    print(f"{n} thiết bị đang nhận thông báo, khoá {'đã có' if _doc().get('khoa') else 'chưa có'}")
    if sys.argv[1:2] == ["thu"] and "--that" in sys.argv: print("Đã gửi tới %d/%d thiết bị" % gui(*__import__("loi_bao").tin_thu()))
