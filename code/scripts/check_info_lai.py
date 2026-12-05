"""Cho Tiktok Manager đọc lại thông tin TikTok (check_info) của nhiều profile, để app hiện đúng @ mới sau lượt đổi hồ sơ
lưu được một phần / bị TikTok chặn tên-bio (lúc đó tool không gọi check_info, app còn @ cũ, 23/10).

    python scripts/check_info_lai.py <tệp json nhóm kết quả> [--nhom "TikTok chặn,một phần"] [--gian 60]
    python scripts/check_info_lai.py --chi 444,382

- check_info tốn phiên Nord (lessons 13/10): mỗi tài khoản Nord 1 profile một lúc, cách ≥ --gian giây.
- Né profile có slot đăng trong -8…+25 phút hoặc đang mở trình duyệt.
- check_info lỗi / báo cookie không sống 2 lần liền ở một tài khoản Nord → tài khoản đó nghỉ 15 phút (app vẫn ghi lại
  thông tin CŨ khi lỗi, đừng hiểu là acc chết).
Kết quả: data/check_info_lai.jsonl (profile, live, handle, lúc).
"""
import argparse, json, os, sqlite3, sys, threading, time
from datetime import datetime
from pathlib import Path

DU_AN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DU_AN))
sys.stdout.reconfigure(encoding='utf-8')
from tool_profile.mcp_client import CHO_SAU_LOI_PROXY, MayChu  # noqa: E402

APP = Path(os.environ['APPDATA']) / 'tiktokmanager'
KQ = DU_AN / 'data' / 'check_info_lai.jsonl'
TRUOC, SAU = 8, 25
khoa = threading.Lock()


def in_(chu):
    print(f"{time.strftime('%H:%M:%S')} {chu}", flush=True)


def doc_db():
    db = sqlite3.connect(f"file:{APP / 'profiles.db'}?mode=ro", uri=True)
    nhan = {u: l for l, u in db.execute('select label, username from nord_accounts')}
    nord = {p: nhan.get(u, '?') for p, u in db.execute('select id, proxy_username from profiles')}
    slots = {p: json.loads(t or '[]') for p, t in db.execute('select profile_id, time_slots from profile_schedules where enabled=1')}
    mo = {p for p, in db.execute('select id from profiles where is_running=1')}
    db.close()
    return nord, slots, mo


def sat_gio(slots, now):
    phut = now.hour * 60 + now.minute
    return any((d := (int(s[:2]) * 60 + int(s[3:]) - phut) % 1440) <= SAU or d >= 1440 - TRUOC for s in slots)


def luong(may, ten_nord, hang, a):
    loi_lien = 0
    while hang:
        _, slots, mo = doc_db()
        now = datetime.now()
        p = next((p for p in hang if p not in mo and not sat_gio(slots.get(p, []), now)), None)
        if p is None:
            time.sleep(30)
            continue
        hang.remove(p)
        song, handle = may.luu_tiktok(p)
        with khoa, KQ.open('a', encoding='utf-8') as f:
            f.write(json.dumps({'profile_id': p, 'live': song, 'handle': handle, 'luc': time.strftime('%Y-%m-%d %H:%M:%S')},
                               ensure_ascii=False) + '\n')
        in_(f'{ten_nord} · profile {p}: {"@" + handle.lstrip("@") if handle else "?"} · {"sống" if song else "LỖI/không sống"} · còn {len(hang)}')
        loi_lien = 0 if song else loi_lien + 1
        if loi_lien >= 2:
            in_(f'{ten_nord}: 2 lần liền lỗi → nghỉ {CHO_SAU_LOI_PROXY // 60} phút')
            time.sleep(CHO_SAU_LOI_PROXY)
            loi_lien = 0
        else:
            time.sleep(a.gian)


def main():
    ts = argparse.ArgumentParser()
    ts.add_argument('tep', nargs='?', type=Path)
    ts.add_argument('--nhom', default='TikTok chặn,một phần,khác: Bấm Save,khác: Đã bấm Save')
    ts.add_argument('--chi', default='')
    ts.add_argument('--gian', type=float, default=60)
    a = ts.parse_args()
    if a.chi:
        ds = [int(x) for x in a.chi.split(',')]
    else:
        nhom = json.loads(a.tep.read_text(encoding='utf-8'))
        dau = [x.strip() for x in a.nhom.split(',')]
        ds = sorted({p for k, v in nhom.items() if any(k.startswith(d) for d in dau) for p in v})
    nord, _, _ = doc_db()
    theo = {}
    for p in ds:
        theo.setdefault(nord.get(p, '?'), []).append(p)
    in_(f'check_info {len(ds)} profile · ' + ' · '.join(f'{k}: {len(v)}' for k, v in sorted(theo.items())) + f' · cách {a.gian:g}s/acc Nord')
    may = MayChu(APP / 'mcp-endpoint.json')
    ds_luong = [threading.Thread(target=luong, args=(may, k, v, a)) for k, v in theo.items()]
    for i, t in enumerate(ds_luong):
        t.start()
        time.sleep(a.gian / max(1, len(ds_luong)))  # các tài khoản Nord lệch pha nhau
    for t in ds_luong:
        t.join()
    in_('XONG')


if __name__ == '__main__':
    main()
