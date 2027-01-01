"""BAO VE NICK NGON (07/12, nguoi dung: "may nick dang lam ngon co chu de dung doi nhe").
Danh sach: data/nick_bao_ve.json (scripts/lap_nick_bao_ve.py lap lai moi ngay tu so lieu fl + view).
Chan o tang goi API (scripts/mcp.py call + tool_profile/mcp_client.MayChu.goi): schedule_save doi youtubeUrl/folderPath/videoSource
cua nick trong danh sach -> TU CHOI (tra loi nhu loi app), tru khi bien moi truong CHO_DOI_KENH_NICK_NGON=<id,...> (nguoi dung noi ro dung nick do).
Luu lich giu nguyen kenh (bat/tat, gio, hashtag...) van cho.
01/01/2027 (loi lap o ca 2 may): schedule_import_channel lam app lat nick dang tu TEP SAN (videoSource=local) ve YouTube → chan goi thang.
Chi scripts/nap_dung.py duoc nap (dat bien CHO_NAP_KENH_NICK_TEP), vi no tra lai dung nguon cu va kiem lai.
"""
import json, os, sqlite3, time
from functools import lru_cache
from pathlib import Path

DA = Path(__file__).resolve().parents[1]
TEP = DA / "data" / "nick_bao_ve.json"
DB = Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "profiles.db"


def danh_sach():
    """Chua co tep (may moi) → {}. Tep HONG → None (26/12: truoc day tra {} = bao ve tu tat ma khong ai biet)."""
    for _ in range(10):
        try: return {int(k): v for k, v in json.loads(TEP.read_text(encoding="utf-8")).get("nick", {}).items()}
        except FileNotFoundError: return {}
        except PermissionError: time.sleep(.05)
        except (OSError, ValueError, AttributeError): return None
    return None


# 25/12: phien AI tu chay (khong co nguoi ngoi canh) mang bien TTM_TU_DONG → chi duoc goi lenh trong danh sach nay.
# "sua" = tu_xu_ly.py (den do): doc + dang lai bai + go proxy. "nhap" = nang_cap.py (soan ban nang cap): chi doc.
CHI_DOC = {"profiles_list", "folders_list", "browser_running", "nord_accounts", "nord_servers", "post_status", "post_history", "autopost_status",
           "autopost_channels", "autopost_profile", "autopost_history", "schedule_dashboard", "schedule_get", "get_job", "list_jobs", "app_info"}
TU_SUA = CHI_DOC | {"profiles_get", "proxy_lookup", "proxy_refresh", "browser_open", "browser_close", "browser_screenshot", "browser_read", "browser_goto",
                    "browser_scroll", "browser_wait", "check_account", "check_info", "check_violations_detail", "check_user", "check_post", "schedule_trigger"}


@lru_cache(maxsize=1)
def _kieu_cha():
    """26/12: bo bien moi truong trong lenh con thi chot mat tac dung → xem ca tien trinh cha (phien AI mang bien do). Khong doc duoc → ''."""
    try:
        import psutil
        for p in psutil.Process().parents():
            try: k = p.environ().get("TTM_TU_DONG", "")
            except (psutil.Error, OSError): continue
            if k: return k
    except Exception: pass
    return ""


def kieu_tu_dong(): return os.environ.get("TTM_TU_DONG", "") or _kieu_cha()


def chan_tu_dong(ten):
    """Ly do chan khi AI tu chay goi lenh ngoai danh sach; None = cho. Phien co nguoi dung khong co bien nay → khong anh huong."""
    kieu = kieu_tu_dong()
    if not kieu or ten in (TU_SUA if kieu == "sua" else CHI_DOC): return None
    return (f"MÁY TỰ CHẠY không được dùng lệnh {ten}. Đổi kênh, bật/tắt lịch, chuyển thư mục, xoá, sửa nick phải hỏi người dùng: "
            "đưa vào Cần quyết rồi dừng.")


def nguon_tep(pid) -> bool:
    """Nick dang dang tu tep tai san? DB loi thi bao loi len, khong doan."""
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try: r = c.execute("select video_source from profile_schedules where profile_id=?", (int(pid),)).fetchone()
    finally: c.close()
    return bool(r) and r[0] == "local"


def _chan_nap_kenh(p):
    try: pid = int(p)
    except (TypeError, ValueError): return "NẠP KÊNH: phải ghi số nick (không dùng @ hay tên) để máy kiểm được nick đang đăng từ đâu."
    if str(pid) in {x.strip() for x in os.environ.get("CHO_NAP_KENH_NICK_TEP", "").split(",")}: return None
    try: tep = nguon_tep(pid)
    except sqlite3.Error as loi: return f"NẠP KÊNH: không đọc được lịch của #{pid} ({loi}) nên chưa cho nạp. Thử lại sau."
    if not tep: return None
    return (f"NẠP KÊNH: #{pid} đang đăng từ tệp tải sẵn, nạp thẳng sẽ làm app đổi về lấy từ YouTube. "
            "Dùng nap_dung.nap (tự trả lại nguồn cũ), hoặc đổi videoSource='youtube' trước nếu đổi kênh thật.")


def ly_do_chan(ten, tham_so):
    """Tra ve chuoi ly do neu phai chan, None neu cho."""
    if ten == "schedule_import_channel" and isinstance(tham_so, dict): return _chan_nap_kenh(tham_so.get("profile"))
    if ten != "schedule_save" or not isinstance(tham_so, dict): return None
    try: pid = int(tham_so.get("profile"))
    except (TypeError, ValueError): return None
    ds = danh_sach(); hong = ds is None
    if not hong and pid not in ds: return None
    cho = {x.strip() for x in os.environ.get("CHO_DOI_KENH_NICK_NGON", "").split(",")}
    if str(pid) in cho: return None
    try:
        c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        try: r = c.execute("select youtube_url, folder_path, video_source from profile_schedules where profile_id=?", (pid,)).fetchone()
        finally: c.close()
    except sqlite3.Error as loi:
        return f"BẢO VỆ NICK NGON: không đọc được lịch hiện tại của #{pid} ({loi}) nên chưa cho lưu lịch. Thử lại sau."
    if not r: return None
    cu = {"youtubeUrl": r[0] or "", "folderPath": r[1] or "", "videoSource": r[2] or ""}
    doi = [k for k in cu if k in tham_so and (tham_so.get(k) or "") != cu[k] and not (k == "videoSource" and not cu[k])]
    if not doi: return None
    if hong: return f"BẢO VỆ NICK NGON: danh sách bảo vệ bị hỏng nên tạm chặn mọi lệnh đổi kênh. Chạy lại scripts/lap_nick_bao_ve.py."
    return (f"BẢO VỆ NICK NGON: #{pid} ({ds[pid].get('ly_do', '')}) không được đổi {', '.join(doi)}. "
            f"Chỉ đổi khi người dùng nói rõ đúng nick này: đặt CHO_DOI_KENH_NICK_NGON={pid}.")
