"""Gọi API MCP của Tiktok Manager (app phải đang mở). Dùng chung cho các script trong thư mục này.

    from mcp import call          # call("nord_servers", {...}) → JSON-RPC thô (dict có "result")
    from mcp import may           # may.json_tool("schedule_get", {...}) qua tool_profile.mcp_client.MayChu
    python mcp.py list [từ khoá]  # liệt kê tool của app (kèm schema nếu có từ khoá)
    python mcp.py <tool> '<json>' # gọi thử 1 tool

Port + token đọc từ %APPDATA%\\tiktokmanager\\mcp-endpoint.json (app ghi lại mỗi lần mở).
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

TEP_ENDPOINT = Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "mcp-endpoint.json"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # để import tool_profile


def rpc(method, params=None, timeout=120):
    if method == "tools/call":   # 26/12: chot o day de goi thang rpc() cung bi chan
        from tool_profile.bao_ve_kenh import chan_tu_dong
        if ld := chan_tu_dong((params or {}).get("name")): return {"result": {"isError": True, "content": [{"type": "text", "text": ld}]}}
    ep = json.loads(TEP_ENDPOINT.read_text(encoding="utf-8"))
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{ep['port']}/mcp", data=body, headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
        "Authorization": f"Bearer {ep['token']}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        txt = r.read().decode("utf-8")
    if txt.startswith("event:") or "data:" in txt[:20]:
        ds_data = [l[5:].strip() for l in txt.splitlines() if l.startswith("data:") and l[5:].strip()]
        for dong in reversed(ds_data):
            try: return json.loads(dong)
            except ValueError: pass
    return json.loads(txt)


QUA_PROXY = {"proxy_refresh", "schedule_trigger", "post_video"}   # lenh app ra Internet qua proxy Nord cua profile


def call(name, args=None, timeout=120):
    """01/12: browser_open/browser_close di qua bo dieu phoi (tool_profile/dieu_phoi.py): xin cho theo acc proxy."""
    from tool_profile import dieu_phoi as dp
    from tool_profile.bao_ve_kenh import chan_tu_dong   # 25/12: phien AI tu chay chi duoc lenh an toan (chan truoc khi xin cho dieu phoi)
    if ld := chan_tu_dong(name): return {"result": {"isError": True, "content": [{"type": "text", "text": ld}]}}
    ps = dp.profiles_trong(args or {})
    p0 = ps[0] if ps else None
    if name not in ("browser_open", "browser_close"):
        from tool_profile.bao_ve_kenh import ly_do_chan   # 07/12: cam doi kenh nick ngon
        ld = ly_do_chan(name, args)
        if ld: return {"result": {"isError": True, "content": [{"type": "text", "text": ld}]}}
        if name not in QUA_PROXY: return rpc("tools/call", {"name": name, "arguments": args or {}}, timeout)
        # 16/12 audit: lenh di qua proxy Nord theo luat 407 tung acc Nord.
        dp.cho_het_nghi(name, profile=p0)
        try: kq = rpc("tools/call", {"name": name, "arguments": args or {}}, timeout)
        except Exception as e:
            if dp.la_loi_407(str(e)): dp.bao_407(profile=p0)
            raise
        if dp.la_loi_407(json.dumps(kq, ensure_ascii=False)): dp.bao_407(profile=p0)
        return kq
    if name == "browser_close":
        try: return rpc("tools/call", {"name": name, "arguments": args or {}}, timeout)
        finally: dp.tha(ps)
    try: dp.giu(ps)
    except dp.HetCho as e:   # tra ve nhu loi cua app de script cu xu ly binh thuong
        return {"result": {"isError": True, "content": [{"type": "text", "text": f"Điều phối: {e}"}]}}
    try:
        kq = rpc("tools/call", {"name": name, "arguments": args or {}}, timeout)
    except Exception as e:
        if dp.la_loi_407(str(e)): dp.bao_407(profile=p0)
        dp.tha(ps); raise
    chu = json.dumps(kq, ensure_ascii=False)
    if dp.la_loi_407(chu): dp.bao_407(profile=p0)
    if (kq.get("result") or {}).get("isError"): dp.tha(ps)
    return kq


def __getattr__(ten):
    """`from mcp import may` tạo MayChu lúc cần (import `call` thì không đọc endpoint)."""
    if ten == "may":
        from tool_profile.mcp_client import MayChu
        globals()["may"] = MayChu(TEP_ENDPOINT)
        return globals()["may"]
    raise AttributeError(ten)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "list":
        for t in rpc("tools/list")["result"]["tools"]:
            if len(sys.argv) > 2 and not any(k in t["name"] for k in sys.argv[2:]):
                continue
            print("==", t["name"], "::", t.get("description", "")[:600])
            if len(sys.argv) > 2:
                print(json.dumps(t.get("inputSchema"), ensure_ascii=False, indent=1)[:4000])
    else:
        kq = call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
        print(json.dumps(kq, ensure_ascii=False, indent=1)[:20000])
