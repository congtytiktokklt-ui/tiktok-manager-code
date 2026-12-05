"""schedule_save cho lô 68 (link68.txt → pids68.json, giờ ở xep_gio68.json), bỏ profile trong BO (chờ link thay).

    python luu_lich68.py          → lưu TẮT
    python luu_lich68.py bat      → lưu BẬT
    python luu_lich68.py bat 240,243   → chỉ các profile này
"""
import sys, json, os, glob
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8')
BO = {238: 'link 1 @HoangLe-il5wc trùng kênh profile 170 (đang chạy) → chờ người dùng gửi link thay'}


def cau_hinh(pid, kenh, slots, bat=False):
    return {
        'profile': pid, 'enabled': bat, 'youtubeUrl': kenh, 'timeSlots': slots,
        'caption': '', 'hashtags': '', 'contentType': 'both', 'videoSource': 'youtube',
        'useAiContent': True, 'aiTargetLang': 'en', 'postOrder': 'popular', 'minViews': 0, 'maxViews': 0,
        'splitEnabled': False, 'splitMode': 'minutes', 'splitOverMinutes': 10, 'splitPartMinutes': 5,
        'forceMinDuration': False, 'splitRandomOne': False,
    }


def kenh_url(y):
    """Handle ASCII → @handle/shorts; handle có ký tự %XX (Trung/Hàn) → channel/<id>/shorts cho chắc."""
    h = y['handle']
    if h.startswith('@') and '%' not in h:
        return f'https://www.youtube.com/{h}/shorts'
    return f"https://www.youtube.com/channel/{y['channel_id']}/shorts"


def viec(chi=None):
    pids = json.load(open(os.path.join(S, 'pids68.json')))
    gio = {int(k): v for k, v in json.load(open(os.path.join(S, 'xep_gio68.json'))).items()}
    for i, pid in enumerate(pids, 1):
        if pid in BO or (chi and pid not in chi):
            continue
        y = json.load(open(os.path.join(S, 'yt68', f'{i:02d}.json'), encoding='utf-8'))
        yield pid, kenh_url(y), gio[pid]


def luu(bat, chi=None):
    from mcp import may
    loi = []
    for pid, kenh, slots in viec(chi):
        c = cau_hinh(pid, kenh, slots, bat)
        may.json_tool('schedule_save', c)
        g = may.json_tool('schedule_get', {'profile': pid})['config']
        sai = [k for k in ('enabled', 'youtubeUrl', 'timeSlots', 'contentType', 'postOrder', 'aiTargetLang', 'useAiContent', 'splitEnabled')
               if g.get(k) != c[k]]
        if sai: loi.append((pid, sai, {k: g.get(k) for k in sai}))
        print(pid, g['enabled'], g['youtubeUrl'], g['timeSlots'], flush=True)
    print('LOI:', loi)


if __name__ == '__main__':
    bat = len(sys.argv) > 1 and sys.argv[1] == 'bat'
    chi = {int(x) for x in sys.argv[2].split(',')} if len(sys.argv) > 2 else None
    luu(bat, chi)
