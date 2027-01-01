"""05/12/2026: doi kenh 2 nick ngach xau con chay: 242 (ve, bop 5/7) -> @CraftClassy, 20 (nau an, 2 video 141) -> @CastIronCooking.
Nguoi dung duyet "1 doi di" (doi_kenh_0412). 10 nick con lai trong de xuat da chet + chuyen folder tat lich tu 03/12 -> bo.
Sao tu doi_kenh_9nick_0412.py (kenh nho <50k sub theo Phong Nghien cuu).

    py -X utf8 scripts/doi_kenh_2nick_0512.py                     # THU
    py -X utf8 scripts/doi_kenh_2nick_0512.py --that shorts
    py -X utf8 scripts/doi_kenh_2nick_0512.py ghi
"""
import json, os, shutil, sqlite3, subprocess, sys, threading, time
from datetime import datetime, timedelta
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
from ap_dung_2110 import KHOA, DB, YT, loi_tai_gan_day
import nap68

PLAN = os.path.join(DA, 'data', 'de_xuat_2nick_0512.json')
TT = os.path.join(DA, 'data', 'doi_kenh_2nick_0512_tt.json')
SAO = os.path.join(DA, 'data', 'sao_luu_0512')
GIU = {}
# Kênh chia phần (không dùng ở lô này, cả 5 là Shorts): theo trần 3p mới.
CHIA = {'splitEnabled': True, 'splitMode': 'minutes', 'splitOverMinutes': 3, 'splitPartMinutes': 3, 'splitPartCount': 3,
        'splitRandomOne': True, 'forceMinDuration': False}
# Nick Shorts: giữ trần 3p (short < 3p nên split không bao giờ cắt, nhưng đồng bộ với mọi nick short khác).
TRAN3P = {'splitEnabled': True, 'splitMode': 'minutes', 'splitOverMinutes': 3, 'splitPartMinutes': 3, 'splitPartCount': 3,
          'splitRandomOne': True, 'forceMinDuration': False}
LY_DO = {}
IT_NHAT = 30


def doc():
    plan = json.load(open(PLAN, encoding='utf-8'))
    tsv = {}
    for dong in open(PLAN.replace('.json', '.tsv'), encoding='utf-8').read().splitlines()[1:]:
        o = dong.split('\t'); tsv[int(o[0])] = dict(tiktok=o[1], handle=o[2], link=o[6])
    ds = []
    for n, ung in plan.items():
        c, t = ung[0], tsv[int(n)]
        if int(n) in GIU: continue
        assert (c['handle'], c['link']) == (t['handle'], t['link']), f'#{n}: json và tsv lệch kênh chính'
        ds.append(dict(pid=int(n), tiktok=t['tiktok'], handle=c['handle'], kenh=c['link'], chia=bool(c['chia_phan']),
                       channel_id=c['cid'], ten_kenh=c['ten'].strip(), sub=c['sub'], quoc_gia=c['quoc_gia'], muc=f"kho{c['kho_that']}", kenh_cu='', chu_de=c.get('chu_de', '')))
    tt = json.load(open(TT, encoding='utf-8')) if os.path.exists(TT) else {}
    return sorted(ds, key=lambda x: x['pid']), tt


