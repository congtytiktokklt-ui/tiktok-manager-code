"""Gọi API cục bộ của Tiktok Manager. Token đọc từ file, không ghi vào code."""

from __future__ import annotations

import base64
import json
import re
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

# Luật vận hành (12/10/2026): mở quá nhiều profile cùng lúc thì Nord chặn cả tài khoản, app báo
# "Proxy die: stream has been aborted". Mở tối đa 10 profile một lúc; bị lỗi thì đợi đủ 15 phút.
TOI_DA_CUNG_LUC = 10
CHO_SAU_LOI_PROXY = 15 * 60  # giây


class LoiMayChu(RuntimeError):
    """Tiktok Manager từ chối lệnh hoặc không chạy."""


class MayChu:
    def __init__(self, tep_endpoint: Path) -> None:
        du_lieu = json.loads(tep_endpoint.read_text(encoding="utf-8"))
        self._url = f"http://127.0.0.1:{du_lieu['port']}/mcp"
        self._token = du_lieu["token"]
        self._tep_db = tep_endpoint.parent / "profiles.db"

    QUA_PROXY = {"proxy_refresh", "schedule_trigger", "post_video"}

    def goi(self, ten: str, tham_so: dict[str, Any], timeout: float = 60) -> dict[str, Any]:
        """01/12: browser_open/browser_close di qua bo dieu phoi (tool_profile/dieu_phoi.py): xin cho theo acc proxy."""
        from tool_profile import dieu_phoi as dp
        from tool_profile.bao_ve_kenh import chan_tu_dong   # 25/12: phien AI tu chay chi duoc lenh an toan
        if ld := chan_tu_dong(ten): raise LoiMayChu(ld)
        ps = dp.profiles_trong(tham_so)
        p0 = ps[0] if ps else None
        if ten not in ("browser_open", "browser_close"):
            from tool_profile.bao_ve_kenh import ly_do_chan   # 07/12: cam doi kenh nick ngon
            ld = ly_do_chan(ten, tham_so)
            if ld: raise LoiMayChu(ld)
            if ten not in self.QUA_PROXY:
                return self._goi_tho(ten, tham_so, timeout)
            dp.cho_het_nghi(ten, profile=p0)
            try: kq = self._goi_tho(ten, tham_so, timeout)
            except Exception as exc:
                if dp.la_loi_407(str(exc)): dp.bao_407(profile=p0)
                raise
            if dp.la_loi_407(_ghep_chu(kq)): dp.bao_407(profile=p0)
            return kq
        if ten == "browser_close":
            try: return self._goi_tho(ten, tham_so, timeout)
            finally: dp.tha(ps)
        try: dp.giu(ps)
        except dp.HetCho as exc: raise LoiMayChu(f"Điều phối: {exc}") from exc
        try:
            kq = self._goi_tho(ten, tham_so, timeout)
        except Exception as exc:
            if dp.la_loi_407(str(exc)): dp.bao_407(profile=p0)
            dp.tha(ps); raise
        if dp.la_loi_407(_ghep_chu(kq)): dp.bao_407(profile=p0)
        return kq

    def _goi_tho(self, ten: str, tham_so: dict[str, Any], timeout: float = 60) -> dict[str, Any]:
        body = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": ten, "arguments": tham_so}}
        ).encode("utf-8")
        req = urllib.request.Request(
            self._url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "Authorization": f"Bearer {self._token}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                rpc = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:   # app DANG chay nhung tra loi → noi dung ma loi, khong bao "hay mo app"
            try: chu = exc.read(2000).decode("utf-8", "replace").strip()
            except OSError: chu = ""
            chu = re.sub(r"[^\s/@\"']+:[^\s/@\"']+@", "", chu)[:300]   # bo user:pass cua proxy
            goi_y = " Khoá kết nối đã đổi, chạy lại lệnh." if exc.code in (401, 403) else ""
            raise LoiMayChu(f"Tiktok Manager báo lỗi HTTP {exc.code} khi gọi {ten}.{goi_y} {chu}".strip()) from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise LoiMayChu(f"Tiktok Manager không trả lời sau {timeout:g} giây khi gọi {ten} (app đang bận hoặc treo).") from exc
            raise LoiMayChu("Không nối được Tiktok Manager. Hãy mở app rồi chạy lại.") from exc
        if "error" in rpc:
            raise LoiMayChu(str(rpc["error"]))
        result = rpc.get("result") or {}
        if result.get("isError"):
            raise LoiMayChu(_ghep_chu(result) or "Lệnh trình duyệt lỗi")
        return result

    def json_tool(self, ten: str, tham_so: dict[str, Any], timeout: float = 60) -> Any:
        chu = _ghep_chu(self.goi(ten, tham_so, timeout=timeout))
        if not chu:
            return None
        try:
            return json.loads(chu)
        except json.JSONDecodeError:
            return chu

    def eval_js(self, profile: int | str, script: str, timeout: float = 40) -> Any:
        du_lieu = self.json_tool("browser_eval", {"profile": profile, "script": script}, timeout=timeout)
        if isinstance(du_lieu, dict) and "value" in du_lieu:
            return du_lieu["value"]
        return du_lieu

    def chup(self, profile: int | str, tep: Path) -> Path | None:
        result = self.goi(
            "browser_screenshot",
            {"profile": profile, "maxWidth": 1100},
            timeout=40,
        )
        for block in result.get("content") or []:
            if block.get("type") != "image" or not block.get("data"):
                continue
            tep.parent.mkdir(parents=True, exist_ok=True)
            tep.write_bytes(base64.b64decode(block["data"]))
            return tep
        return None

    def proxy_song(self, profile: int | str) -> tuple[bool, str]:
        """(proxy còn sống, địa chỉ proxy) để bỏ qua profile proxy chết trước khi mở.

        Dò bằng chuỗi kèm user/pass đọc từ profiles.db: `profiles_get` trả proxy thiếu xác thực,
        dò chuỗi đó thì Nord luôn báo "stream has been aborted" (137, 138 báo chết sai, 12/10).
        Địa chỉ trả về không kèm user/pass để in ra màn hình.
        Profile không gán proxy thì coi như chạy thẳng (True). Không đọc được DB cũng coi
        như còn sống để không chặn nhầm — bước mở sau sẽ báo lỗi thật nếu có.
        """
        dong = self._proxy_trong_db(profile)
        if dong is None:
            return True, ""
        kieu, host, cong, ten, mat_khau = dong
        dau = f"{kieu}://" if kieu else ""
        dia_chi = f"{dau}{host}:{cong}"
        xac_thuc = f"{ten}:{mat_khau}@" if ten else ""
        try:
            kq = self.json_tool("proxy_lookup", {"proxy": f"{dau}{xac_thuc}{host}:{cong}"}, timeout=40)
        except LoiMayChu:
            return False, dia_chi
        return bool(isinstance(kq, dict) and kq.get("alive")), dia_chi

    def _proxy_trong_db(self, profile: int | str) -> tuple | None:
        """(kiểu, host, cổng, user, pass) của profile trong profiles.db (mở chỉ đọc).
        None khi profile không gán proxy hoặc không đọc được DB."""
        try:
            con = sqlite3.connect(f"{self._tep_db.resolve().as_uri()}?mode=ro", uri=True, timeout=10)
            try:
                dong = con.execute(
                    "SELECT proxy_type, proxy_host, proxy_port, proxy_username, proxy_password "
                    "FROM profiles WHERE id = ?",
                    (int(profile),),
                ).fetchone()
            finally:
                con.close()
        except (sqlite3.Error, ValueError):
            return None
        if not dong or not dong[1]:
            return None
        return dong

    def luu_tiktok(self, profile: int | str) -> tuple[bool | None, str]:
        """Đọc cookie TikTok của profile và lưu vào Tiktok Manager (check_info).

        Trả (cookie còn sống, @handle); None khi không gọi được. Gọi ngay sau khi đăng nhập,
        lúc trình duyệt chưa ghi cookie xuống đĩa, thì có thể báo chết sai (profile 109, 10/10).
        """
        try:
            kq = self.json_tool("check_info", {"profiles": [profile]}, timeout=120)
        except LoiMayChu:
            return None, ""
        for dong in kq.get("results") or [] if isinstance(kq, dict) else []:
            if str(dong.get("id")) == str(profile):
                return bool(dong.get("live")), str(dong.get("handle") or "")
        return None, ""

    def dong_profile(self, profile: int | str, cho_giay: float = 20) -> None:
        """Đóng êm trình duyệt của profile để trả lại kết nối proxy.

        `browser_close` tắt Chrome trước khi kịp ghi cookie: cookie đặt ngay trước khi đóng
        mất sau khi mở lại, còn `closeBrowser` thì giữ (profile 109, thử 2 lần, 10/10).
        Không đóng êm được thì mới dùng `browser_close`.
        """
        try:
            self.goi("browser_call", {"profile": profile, "method": "closeBrowser", "args": []}, timeout=60)
            han = time.time() + cho_giay
            while time.time() < han:
                time.sleep(1)
                if not self._dang_chay(profile):
                    from tool_profile import dieu_phoi as dp
                    dp.tha([profile])   # dong em xong → tra cho dieu phoi ngay
                    return
        except LoiMayChu:
            pass
        try:
            self.goi("browser_close", {"profiles": [profile]}, timeout=30)
        except LoiMayChu:
            pass

    def _dang_chay(self, profile: int | str) -> bool:
        try:
            thong_tin = self.json_tool("profiles_get", {"profile": profile}, timeout=30)
        except LoiMayChu:
            return True
        return bool(isinstance(thong_tin, dict) and thong_tin.get("running"))


def la_loi_proxy(chu: str) -> bool:
    """Lỗi do proxy: Tiktok Manager báo 'Proxy die: ...', hoặc tool thấy proxy quá chậm."""
    chu = (chu or "").lower()
    return "proxy die" in chu or "proxy quá chậm" in chu


def _ghep_chu(result: dict[str, Any]) -> str:
    cac_doan = []
    for block in result.get("content") or []:
        if block.get("type") == "text" and block.get("text"):
            cac_doan.append(block["text"])
    return "\n".join(cac_doan)
