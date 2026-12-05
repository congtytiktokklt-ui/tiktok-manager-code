"""05/12/2026: THI NGHIEM kenh nguon NHO (<50k sub) vs kenh LON (>=50k) — cho_duyet nc_0412_kenh_nho.
Nguoi dung duyet 05/12: "dong y, nick TEST thoi" -> CHI nick lo TEST (phan_lo.la_test), lo 6t0 407-466 CHUA dang bai nao.

Chia 30 nick (can deu A/B nuoi chan/le, Chrome 150/158, kieu shorts/chia phan; khong nick nao thuoc nhom newest):
  THU (kenh nho, giu nguyen kenh dang gan):   410 411 413 414 422 425 430 434 440 451 453 454 461 463 465
  DOI CHUNG (kenh >=50k): 10 nick dang san kenh lon + 5 nick DOI tu kenh nho sang kenh lon cung chu de (DOI duoi day).
  Bo ra (khong vao thi nghiem, khong dong): 420 444 452 460 (kenh 39-47k sat nguong 50k).
Kenh moi lay tu kho da duyet (kho_kenh.da_duyet), da dem Shorts bang yt-dlp 05/12.
Lich van TAT; hen bat 06/12 18:11 (hen_bat_lich.json) giu nguyen -> script cap nhat ke_hoach gan_kenh/0412_1749 cho 5 nick
de hen_bat_lich nhan kenh moi (khong thi chuoi_89.bat bao "kenh trong app khac ke hoach").

    py -X utf8 scripts/thi_nghiem_kenh_nho_0512.py                  # THU: in ke hoach, khong ghi gi
    py -X utf8 scripts/thi_nghiem_kenh_nho_0512.py --that shorts    # doi kenh nick Shorts (424, 443)
    py -X utf8 scripts/thi_nghiem_kenh_nho_0512.py --that chia      # doi kenh nick chia phan (441, 450, 455)
    py -X utf8 scripts/thi_nghiem_kenh_nho_0512.py ghi              # ghi so kenh_youtube + ke_hoach hen bat + data/thi_nghiem_kenh_nho.json
Hoan tac: lich cu o data/sao_luu_0512_kenh_nho/lich_<pid>_truoc.json (kenh cu cung ghi trong data/thi_nghiem_kenh_nho.json).
"""
import json, os, shutil, sqlite3, sys, threading, time
from datetime import datetime
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
from ap_dung_2110 import KHOA, DB
import nap68, phan_lo

NGAY = '2026-12-05'
TT = os.path.join(DA, 'data', 'thi_nghiem_kenh_nho_0512_tt.json')
SAO = os.path.join(DA, 'data', 'sao_luu_0512_kenh_nho')
KH_HEN = os.path.join(DA, 'data', 'gan_kenh', '0412_1749', 'ke_hoach.json')
TN = os.path.join(DA, 'data', 'thi_nghiem_kenh_nho.json')
IT_NHAT = 30

THU = [410, 411, 413, 414, 422, 425, 430, 434, 440, 451, 453, 454, 461, 463, 465]
DOI_CHUNG_SAN = [412, 415, 421, 423, 431, 432, 433, 442, 462, 464]
BO_RA = [420, 444, 452, 460]
# 5 nick doi sang kenh lon. chia = giu nguyen kieu cu cua nick (both = chia phan / short).
DOI = {
    424: dict(handle='@ThePapa1947', cid='UCtoVe9Ixx22k3QqfX88_Oiw', ten='ThePapa1947', sub=67400, quoc_gia='United States', chu_de='ren - thu cong', trung_vi=6300, shorts=30, chia=False),
    441: dict(handle='@wilderness-camping', cid='UCjyrjSuQq7L7398fahGHrqw', ten='Wilderness Camping', sub=57900, quoc_gia='United States', chu_de='thien nhien - sinh ton', trung_vi=15000, shorts=37, chia=True),
    443: dict(handle='@RunwayImpact', cid='UCxQai6Py0Ga_QEuJD1ZgwLQ', ten='Runway Impac', sub=80600, quoc_gia='United States', chu_de='hang khong - may bay', trung_vi=865000, shorts=52, chia=False),
    450: dict(handle='@RazorRC', cid='UCvBsCax9sgvtVCkxa59biUg', ten='Razor RC', sub=58800, quoc_gia='United States', chu_de='xe - may moc', trung_vi=8200, shorts=26, chia=True),
    455: dict(handle='@bassntroutfishing', cid='UCEerNXR2etF-v5hLpbnlb1g', ten="Bass'N'Trout", sub=71400, quoc_gia='United States', chu_de='thien nhien - sinh ton', trung_vi=10000, shorts=58, chia=True),
}
for _p, _x in DOI.items(): _x.update(pid=_p, kenh=f"https://www.youtube.com/{_x['handle']}/shorts")
CHIA = {'splitEnabled': True, 'splitMode': 'minutes', 'splitOverMinutes': 3, 'splitPartMinutes': 3, 'splitPartCount': 3,
        'splitRandomOne': True, 'forceMinDuration': False}


