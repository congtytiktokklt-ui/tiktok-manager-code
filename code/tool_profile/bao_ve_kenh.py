"""BAO VE NICK NGON (07/12, nguoi dung: "may nick dang lam ngon co chu de dung doi nhe").
Danh sach: data/nick_bao_ve.json (scripts/lap_nick_bao_ve.py lap lai moi ngay tu so lieu fl + view).
Chan o tang goi API (scripts/mcp.py call + tool_profile/mcp_client.MayChu.goi): schedule_save doi youtubeUrl/folderPath/videoSource
cua nick trong danh sach -> TU CHOI (tra loi nhu loi app), tru khi bien moi truong CHO_DOI_KENH_NICK_NGON=<id,...> (nguoi dung noi ro dung nick do).
Luu lich giu nguyen kenh (bat/tat, gio, hashtag...) van cho.
"""
import json, os, sqlite3
from pathlib import Path

DA = Path(__file__).resolve().parents[1]
TEP = DA / "data" / "nick_bao_ve.json"
DB = Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "profiles.db"


def danh_sach():
    try: return {int(k): v for k, v in json.loads(TEP.read_text(encoding="utf-8")).get("nick", {}).items()}
    except (OSError, ValueError): return {}


def ly_do_chan(ten, tham_so):
    """Tra ve chuoi ly do neu phai chan, None neu cho."""
    if ten != "schedule_save" or not isinstance(tham_so, dict): return None
    try: pid = int(tham_so.get("profile"))
    except (TypeError, ValueError): return None
    ds = danh_sach()
    if pid not in ds: return None
    cho = {x.strip() for x in os.environ.get("CHO_DOI_KENH_NICK_NGON", "").split(",")}
    if str(pid) in cho: return None
    try:
        c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        r = c.execute("select youtube_url, folder_path, video_source from profile_schedules where profile_id=?", (pid,)).fetchone()
    except sqlite3.Error:
        return None
    if not r: return None
    cu = {"youtubeUrl": r[0] or "", "folderPath": r[1] or "", "videoSource": r[2] or ""}
    doi = [k for k in cu if k in tham_so and (tham_so.get(k) or "") != cu[k] and not (k == "videoSource" and not cu[k])]
    if not doi: return None
    return (f"BẢO VỆ NICK NGON: #{pid} ({ds[pid].get('ly_do', '')}) không được đổi {', '.join(doi)}. "
            f"Chỉ đổi khi người dùng nói rõ đúng nick này: đặt CHO_DOI_KENH_NICK_NGON={pid}.")
