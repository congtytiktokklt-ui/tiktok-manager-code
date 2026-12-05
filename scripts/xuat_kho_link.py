"""Sổ kho link chưa dùng: kênh nào, cài lịch kiểu nào (24/10/2026, người dùng: "lưu rõ lại thông tin kênh nào như nào
để sau làm cho dễ, nhất là các kênh cần bật chia phần").

Đọc kết quả tim_link_yt (danh_gia.jsonl, trừ kênh đã giao / gửi máy khác / bỏ) → 3 nơi:
  data/tim_link_2110/kho_link_<ngày>.json   mỗi kênh 1 bản ghi + 'cai_dat' (dùng cho script giao link sau này)
  Desktop\\<n>_link_CHUA_DUNG_<ngày>.xlsx    trang Hướng dẫn / Shorts / Chia phần (+ .txt cùng thứ tự)
  data/tim_link_2110/KHO_LINK_<ngày>.md     ghi chú cách làm từng loại kênh

Loại kênh:
  shorts                kho Shorts đủ và Shorts có view → nạp chỉ Shorts, không chia phần.
  chia_phan_bat_buoc    Shorts < 41 (đọc 60 Shorts mới nhất) → kho chỉ đủ khi nạp cả video dài → bật chia phần.
  chia_phan_them_dai    Shorts đủ số nhưng < 10 Shorts >= 1000 view, video dài mới đủ view → nạp cả video dài + chia phần.

    python -X utf8 scripts/xuat_kho_link.py              # ngày hôm nay
    python -X utf8 scripts/xuat_kho_link.py 24-10        # đặt nhãn ngày cho tên file
"""
import json, os, sys, time
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
import tim_link_yt as t
from them_kenh_dai_2210 import CHIA   # cài chia phần đang chạy tốt ở lô 1 và 2 kênh 22/10

DESKTOP = next((p for p in (os.path.join(os.path.expanduser('~'), 'OneDrive', 'Desktop'), os.path.join(os.path.expanduser('~'), 'Desktop')) if os.path.isdir(p)), os.path.join(os.path.expanduser('~'), 'Desktop'))   # 26/11: Desktop may nay nam trong OneDrive
TEN_LOAI = {'shorts': 'Shorts', 'chia_phan_bat_buoc': 'Chia phần – bắt buộc (ít Shorts)',
            'chia_phan_them_dai': 'Chia phần – Shorts ít view, thêm video dài'}
CACH_CAI = {
    'shorts': 'Nạp CHỈ Shorts: schedule_import_channel kiểu both rồi dừng ngay yt-dlp đọc /videos (như lô 22/10, '
              'ap_dung_2210 nap); kiểm schedule_videos không có video_type="video" (lọt thì clear rồi nạp lại). '
              'Không bật chia phần. Slot thường.',
    'chia_phan': 'Nạp CẢ video dài: both, KHÔNG dừng /videos. schedule_save thêm ' + json.dumps(CHIA, ensure_ascii=False)
                 + ' (video > 10 phút cắt phần 5 phút, các phần đăng liền trong cùng slot; như them_kenh_dai_2210). '
                 'Khi xếp giờ coi mỗi slot kéo dài 25 phút (doi_gio_2210). Sau khi nạp đếm video_type: phải có "video".',
}


def loai(k):
    if not k.get('chia_phan'): return 'shorts'
    return 'chia_phan_bat_buoc' if (k.get('so_shorts_mau') or 0) < t.MIN_VIDEO else 'chia_phan_them_dai'


