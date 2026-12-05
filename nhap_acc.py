"""Trang nhập acc hàng loạt vào file danh sách.

    python nhap_acc.py
    python nhap_acc.py data/danh_sach.json

Dán nhiều dòng user|mk_tiktok|email|mk_outlook|..., gán profile ID cho từng acc rồi lưu.
Trang chỉ mở trên 127.0.0.1. Profile ID được đối chiếu với Tiktok Manager đang mở.
Ctrl+C để tắt.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from tool_profile.tach_acc import QuanLi, dong_luu, doc_file, doc_quan_li, ghi_file, kiem_tra, so_id, tach_acc

THU_MUC = Path(__file__).resolve().parent
TRANG = THU_MUC / "tool_profile" / "trang_nhap_acc.html"
TOI_DA_BODY = 5 * 1024 * 1024


class Phien:
    """Trạng thái một lần chạy: file đích, khóa của trang, profile đọc từ Tiktok Manager."""

    def __init__(self, tep: Path, endpoint: Path) -> None:
        self.tep = tep
        self.endpoint = endpoint
        self.khoa = secrets.token_urlsafe(16)
        self.quan_li = QuanLi(loi="Chưa đọc Tiktok Manager.")
        self._lock = threading.Lock()

    def tai_lai(self) -> None:
        self.quan_li = doc_quan_li(self.endpoint)

    def trang_thai(self) -> dict[str, Any]:
        ql = self.quan_li
        return {
            "quan_li": {
                "loi": ql.loi,
                "profile": [vars(p) for p in sorted(ql.profile.values(), key=lambda p: p.id)],
                "thung_rac": {str(k): v for k, v in ql.thung_rac.items()},
            },
            "tep": self.thong_tin_tep(),
        }

    def thong_tin_tep(self) -> dict[str, Any]:
        try:
            ids = [so_id(d.get("profile_id")) for d in doc_file(self.tep)]
            return {"duong_dan": self._ten_tep(), "ids": ids, "loi": ""}
        except (OSError, ValueError) as exc:
            return {"duong_dan": self._ten_tep(), "ids": [], "loi": str(exc)}

    def kiem_tra(self, hang: list[dict[str, Any]], them_vao: bool) -> dict[str, Any]:
        cu = doc_file(self.tep) if them_vao else None
        return {"loi": kiem_tra(hang, self.quan_li, cu)}

    def luu(self, hang: list[dict[str, Any]], them_vao: bool) -> dict[str, Any]:
        if not hang:
            return {"ok": False, "thong_bao": "Chưa có acc nào để lưu."}
        # Khóa để hai lần bấm lưu liền nhau không cùng đọc file cũ rồi ghi đè lên nhau.
        with self._lock:
            cu = doc_file(self.tep) if them_vao else []
            loi = kiem_tra(hang, self.quan_li, cu if them_vao else None)
            if any(loi):
                return {"ok": False, "thong_bao": "Còn dòng lỗi, chưa lưu.", "loi": loi}
            ghi_file(self.tep, cu + [dong_luu(d) for d in hang])
        return {"ok": True, "so_moi": len(hang), "tep": self.thong_tin_tep()}

    def _ten_tep(self) -> str:
        try:
            return str(self.tep.relative_to(THU_MUC))
        except ValueError:
            return str(self.tep)


def tao_may_chu(phien: Phien, cong: int = 0) -> ThreadingHTTPServer:
    may_chu = ThreadingHTTPServer(("127.0.0.1", cong), _tao_xu_ly(phien))
    may_chu.daemon_threads = True
    return may_chu


def _tao_xu_ly(phien: Phien) -> type[BaseHTTPRequestHandler]:
    class XuLy(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if not self._dung_host():
                return
            if self.path not in ("/", "/index.html"):
                self._gui(404, b"Not found", "text/plain; charset=utf-8")
                return
            html = TRANG.read_text(encoding="utf-8").replace("{{KHOA}}", phien.khoa)
            self._gui(200, html.encode("utf-8"), "text/html; charset=utf-8")

        def do_POST(self) -> None:
            if not self._dung_host():
                return
            # Header riêng buộc trình duyệt hỏi preflight, nên trang web lạ không gọi được API này.
            if not secrets.compare_digest(self.headers.get("X-Khoa", ""), phien.khoa):
                self._json(403, {"thong_bao": "Sai khóa. Tải lại trang."})
                return
            try:
                do_dai = int(self.headers.get("Content-Length") or 0)
                if do_dai > TOI_DA_BODY:
                    self._json(413, {"thong_bao": "Dữ liệu quá lớn."})
                    return
                vao = json.loads(self.rfile.read(do_dai).decode("utf-8") or "{}")
                ra = self._api(self.path, vao)
                if ra is None:
                    self._json(404, {"thong_bao": "Không có API này."})
                else:
                    self._json(200, ra)
            except (OSError, ValueError, TypeError) as exc:
                self._json(400, {"thong_bao": str(exc)})

        def _api(self, duong: str, vao: dict[str, Any]) -> dict[str, Any] | None:
            if duong == "/api/trang_thai":
                if vao.get("tai_lai"):
                    phien.tai_lai()
                return phien.trang_thai()
            if duong == "/api/tach":
                acc, loi = tach_acc(str(vao.get("chu") or ""))
                return {"acc": acc, "loi": loi}
            if duong == "/api/kiem_tra":
                return phien.kiem_tra(_hang(vao), bool(vao.get("them_vao")))
            if duong == "/api/luu":
                return phien.luu(_hang(vao), bool(vao.get("them_vao")))
            return None

        def _dung_host(self) -> bool:
            cong = self.server.server_address[1]
            if self.headers.get("Host") in (f"127.0.0.1:{cong}", f"localhost:{cong}"):
                return True
            self._gui(403, b"Forbidden", "text/plain; charset=utf-8")
            return False

        def _json(self, ma: int, du_lieu: dict[str, Any]) -> None:
            self._gui(ma, json.dumps(du_lieu, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _gui(self, ma: int, than: bytes, kieu: str) -> None:
            self.send_response(ma)
            self.send_header("Content-Type", kieu)
            self.send_header("Content-Length", str(len(than)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(than)

        def log_message(self, *_args: Any) -> None:
            pass

    return XuLy


def _hang(vao: dict[str, Any]) -> list[dict[str, Any]]:
    hang = vao.get("hang")
    if not isinstance(hang, list) or not all(isinstance(d, dict) for d in hang):
        raise ValueError("hang phải là mảng object.")
    return hang


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    phan = argparse.ArgumentParser(description="Trang nhập acc hàng loạt vào file danh sách.")
    phan.add_argument("tep", nargs="?", type=Path, default=THU_MUC / "data" / "danh_sach.json", help="File JSON đích")
    phan.add_argument(
        "--endpoint",
        type=Path,
        default=Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "mcp-endpoint.json",
        help="File mcp-endpoint.json của Tiktok Manager",
    )
    phan.add_argument("--khong-mo", action="store_true", help="Không tự mở trình duyệt")
    ns = phan.parse_args(argv)
    phien = Phien(ns.tep.resolve(), ns.endpoint)
    phien.tai_lai()
    if phien.quan_li.ok:
        print(f"Tiktok Manager: {len(phien.quan_li.profile)} profile.")
    else:
        print(phien.quan_li.loi)
    may_chu = tao_may_chu(phien)
    url = f"http://127.0.0.1:{may_chu.server_address[1]}/"
    print(f"File đích: {phien.tep}")
    print(f"Mở {url}  ·  Ctrl+C để tắt.")
    if not ns.khong_mo:
        webbrowser.open(url)
    try:
        may_chu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        may_chu.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
