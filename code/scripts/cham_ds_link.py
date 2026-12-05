"""Cham mot danh sach link kenh YouTube nguoi dung tu dua (26/11/2026), theo dung luat cua tim_link_yt.danh_gia
(ky nang 02: "Nguoi dung tu dua danh sach link: van phai soat du luat"). Ghi noi vao data/tim_link_2110/danh_gia.jsonl
de xuat_kho_link.py xuat ra kho link chuan. Chi doc mang, khong ghi vao app.

    python -X utf8 scripts/cham_ds_link.py <file_link.txt> <chu_de>
"""
import json, os, sys
sys.stdout.reconfigure(encoding='utf-8')
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
import yt_dlp
import tim_link_yt as t


def doi_link(url):
    opt = {'extract_flat': True, 'playlistend': 1, 'quiet': True, 'no_warnings': True, 'ignoreconfig': True}
    with yt_dlp.YoutubeDL(opt) as y:
        d = y.extract_info(url.rstrip('/') + '/videos', download=False)
    return dict(cid=d.get('channel_id'), handle=d.get('uploader_id'), ten=d.get('channel') or d.get('title'),
                sub=d.get('channel_follower_count'))


def chay(f, chu_de):
    os.makedirs(t.OUT, exist_ok=True)
    tranh = t.bo_tranh()
    da_co = {k['cid'] for k in t.doc_jsonl(t.DANH_GIA)}
    for url in [l.strip() for l in open(f, encoding='utf-8') if l.strip().startswith('http')]:
        try:
            c = doi_link(url)
        except Exception as e:
            print('LOI doc kenh', url, str(e)[:150], flush=True); continue
        if not c['cid']:
            print('KHONG RA channel_id', url); continue
        if c['cid'] in da_co:
            print('DA CHAM ROI', url); continue
        c['key'] = chu_de
        try:
            kq = t.danh_gia(c, tranh)
        except Exception as e:
            kq = dict(c, loi=f'{type(e).__name__}: {e}'[:300])
        open(t.DANH_GIA, 'a', encoding='utf-8').write(json.dumps(kq, ensure_ascii=False) + '\n')
        print(f"{'DAT' if kq.get('dat') else 'BO '} {c['handle']} | sub {c['sub']} | {kq.get('so_video')} video | "
              f"Shorts {kq.get('so_shorts_mau')} (1k: {kq.get('shorts_1k')}) | dai 1k {kq.get('dai_1k')} | "
              f"{kq.get('quoc_gia')} | {kq.get('bo') or kq.get('loi') or kq.get('khong_loi') or ''}", flush=True)


if __name__ == '__main__':
    chay(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'military')