def kho():
    dd, bo = t.da_giao(), t.doc_bo()
    cuoi = {x['cid']: x for x in t.doc_jsonl(t.DANH_GIA)}
    uu = {n: i for i, n in enumerate(t.NUOC_NOI_TIENG_ANH)}
    ds = [x for c, x in cuoi.items() if x.get('dat') and c not in dd and c not in bo]
    # 5/11: da_dung() chỉ biết các lô phan_bo_* có nguồn tim_link_2110 → kênh giao từ kho 03-11/05-11 vẫn lọt lại kho.
    # Loại thêm: kênh đang có trong lịch app (kể cả tắt), trong kenh_youtube.json (phan_cong + kenh_da_dung),
    # và kênh kiem_tich_xanh còn 'xem' / 'bo' (chưa được người dùng cho dùng).
    import sqlite3
    ng = lambda u: (u or '').lower().rstrip('/').replace('/shorts', '').replace('/videos', '').rsplit('/', 1)[-1]
    dung = {ng(u) for (u,) in sqlite3.connect(f'file:{t.DB}?mode=ro', uri=True).execute("select youtube_url from profile_schedules where youtube_url != ''")}
    ky = json.load(open(os.path.join(t.DA, 'data', 'kenh_youtube.json'), encoding='utf-8'))
    dung |= {ng(e.get('kenh')) for e in ky.get('phan_cong', []) + ky.get('kenh_da_dung', [])}
    import kiem_tich_xanh as kx
    cho = {c for c, r in kx.ket_qua().items() if r.get('ket_luan') in ('xem', 'bo')}
    ds = [x for x in ds if ng(x.get('handle')) not in dung and x['cid'] not in cho]
    # cùng thứ tự link_CHUA_DUNG.txt: @ còn trống trên TikTok trước, rồi nước nói tiếng Anh, nhiều video >= 1000 view
    ds.sort(key=lambda k: (uu.get(k.get('quoc_gia'), 9 if k.get('quoc_gia') else 8), -(k.get('shorts_1k') or 0),
                           -(k.get('view_tb') or 0)))
    ds.sort(key=lambda k: bool(k.get('tiktok')))
    kq = []
    for i, k in enumerate(ds, 1):
        l = loai(k)
        kl = k.get('khong_loi') if str(k.get('khong_loi', '')).startswith('AI') else ''
        kq.append(dict(stt=i, link=t.link(k), channel_id=k['cid'], handle=k.get('handle'), ten=k.get('ten'),
                       sub=k.get('sub'), quoc_gia=k.get('quoc_gia') or '', chu_de=k.get('key'),
                       nhom_chu_de=['mạnh', 'thường', 'yếu'][t.thu_tu_key(k.get('key') or '')],
                       loai=l, so_shorts_mau=k.get('so_shorts_mau'), shorts_1k=k.get('shorts_1k'),
                       so_dai_mau=k.get('so_dai_mau', 0), dai_1k=k.get('dai_1k', 0), so_video_kenh=k.get('so_video'),
                       trung_vi_view_shorts=k.get('trung_vi'), view_tb=k.get('view_tb'),
                       khong_loi_ai=kl, at_tiktok_trong=not k.get('tiktok'),
                       tiktok_cung_ten=[f"@{x['u']} ({x.get('follower')} fl, {x.get('video')} video)" for x in k.get('tiktok', [])],
                       tieu_de_mau=(k.get('mau') or [])[:4],
                       cai_dat={'chia_phan': l != 'shorts', **({'schedule_save_them': CHIA} if l != 'shorts' else {}),
                                'slot_phut': 25 if l != 'shorts' else 2}))
    return kq


