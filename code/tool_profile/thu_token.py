"""19/12: Doc hop thu Hotmail/Outlook bang TOKEN cua shop (cach cac trang kieu dongvanfb.net lam) — khong mo Outlook web.

File shop 8 cot: user|mk_tiktok|mail|mk_mail|refresh_token(M.C...)|client_id(GUID)|cookie|mail_khoi_phuc.
refresh_token + client_id → doi access token o may chu Microsoft (login.microsoftonline.com) → IMAP XOAUTH2
outlook.office365.com → doc tieu de thu TikTok "123456 is your 6-digit code".
KHONG gui token cho trang ngoai (dongvanfb...) — goi thang Microsoft, token khong roi khoi may.
Thu 19/12 o M2 #1060: lay token OK (scope IMAP.AccessAsUser.All), doc INBOX thay thu ma TikTok.
"""
from __future__ import annotations

import email
import imaplib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from email.header import decode_header
from email.utils import parsedate_to_datetime

URL_TOKEN = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
SCOPE_IMAP = "https://outlook.office.com/IMAP.AccessAsUser.All offline_access"
MAU_MA = re.compile(r"(?<!\d)(\d{6})(?!\d)")
_bo_nho: dict[str, tuple[str, float]] = {}   # refresh_token → (access_token, het_han)


class LoiToken(RuntimeError):
    pass


def access_token(refresh_token: str, client_id: str) -> str:
    """Doi refresh token → access token IMAP (nho trong 50 phut)."""
    co = _bo_nho.get(refresh_token)
    if co and co[1] > time.time():
        return co[0]
    body = urllib.parse.urlencode({"client_id": client_id, "grant_type": "refresh_token",
                                   "refresh_token": refresh_token, "scope": SCOPE_IMAP}).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(URL_TOKEN, data=body), timeout=30))
    except urllib.error.HTTPError as exc:
        try:
            chi_tiet = json.load(exc).get("error_description", "")[:150]
        except ValueError:
            chi_tiet = ""
        raise LoiToken(f"Token mail hỏng/hết hạn (HTTP {exc.code}): {chi_tiet}") from exc
    except OSError as exc:
        raise LoiToken(f"Không nối được Microsoft để đổi token: {exc}") from exc
    if "access_token" not in r:
        raise LoiToken(f"Microsoft không trả access token: {str(r)[:150]}")
    _bo_nho[refresh_token] = (r["access_token"], time.time() + min(int(r.get("expires_in", 3600)), 3600) - 600)
    return r["access_token"]


def _chu(h: str | None) -> str:
    return "".join(x.decode(c or "utf-8", "replace") if isinstance(x, bytes) else x for x, c in decode_header(h or ""))


def _noi_dung(msg: email.message.Message) -> str:
    phan = []
    for p in (msg.walk() if msg.is_multipart() else [msg]):
        if p.get_content_type() in ("text/plain", "text/html"):
            try:
                phan.append(p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", "replace"))
            except Exception:  # noqa: BLE001 — thu hong thi bo qua
                pass
    return re.sub(r"<[^>]+>", " ", " ".join(phan))


def thu_tiktok(dia_chi: str, refresh_token: str, client_id: str, sau: float, so_thu: int = 6) -> list[tuple[float, str]]:
    """[(gio nhan, ma 6 so)] cua thu TikTok nhan SAU moc `sau` (epoch), INBOX + Junk, moi nhat truoc."""
    at = access_token(refresh_token, client_id)
    im = imaplib.IMAP4_SSL("outlook.office365.com", 993, timeout=30)
    ra: list[tuple[float, str]] = []
    try:
        im.authenticate("XOAUTH2", lambda _: f"user={dia_chi}\x01auth=Bearer {at}\x01\x01".encode())
        for hop in ("INBOX", "Junk"):
            typ, d = im.select(hop, readonly=True)
            if typ != "OK":
                continue
            n = int(d[0] or 0)
            for i in range(n, max(0, n - so_thu), -1):
                typ, m = im.fetch(str(i), "(BODY.PEEK[])")
                if typ != "OK" or not m or not isinstance(m[0], tuple):
                    continue
                msg = email.message_from_bytes(m[0][1])
                if "tiktok" not in (msg.get("From") or "").lower():
                    continue
                try:
                    luc = parsedate_to_datetime(msg.get("Date")).timestamp()
                except (TypeError, ValueError):
                    continue
                if luc < sau:
                    continue
                tim = MAU_MA.search(_chu(msg.get("Subject"))) or MAU_MA.search(_noi_dung(msg))
                if tim:
                    ra.append((luc, tim.group(1)))
    finally:
        try:
            im.logout()
        except Exception:  # noqa: BLE001
            pass
    return sorted(ra, reverse=True)


def cho_ma_tiktok(dia_chi: str, refresh_token: str, client_id: str, sau: float, cho_giay: int = 100) -> str | None:
    """Cho thu ma TikTok moi (nhan sau `sau` - 60 giay lech dong ho) toi da `cho_giay`. → ma hoac None."""
    han = time.time() + cho_giay
    while time.time() < han:
        try:
            thu = thu_tiktok(dia_chi, refresh_token, client_id, sau - 60)
        except (imaplib.IMAP4.error, OSError):
            thu = []
        if thu:
            return thu[0][1]
        time.sleep(6)
    return None