def luu_tt(tt):
    json.dump(tt, open(TT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def db():
    return sqlite3.connect(f'file:{DB}?mode=ro', uri=True)


def da_ban():
    f = os.path.join(DA, 'data', 'da_ban.json')
    return {int(k) for k in json.load(open(f, encoding='utf-8'))} if os.path.exists(f) else set()


def gan_gio(slots, phut=15):
    bay = datetime.now()
    for s in slots:
        h, m = map(int, s.split(':')[:2])
        moc = bay.replace(hour=h, minute=m, second=0, microsecond=0)
        for d in (-1, 0, 1):
            if abs((bay - (moc + timedelta(days=d))).total_seconds()) <= phut * 60: return s
    return None


def kiem_truoc(c, x, ban):
    pid = x['pid']
    r = c.execute('select p.name, p.folder_id, s.enabled, s.time_slots, s.youtube_url, p.is_running from profiles p join profile_schedules s on s.profile_id = p.id '
                  'where p.id = ? and p.deleted_at is null', (pid,)).fetchone()
    if not r: return dict(loi='không thấy profile/lịch')
    cho = c.execute("select count(*) from channel_videos where profile_id = ? and status = 'pending'", (pid,)).fetchone()[0]
    canh = []
    if r[1] in (3, 4) or pid in ban: canh.append('folder đã bán/tắt lịch hoặc da_ban - KHÔNG làm')
    if not r[2]: canh.append('lịch đang TẮT')
    return dict(ten=r[0], folder=r[1], bat=bool(r[2]), slots=json.loads(r[3] or '[]'), url_cu=r[4], chay=r[5], cho=cho, canh=canh)


def ke_hoach(ds, tt):
    c = db(); ban = da_ban(); n_loi = 0
    print(f'{"pid":>5} {"tiktok":24} {"mức":6} {"chế độ":7} {"giờ cũ":14} {"trạng thái":10} kênh mới')
    for x in ds:
        k = kiem_truoc(c, x, ban)
        if 'loi' in k: print(x['pid'], 'LỖI', k['loi']); n_loi += 1; continue
        tr = 'ĐÃ XONG' if tt.get(str(x['pid']), {}).get('xong') else ('lịch bật' if k['bat'] else 'lịch TẮT')
        print(f"{x['pid']:>5} {x['tiktok'][:24]:24} {x['muc']:6} {'chia' if x['chia'] else 'shorts':7} {','.join(k['slots']):14} {tr:10} {x['kenh']}"
              + (f"   ⚠ {'; '.join(k['canh'])}" if k['canh'] else ''))
        n_loi += bool([w for w in k['canh'] if 'KHÔNG làm' in w])
    c.close()
    print(f'\nShorts: {sum(1 for x in ds if not x["chia"])} nick | chia phần: {sum(1 for x in ds if x["chia"])} nick | giữ lại: {GIU} | nick bị chặn: {n_loi}')


def thu_tai(url):
    p = subprocess.run([YT, '--simulate', '--no-warnings', '-q', url],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
    # 22/12: YouTube chan IP MAY ("not a bot") khong phai video hong — app tai qua proxy YT rieng van dang duoc. Truoc: 10 nick M1
    # vua doi kenh bi de TAT lich oan. Bi chan → hoi oembed: video con song = coi nhu dat; chet / khong hoi duoc = van bao loi.
    if p.returncode != 0 and 'not a bot' in (p.stderr or '') and con_song(url):
        print('  thử tải: YouTube chặn IP máy (not a bot), oembed báo video còn sống → coi như đạt', flush=True)
        return True, ''
    return p.returncode == 0, (p.stderr.strip().splitlines() or [''])[-1][:150]


def con_song(url):
    import urllib.request
    try:
        with urllib.request.urlopen('https://www.youtube.com/oembed?format=json&url=' + url.replace('/shorts/', '/watch?v='), timeout=20) as r:
            return r.status == 200
    except Exception:
        return False


def hang_doi(c, pid):
    rows = c.execute("select video_type, duration_sec, video_url from channel_videos where profile_id = ? and auto = 0 and status = 'pending' "
                     "order by sort_seq, published_at, id", (pid,)).fetchall()
    loai = {}
    for r in rows: loai[r[0]] = loai.get(r[0], 0) + 1
    return rows, loai


def mot_nick(x, tt, may):
    pid = x['pid']; t = tt.setdefault(str(pid), {})
    if t.get('xong'): return
    c = db(); k = kiem_truoc(c, x, da_ban()); c.close()
    if 'loi' in k or any('KHÔNG làm' in w for w in k['canh']):
        print(pid, 'BỎ QUA:', k.get('loi') or k['canh']); t['loi'] = 'bỏ qua: ' + str(k.get('loi') or k['canh']); luu_tt(tt); return
    while gan_gio(k['slots']):
        print(f'  {pid}: đang trong ±15 phút quanh giờ đăng {gan_gio(k["slots"])} → chờ 60 s', flush=True); time.sleep(60)
    os.makedirs(SAO, exist_ok=True)
    f_sao = os.path.join(SAO, f'lich_{pid}_truoc.json')
    cfg0 = may.json_tool('schedule_get', {'profile': pid})
    if not os.path.exists(f_sao): json.dump(cfg0, open(f_sao, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    cf = cfg0['config']
    # 1. lưu TẮT kênh mới, giữ nguyên mọi cấu hình khác. Nick Shorts: contentType='short' + trần 3p.
    cau = {kk: cf[kk] for kk in KHOA}
    cau.update(profile=pid, enabled=False, youtubeUrl=x['kenh'], contentType=('both' if x['chia'] else 'short'))
    if cau.get('aiTargetLang') not in ('ja', 'en', 'ko', 'de', 'fr', 'pt', 'es', 'it'):
        print(f"  {pid}: aiTargetLang {cau.get('aiTargetLang')!r} -> 'en'"); t['sua_lang'] = cau.get('aiTargetLang'); cau['aiTargetLang'] = 'en'
    cau.update(CHIA if x['chia'] else TRAN3P)
    if cau.get('videoSource') == 'local': cau.update(videoSource='youtube', folderPath='')   # 01/01: nick dang tu tep tai san, doi kenh ma giu nguon 'local' thi khong co gi de dang
    may.json_tool('schedule_save', cau)
    g = may.json_tool('schedule_get', {'profile': pid})['config']
    sai = [kk for kk in ('enabled', 'youtubeUrl', 'timeSlots', 'postOrder', 'aiTargetLang', 'useAiContent', 'splitEnabled', 'contentType') if g.get(kk) != cau[kk]]
    if sai: t['loi'] = f'lưu lệch {sai}'; luu_tt(tt); print(pid, 'LỖI lưu lệch', sai); return
    t['luu'] = 'ok'; t['url_cu'] = cf['youtubeUrl']; luu_tt(tt)
    # 1b. kênh cũ còn hàng chờ video chết -> xoá hàng chờ cũ trước khi nạp kênh mới
    if k['cho'] > 0:
        may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'}); t['xoa_cho_cu'] = k['cho']; luu_tt(tt); print(f'  {pid}: đã xoá {k["cho"]} video chờ cũ', flush=True)
    # 2. nạp video (thử lại 1 lần nếu video dài lọt vào nhóm Shorts)
    for lan in (1, 2):
        t0 = time.time()
        kq, n, by = nap68.nap(may, pid)
        c = db(); rows, loai = hang_doi(c, pid); c.close()
        t['nap'] = {'videoCount': n, 'byStatus': by, 'giay': round(time.time() - t0), 'cho': len(rows), 'loai': loai}
        if (not x['chia']) and loai.get('video') and lan == 1:
            print(f'  {pid}: {loai["video"]} video dài lọt vào nhóm Shorts → xoá hàng chờ và nạp lại'); may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'}); continue
        break
    canh = []
    if len(rows) < IT_NHAT: canh.append(f'chỉ {len(rows)} video chờ')
    if x['chia'] and not loai.get('video'): canh.append('chia phần nhưng KHÔNG có video dài')
    if (not x['chia']) and loai.get('video'): canh.append(f'{loai["video"]} video dài lọt')
    # 3. thử tải video đầu hàng (IP máy)
    if rows:
        ok, loi = thu_tai(rows[0][2]); t['thu'] = {'url': rows[0][2], 'ok': ok, 'loi': '' if ok else loi}
        if not ok: canh.append('thử tải LỖI: ' + loi)
    t['canh'] = canh; luu_tt(tt)
    print(f'[{time.strftime("%H:%M:%S")}] {pid} {x["handle"]}: {len(rows)} video chờ {loai} {"⚠ " + "; ".join(canh) if canh else "OK"}')
    if canh: print(f'  {pid}: CHƯA BẬT (để TẮT cho người dùng xem)'); return
    # 4. BẬT lại (giữ nguyên cấu hình; contentType='short' đã khoá trong KHOA)
    while gan_gio(k['slots']): time.sleep(60)
    cf2 = may.json_tool('schedule_get', {'profile': pid})['config']
    # BẪY nap68: schedule_import_channel lật content_type -> 'both'. ÉP lại khi BẬT (nick Shorts = 'short').
    cf2['contentType'] = 'both' if x['chia'] else 'short'
    may.json_tool('schedule_save', {'profile': pid, 'enabled': True, **{kk: cf2[kk] for kk in KHOA}})
    g2 = may.json_tool('schedule_get', {'profile': pid})['config']
    sai = [kk for kk in KHOA if g2.get(kk) != cf2.get(kk)] + ([] if g2['enabled'] else ['enabled'])
    t['bat'] = 'ok' if not sai else f'lệch {sai}'; t['bat_luc'] = datetime.now().isoformat(timespec='seconds'); t['xong'] = (t['bat'] == 'ok'); luu_tt(tt)
    print(f'  {pid} BẬT {t["bat"]} giờ {g2["timeSlots"]} ct={g2["contentType"]}')


def chay_that(ds, tt, nhom, chi):
    from mcp import may
    viec = [x for x in ds if x['chia'] == (nhom == 'chia') and (not chi or x['pid'] in chi) and not tt.get(str(x['pid']), {}).get('xong')]
    print(f'CHẠY THẬT nhóm {nhom}: {len(viec)} nick', flush=True)
    th = None
    if nhom == 'shorts':
        th = threading.Thread(target=nap68.diet_videos, daemon=True); th.start()   # chỉ nhóm Shorts mới diệt tab /videos
    try:
        for i, x in enumerate(viec, 1):
            print(f'--- {i}/{len(viec)} #{x["pid"]} {x["tiktok"]} → {x["handle"]}', flush=True)
            try:
                mot_nick(x, tt, may)
            except Exception as e:
                tt.setdefault(str(x['pid']), {})['loi'] = repr(e)[:200]; luu_tt(tt); print(f'  {x["pid"]}: LỖI {e!r}', flush=True)
            if loi_tai_gan_day() >= 20:
                print('  >=20 bài lỗi tải trong 20 phút → nghỉ 15 phút', flush=True); time.sleep(900)
            time.sleep(10)
    finally:
        if th: nap68.dung.set(); print('đã dừng tab /videos:', len(nap68.da_dung))


def ghi(ds, tt):
    tep = os.path.join(DA, 'data', 'kenh_youtube.json'); sao = tep.replace('.json', '_truoc_2nick_0512.json')
    if not os.path.exists(sao): shutil.copy2(tep, sao)
    k = json.load(open(tep, encoding='utf-8'))
    da_f = open(os.path.join(DA, 'data', 'tim_link_2110', 'link_DA_DUNG.txt'), 'a', encoding='utf-8'); n = 0
    for x in ds:
        t = tt.get(str(x['pid']), {})
        if not t.get('xong') or t.get('ghi'): continue
        ly_do = LY_DO.get(x['pid'], 'Ngách xấu (0 view/bóp, #20 gõ 141) - người dùng duyệt 05/12')
        muc = next((e for e in k['phan_cong'] if e.get('profile_id') == x['pid']), None)
        if muc:
            k.setdefault('kenh_da_dung', []).append({'kenh': muc.get('kenh'), 'channel_id': muc.get('channel_id'), 'ten_kenh': muc.get('ten_kenh'),
                'profile_id': x['pid'], 'ngay_doi': '2026-12-05', 'ly_do': ly_do, 'sub': muc.get('sub')})
            muc.update({'kenh': x['handle'], 'channel_id': x['channel_id'], 'ten_kenh': x['ten_kenh'], 'quoc_gia': x['quoc_gia'], 'sub': x['sub'],
                        'key': 'Đổi 05/12 người dùng duyệt 05/12 (data/de_xuat_2nick_0512.json)', 'loai_video': 'chỉ Shorts',
                        'nguon': 'data/de_xuat_2nick_0512.json', 'link': x['kenh'], 'chu_de': x['chu_de'], 'ngay_gan': datetime.now().strftime('%Y-%m-%dT%H:%M:%S')})
            muc.pop('canh_bao', None); muc.pop('ngoai_le', None)
        else:
            k['phan_cong'].append({'profile_id': x['pid'], 'tiktok': x['tiktok'], 'kenh': x['kenh'], 'channel_id': x['channel_id'], 'ten_kenh': x['ten_kenh'],
                                   'quoc_gia': x['quoc_gia'], 'sub': x['sub'], 'key': 'Đổi 05/12', 'link': x['kenh'], 'chu_de': x['chu_de'], 'loai_video': 'chỉ Shorts', 'ngay_gan': datetime.now().strftime('%Y-%m-%dT%H:%M:%S')})
        da_f.write(f"{x['kenh']}\tprofile {x['pid']}\t{x['tiktok']}\tlấy 2026-12-05 ({ly_do})\n"); t['ghi'] = True; n += 1
    da_f.close()
    json.dump(k, open(tep, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); luu_tt(tt)
    print('đã ghi sổ', n, 'nick | sao lưu', sao)


if __name__ == '__main__':
    a = sys.argv[1:]
    ds, tt = doc()
    if not a: ke_hoach(ds, tt)
    elif a[0] == 'ghi': ghi(ds, tt)
    elif a[0] == '--that' and len(a) >= 2 and a[1] in ('shorts', 'chia'):
        chay_that(ds, tt, a[1], {int(v) for v in a[2].split(',')} if len(a) > 2 else None)
    else: sys.exit(__doc__)