def xuat_xlsx(kq, file):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    hd = wb.active; hd.title = 'Hướng dẫn'
    dem = Counter(x['loai'] for x in kq)
    dong = [['Sổ kho link chưa dùng', f"{len(kq)} link · xuất {time.strftime('%d/%m/%Y %H:%M')}"], [],
            ['Loại kênh', 'Số link', 'Cách cài khi giao cho profile'],
            [TEN_LOAI['shorts'], dem['shorts'], CACH_CAI['shorts']],
            [TEN_LOAI['chia_phan_bat_buoc'], dem['chia_phan_bat_buoc'],
             'Kênh có < 41 Shorts: phải nạp cả video dài, không thì hết video sau vài tuần. ' + CACH_CAI['chia_phan']],
            [TEN_LOAI['chia_phan_them_dai'], dem['chia_phan_them_dai'],
             'Đủ Shorts nhưng Shorts ít view (< 10 video >= 1000 view), view nằm ở video dài. ' + CACH_CAI['chia_phan']],
            [],
            ['Cột', '', 'Ý nghĩa'],
            ['Kênh không lời (AI)', '', 'Tiêu đề không phải tiếng Anh nhưng AI chấm xem là hiểu, không cần lời (luật 24/10). Tô vàng.'],
            ['@ trên TikTok', '', '"còn trống": profile đặt được đúng @ kênh. Danh sách xếp nhóm này lên đầu.'],
            ['Nhóm chủ đề', '', 'mạnh / thường / yếu theo view TikTok đo 24/10 (bao_cao_view.py) – nên giao chủ đề mạnh trước.'],
            ['Shorts / dài (mẫu)', '', 'Số video đọc được trong 60 mới nhất của tab Shorts / tab video dài, và số video >= 1000 view.'],
            [],
            ['File dữ liệu cho script', '', 'data/tim_link_2110/kho_link_<ngày>.json (trường "loai", "cai_dat")']]
    for r in dong: hd.append(r)
    for r in (1, 3, 8):
        for c in hd[r]: c.font = Font(bold=True)
    hd.column_dimensions['A'].width = 42; hd.column_dimensions['B'].width = 12; hd.column_dimensions['C'].width = 140
    for row in hd.iter_rows():
        for c in row: c.alignment = Alignment(wrap_text=True, vertical='top')

    cot = ['STT', 'Link', 'Tên kênh', 'Sub', 'Quốc gia', 'Chủ đề (key)', 'Nhóm chủ đề', 'Loại', 'Shorts (mẫu 60)',
           'Shorts >= 1000 view', 'Video dài (mẫu 60)', 'Dài >= 1000 view', 'Video cả kênh', 'Trung vị view Shorts',
           'Kênh không lời (AI)', '@ trên TikTok', 'Tiêu đề mẫu']
    vang = PatternFill('solid', fgColor='FFF2CC')
    for ten, chon in (('Shorts', lambda x: x['loai'] == 'shorts'), ('Chia phần', lambda x: x['loai'] != 'shorts')):
        ws = wb.create_sheet(f"{ten} ({sum(1 for x in kq if chon(x))})")
        ws.append(cot)
        for c in ws[1]: c.font = Font(bold=True)
        for x in (x for x in kq if chon(x)):
            ws.append([x['stt'], x['link'], x['ten'], x['sub'], x['quoc_gia'], x['chu_de'], x['nhom_chu_de'],
                       TEN_LOAI[x['loai']], x['so_shorts_mau'], x['shorts_1k'], x['so_dai_mau'], x['dai_1k'],
                       x['so_video_kenh'], x['trung_vi_view_shorts'], x['khong_loi_ai'],
                       'còn trống' if x['at_tiktok_trong'] else 'có acc khác (ít bài)', ' | '.join(x['tieu_de_mau'][:3])])
            if x['khong_loi_ai']:
                for c in ws[ws.max_row]: c.fill = vang
        for col, w in zip('ABCDEFGHIJKLMNOPQ', (6, 55, 30, 11, 15, 24, 10, 36, 9, 10, 9, 10, 10, 11, 45, 18, 90)):
            ws.column_dimensions[col].width = w
        ws.freeze_panes = 'C2'; ws.auto_filter.ref = ws.dimensions
    wb.save(file)


