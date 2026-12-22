"""Chan reset hang cho neu MCP se dua lai video da danh dau."""
import json
from pathlib import Path

TEP = Path(__file__).resolve().parents[1] / "data" / "bo_qua_video_tai.json"


def danh_dau(tep=TEP):
    try:
        with open(tep, encoding="utf-8-sig") as f:
            ds = json.load(f)
    except FileNotFoundError:
        return {}
    if not isinstance(ds, dict):
        raise ValueError("Danh sach bo qua video khong hop le")
    if not all(p.isdecimal() and isinstance(ids, list) and all(isinstance(v, str) for v in ids)
               for p, ids in ds.items()):
        raise ValueError("Danh sach video cua nick khong hop le")
    return {int(p): set(ids) for p, ids in ds.items()}


def video_chan(ket_noi, pid, tep=TEP):
    """Tra ve ID video bi chan dang o trang thai error cua nick nay."""
    ids = danh_dau(tep).get(pid)
    if not ids:
        return set()
    loi = {r[0] for r in ket_noi.execute(
        "select video_id from channel_videos where profile_id=? and auto=0 and status='error'", (pid,)
    )}
    return loi.intersection(ids)