def db():
    return sqlite3.connect(f'file:{DB}?mode=ro', uri=True)


def doc_tt():
    return json.load(open(TT, encoding='utf-8')) if os.path.exists(TT) else {}


def luu_tt(tt):
    json.dump(tt, open(TT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def da_ban():
    f = os.path.join(DA, 'data', 'da_ban.json')
    return {int(k) for k in json.load(open(f, encoding='utf-8'))} if os.path.exists(f) else set()


def thong_tin(c, pid):
    """-> dict trang thai 1 nick tu DB (chi doc)."""
    r = c.execute('select p.folder_id, p.chrome_version, p.deleted_at, coalesce(p.cookie,""), s.enabled, s.youtube_url, s.content_type, s.post_order, s.time_slots, '
                  "(select count(*) from channel_videos v where v.profile_id = p.id and v.status = 'pending'), "
                  "(select count(*) from channel_videos v where v.profile_id = p.id and v.status != 'pending') "
                  'from profiles p left join profile_schedules s on s.profile_id = p.id where p.id = ?', (pid,)).fetchone()
    return dict(folder=r[0], chrome=int(r[1] or 0), xoa=bool(r[2]), dang_nhap=bool(r[3]), bat=bool(r[4]), url=r[5], ct=r[6], order=r[7],
                slots=json.loads(r[8] or '[]'), cho=r[9], da_dang=r[10])


def kiem_tat_ca():
    """Chan cung: moi nick phai la TEST, chua ban, chua xoa, folder chinh, lich TAT, chua dang bai, khong newest."""
    c = db(); ban = da_ban(); loi = []
    from cau_hinh import doc as doc_ch
    fid = c.execute('select id from folders where name=?', (doc_ch()['folder_chinh'],)).fetchone()[0]
    newest = set(json.load(open(os.path.join(DA, 'data', 'thu_newest_3011.json'), encoding='utf-8')))
    ds = {}
    for pid in THU + DOI_CHUNG_SAN + list(DOI):
        t = thong_tin(c, pid); ds[pid] = t
        if not phan_lo.la_test(pid): loi.append(f'{pid} KHÔNG phải TEST')
        if pid in ban: loi.append(f'{pid} đã bán')
        if t['xoa'] or t['folder'] != fid: loi.append(f'{pid} không ở folder chính / đã xoá')
        if t['bat']: loi.append(f'{pid} lịch đang BẬT')
        if t['da_dang']: loi.append(f'{pid} đã có {t["da_dang"]} bài')
        if pid in newest: loi.append(f'{pid} thuộc nhóm newest')
        if t['order'] == 'newest': loi.append(f'{pid} post_order newest')
    c.close()
    return ds, loi


def ke_hoach():
    ds, loi = kiem_tat_ca(); tt = doc_tt()
    k = {e.get('profile_id'): e for e in json.load(open(os.path.join(DA, 'data', 'kenh_youtube.json'), encoding='utf-8'))['phan_cong']}
    def dong(nhom, pid):
        t = ds[pid]; e = k.get(pid, {}); moi = DOI.get(pid)
        return (f"{nhom:9} {pid:>4} {'chẵn' if pid % 2 == 0 else 'lẻ ':4} cr{t['chrome']} {t['ct']:5} {e.get('chu_de','')[:22]:22} {e.get('sub') or 0:>8} {e.get('kenh','')}"
                + (f"  → ĐỔI {moi['handle']} ({moi['sub']}, {moi['shorts']} Shorts) {'[ĐÃ XONG]' if tt.get(str(pid), {}).get('xong') else ''}" if moi else ''))
    for p in THU: print(dong('THỬ', p))
    for p in DOI_CHUNG_SAN + sorted(DOI): print(dong('ĐỐI CHỨNG', p))
    for nhom, l in (('THỬ', THU), ('ĐỐI CHỨNG', DOI_CHUNG_SAN + list(DOI))):
        print(f"{nhom}: {len(l)} nick | chẵn {sum(p % 2 == 0 for p in l)} lẻ {sum(p % 2 for p in l)} | "
              f"158: {sum(ds[p]['chrome'] == 158 for p in l)} 150: {sum(ds[p]['chrome'] == 150 for p in l)} | both {sum(ds[p]['ct'] == 'both' for p in l)}")
    trung = set(THU) & set(DOI_CHUNG_SAN + list(DOI))
    if trung: loi.append(f'trùng nhóm {trung}')
    print('LỖI chặn:', loi or 'không')
    return loi


def mot_nick(x, tt, may):
    pid = x['pid']; t = tt.setdefault(str(pid), {})
    if t.get('xong'): return
    c = db(); k = thong_tin(c, pid); c.close()
    if k['bat'] or k['da_dang'] or pid in da_ban() or not phan_lo.la_test(pid):
        t['loi'] = 'bỏ qua: lịch bật / đã đăng / đã bán / không TEST'; luu_tt(tt); print(pid, t['loi']); return
    os.makedirs(SAO, exist_ok=True)
    f_sao = os.path.join(SAO, f'lich_{pid}_truoc.json')
    cfg0 = may.json_tool('schedule_get', {'profile': pid})
    if not os.path.exists(f_sao): json.dump(cfg0, open(f_sao, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    cf = cfg0['config']
    ct = 'both' if x['chia'] else 'short'
    # 1. luu TAT kenh moi, giu nguyen moi cau hinh khac (gio, post_order, AI...)
    cau = {kk: cf[kk] for kk in KHOA}
    cau.update(profile=pid, enabled=False, youtubeUrl=x['kenh'], contentType=ct, **CHIA)
    may.json_tool('schedule_save', cau)
    g = may.json_tool('schedule_get', {'profile': pid})['config']
    sai = [kk for kk in ('enabled', 'youtubeUrl', 'timeSlots', 'postOrder', 'aiTargetLang', 'useAiContent', 'splitEnabled', 'contentType') if g.get(kk) != cau[kk]]
    if sai: t['loi'] = f'lưu lệch {sai}'; luu_tt(tt); print(pid, 'LỖI lưu lệch', sai); return
    t['luu'] = 'ok'; t['url_cu'] = cf['youtubeUrl']; luu_tt(tt)
    # 2. xoa hang cho kenh cu, nap kenh moi (nick Shorts: video dai lot vao thi nap lai 1 lan)
    if k['cho'] > 0:
        may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'}); t['xoa_cho_cu'] = k['cho']; luu_tt(tt); print(f'  {pid}: đã xoá {k["cho"]} video chờ cũ')
    for lan in (1, 2):
        t0 = time.time()
        kq, n, by = nap68.nap(may, pid)
        c = db()
        rows = c.execute("select video_type, video_url from channel_videos where profile_id = ? and auto = 0 and status = 'pending' order by sort_seq, published_at, id", (pid,)).fetchall()
        c.close(); loai = {}
        for r in rows: loai[r[0]] = loai.get(r[0], 0) + 1
        t['nap'] = {'videoCount': n, 'byStatus': by, 'giay': round(time.time() - t0), 'cho': len(rows), 'loai': loai}
        if (not x['chia']) and loai.get('video') and lan == 1:
            print(f'  {pid}: {loai["video"]} video dài lọt vào nhóm Shorts → xoá và nạp lại'); may.json_tool('schedule_videos', {'profile': pid, 'action': 'clear'}); continue
        break
    # 3. BAY nap68: import_channel lat content_type -> 'both'. Ep lai kieu dung, VAN TAT (hen bat 06/12 lo phan bat).
    cf2 = may.json_tool('schedule_get', {'profile': pid})['config']
    cf2['contentType'] = ct
    may.json_tool('schedule_save', {'profile': pid, 'enabled': False, **{kk: cf2[kk] for kk in KHOA}})
    g2 = may.json_tool('schedule_get', {'profile': pid})['config']
    canh = []
    if len(rows) < IT_NHAT: canh.append(f'chỉ {len(rows)} video chờ')
    if (not x['chia']) and loai.get('video'): canh.append(f'{loai["video"]} video dài lọt')
    if g2['enabled']: canh.append('lịch BẬT ngoài ý muốn')
    if g2['contentType'] != ct or g2['youtubeUrl'] != x['kenh']: canh.append(f"lệch ct={g2['contentType']} url={g2['youtubeUrl']}")
    t['canh'] = canh; t['xong'] = not canh; t['luc'] = datetime.now().isoformat(timespec='seconds'); luu_tt(tt)
    print(f'[{time.strftime("%H:%M:%S")}] {pid} → {x["handle"]}: {len(rows)} video chờ {loai} ct={g2["contentType"]} bật={g2["enabled"]} '
          + ('⚠ ' + '; '.join(canh) if canh else 'OK (để TẮT, chờ hẹn bật 06/12)'))


def chay_that(nhom):
    if ke_hoach(): sys.exit('Có lỗi chặn → không chạy')
    from mcp import may
    tt = doc_tt()
    viec = [x for p, x in sorted(DOI.items()) if x['chia'] == (nhom == 'chia') and not tt.get(str(p), {}).get('xong')]
    print(f'CHẠY THẬT nhóm {nhom}: {len(viec)} nick')
    th = None
    if nhom == 'shorts': th = threading.Thread(target=nap68.diet_videos, daemon=True); th.start()
    try:
        for x in viec:
            try: mot_nick(x, tt, may)
            except Exception as e: tt.setdefault(str(x['pid']), {})['loi'] = repr(e)[:200]; luu_tt(tt); print(f'  {x["pid"]}: LỖI {e!r}')
            time.sleep(10)
    finally:
        if th: nap68.dung.set()


def ghi():
    tt = doc_tt()
    xong = [p for p in DOI if tt.get(str(p), {}).get('xong')]
    # 1. so kenh_youtube.json
    tep = os.path.join(DA, 'data', 'kenh_youtube.json'); sao = tep.replace('.json', '_truoc_kenh_nho_0512.json')
    if not os.path.exists(sao): shutil.copy2(tep, sao)
    k = json.load(open(tep, encoding='utf-8')); pc = {e.get('profile_id'): e for e in k['phan_cong']}
    cu = {p: dict(pc.get(p, {})) for p in THU + DOI_CHUNG_SAN + list(DOI)}
    da_f = open(os.path.join(DA, 'data', 'tim_link_2110', 'link_DA_DUNG.txt'), 'a', encoding='utf-8'); n = 0
    for p in xong:
        t = tt[str(p)]; x = DOI[p]; muc = pc.get(p)
        if t.get('ghi') or not muc: continue
        k.setdefault('kenh_da_dung', []).append({'kenh': muc.get('kenh'), 'channel_id': muc.get('channel_id'), 'ten_kenh': muc.get('ten_kenh'), 'profile_id': p,
                                                 'ngay_doi': NGAY, 'ly_do': 'Thí nghiệm kênh nhỏ vs lớn: nick vào nhóm ĐỐI CHỨNG (kênh ≥50k)', 'sub': muc.get('sub')})
        muc.update({'kenh': x['handle'], 'channel_id': x['cid'], 'ten_kenh': x['ten'], 'quoc_gia': x['quoc_gia'], 'sub': x['sub'], 'link': x['kenh'],
                    'chu_de': x['chu_de'], 'loai': 'chia_phan' if x['chia'] else 'shorts', 'ngay_gan': NGAY,
                    'key': 'Thí nghiệm kênh nhỏ 05/12 (data/thi_nghiem_kenh_nho.json)', 'thi_nghiem': 'kenh_nho_doi_chung'})
        tiktok = (muc.get('tiktok') or '')
        da_f.write(f"{x['kenh']}\tprofile {p}\t{tiktok}\tlấy {NGAY} (thí nghiệm kênh nhỏ - đối chứng)\n"); t['ghi'] = True; n += 1
    for p in THU: pc[p]['thi_nghiem'] = 'kenh_nho_thu'
    for p in DOI_CHUNG_SAN: pc[p]['thi_nghiem'] = 'kenh_nho_doi_chung'
    da_f.close(); json.dump(k, open(tep, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    # 2. ke hoach hen bat 06/12: kenh moi cho 5 nick (khong thi chuoi_89.bat tu choi vi "kenh trong app khac ke hoach")
    sao2 = KH_HEN.replace('.json', '_truoc_kenh_nho_0512.json')
    if not os.path.exists(sao2): shutil.copy2(KH_HEN, sao2)
    kh = json.load(open(KH_HEN, encoding='utf-8'))
    for g in kh['gan']:
        x = DOI.get(g['pid'])
        if x and g['pid'] in xong:
            g.update(handle=x['handle'], kenh=x['kenh'], cid=x['cid'], ten=x['ten'], sub=x['sub'], quoc_gia=x['quoc_gia'], chu_de=x['chu_de'], trung_vi=x['trung_vi'])
    json.dump(kh, open(KH_HEN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # 3. file thi nghiem (giu kenh cu de hoan tac)
    c = db(); ds = {p: thong_tin(c, p) for p in cu}; c.close()
    def nick(p, nhom):
        e = cu[p]; x = DOI.get(p)
        return {'pid': p, 'nhom': nhom, 'nuoi': 'chan_nuoi' if p % 2 == 0 else 'le_khong_nuoi', 'chrome': ds[p]['chrome'], 'content_type': ds[p]['ct'],
                'chu_de': (x or e).get('chu_de'), 'kenh': x['handle'] if x and p in xong else e.get('kenh'), 'sub': x['sub'] if x and p in xong else e.get('sub'),
                'doi_kenh': bool(x and p in xong), 'kenh_cu': e.get('kenh') if x else None, 'link_cu': e.get('link') if x else None,
                'sub_cu': e.get('sub') if x else None, 'sao_luu_lich': f'data/sao_luu_0512_kenh_nho/lich_{p}_truoc.json' if x else None}
    tn = {'ten': 'Kênh nguồn NHỎ (<50k sub) vs LỚN (≥50k sub)', 'ma_cho_duyet': 'nc_0412_kenh_nho', 'bat_dau': NGAY,
          'gan_kenh': {'nhom_thu': '2026-12-04 (giữ kênh từ lúc gán)', 'doi_kenh_5_nick': NGAY}, 'bat_lich_hen': '2026-12-06T18:11',
          'so_ket_qua': '2026-12-14', 'cach_so': 'Chỉ tính video đăng SAU ngày gán kênh (cả 30 nick chưa đăng bài nào trước 06/12): view trung vị, % Trùng, % 0-view, +fl/nick/ngày, % bóp. Không tự đổi cả máy.',
          'dieu_kien_nguoi_dung': 'chỉ nick lô TEST (duyệt 05/12)', 'bo_ra': BO_RA,
          'can_bang': 'mỗi nhóm 7-8 chẵn/lẻ (A/B nuôi), 7-8 Chrome 150/158, không nick newest; THỬ 6 chia phần / 9 shorts, ĐỐI CHỨNG 7/8',
          'hoan_tac': 'Đổi lại youtube_url = link_cu cho nick doi_kenh=true (lịch cũ trong sao_luu_lich), sổ: data/kenh_youtube_truoc_kenh_nho_0512.json',
          'nick': [nick(p, 'thu') for p in THU] + [nick(p, 'doi_chung') for p in DOI_CHUNG_SAN + sorted(DOI)]}
    json.dump(tn, open(TN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'đã ghi sổ {n} nick đổi kênh | ke_hoach hẹn bật cập nhật {len(xong)} | {TN}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: ke_hoach()
    elif a[0] == 'ghi': ghi()
    elif a[0] == '--that' and len(a) >= 2 and a[1] in ('shorts', 'chia'): chay_that(a[1])
    else: sys.exit(__doc__)