def xuat_md(kq, file, nhan):
    dem = Counter(x['loai'] for x in kq)
    cd = Counter(x['nhom_chu_de'] for x in kq)
    l = [f'# Kho link chưa dùng {nhan} ({len(kq)} link)', '',
         f"Xuất {time.strftime('%d/%m/%Y %H:%M')} bằng `scripts/xuat_kho_link.py` từ kết quả `tim_link_yt.py`. Dữ liệu từng kênh: "
         f"`kho_link_{nhan}.json`; Excel: Desktop `{len(kq)}_link_CHUA_DUNG_{nhan}.xlsx`.", '',
         '## Số lượng', '',
         f"- Shorts: **{dem['shorts']}**",
         f"- Chia phần: **{dem['chia_phan_bat_buoc'] + dem['chia_phan_them_dai']}** "
         f"(bắt buộc vì ít Shorts {dem['chia_phan_bat_buoc']}, Shorts ít view thêm video dài {dem['chia_phan_them_dai']})",
         f"- Kênh không lời (AI duyệt): {sum(1 for x in kq if x['khong_loi_ai'])}",
         f"- @ còn trống trên TikTok: {sum(1 for x in kq if x['at_tiktok_trong'])}",
         f"- Nhóm chủ đề (view TikTok 24/10): mạnh {cd['mạnh']}, thường {cd['thường']}, yếu {cd['yếu']}", '',
         '## Cách cài khi giao cho profile', '',
         f"**Kênh Shorts** – {CACH_CAI['shorts']}", '',
         f"**Kênh chia phần** – {CACH_CAI['chia_phan']}", '',
         '- Chia phần bắt buộc (Shorts < 41): thiếu video dài thì acc hết video sau ~2–3 tuần (2 bài/ngày).',
         '- Chia phần thêm video dài: Shorts đủ số nhưng ít view; view nằm ở video dài.',
         '- Lần nạp 22/10 từng bị phiên khác dừng mọi yt-dlp đọc /videos → chỉ ra Shorts. Trước khi nạp kênh chia phần, '
         'kiểm không có tiến trình "nap" nào đang dừng /videos; nạp xong đếm video_type="video" > 0.',
         '- Xếp giờ: slot chia phần coi như kéo dài 25 phút (tối đa ~11 phần × 2 phút), vẫn theo luật 16/10.', '',
         '## Trường trong kho_link json', '',
         '`loai` (shorts / chia_phan_bat_buoc / chia_phan_them_dai), `cai_dat` (chia_phan, schedule_save_them, slot_phut), '
         '`so_shorts_mau`/`shorts_1k`/`so_dai_mau`/`dai_1k` (đọc 60 video mới nhất mỗi tab), `khong_loi_ai`, '
         '`at_tiktok_trong`, `nhom_chu_de`, `channel_id`, `link`.', '']
    open(file, 'w', encoding='utf-8').write('\n'.join(l))


def main():
    nhan = sys.argv[1] if len(sys.argv) > 1 else time.strftime('%d-%m')
    kq = kho()
    js = os.path.join(t.OUT, f'kho_link_{nhan}.json')
    json.dump(dict(ngay=time.strftime('%Y-%m-%d %H:%M'), so_link=len(kq), cach_cai=CACH_CAI, kenh=kq),
              open(js, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    md = os.path.join(t.OUT, f'KHO_LINK_{nhan}.md')
    xuat_md(kq, md, nhan)
    xl = os.path.join(DESKTOP, f'{len(kq)}_link_CHUA_DUNG_{nhan}.xlsx')
    try:
        xuat_xlsx(kq, xl)
    except OSError:   # file đang mở trong Excel
        xl = xl.replace('.xlsx', f"_{time.strftime('%H%M')}.xlsx"); xuat_xlsx(kq, xl)
    open(os.path.join(DESKTOP, f'{len(kq)}_link_CHUA_DUNG_{nhan}.txt'), 'w', encoding='utf-8').write(
        ''.join(x['link'] + '\n' for x in kq))
    print(Counter(x['loai'] for x in kq), '→', js, md, xl, sep='\n')


if __name__ == '__main__':
    main()
