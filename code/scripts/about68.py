"""Đọc trang About 68 kênh (quốc gia, link, số video, tổng view, ngày lập, mô tả, link TikTok). Nghỉ 2 giây/kênh."""
import json, re, sys, time, urllib.request, glob, os
sys.stdout.reconfigure(encoding='utf-8')
S = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36',
      'Accept-Language': 'en-US,en;q=0.9', 'Cookie': 'CONSENT=YES+1; PREF=hl=en&gl=US'}


def lay(url):
    rq = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(rq, timeout=30).read().decode('utf-8', 'replace')


def tim(o, khoa):
    if isinstance(o, dict):
        if khoa in o: yield o[khoa]
        for v in o.values(): yield from tim(v, khoa)
    elif isinstance(o, list):
        for v in o: yield from tim(v, khoa)


def chu(x):
    if isinstance(x, dict): return x.get('content') or x.get('simpleText') or ''.join(r.get('text', '') for r in x.get('runs', []))
    return x or ''


if __name__ == '__main__':
    os.makedirs(os.path.join(S, 'about68'), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(S, 'yt68', '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        out = os.path.join(S, 'about68', f'{d["stt"]:02d}.json')
        if os.path.exists(out) or 'handle' not in d: continue
        kq = {'stt': d['stt'], 'handle': d['handle']}
        try:
            html = lay(f'https://www.youtube.com/{d["handle"]}/about?hl=en&gl=US')
            kq['tiktok_trong_html'] = sorted(set(re.findall(r'tiktok\.com(?:%2F|/)(?:%40|@)?[A-Za-z0-9._-]+', html)))
            goc = re.search(r'var ytInitialData = (\{.*?\});</script>', html, re.S)
            a = next(tim(json.loads(goc.group(1)), 'aboutChannelViewModel'), None) if goc else None
            if a is not None:
                links = []
                for l in a.get('links', []):
                    v = l.get('channelExternalLinkViewModel', {})
                    links.append(f"{chu(v.get('title'))}: {chu(v.get('link'))}")
                kq.update(quoc_gia=a.get('country'), links=links, so_video=a.get('videoCountText'), tong_view=a.get('viewCountText'),
                          ngay_lap=chu(a.get('joinedDateText')), mo_ta=a.get('description', ''))
            else:
                kq['loi'] = 'không thấy aboutChannelViewModel'
        except Exception as e:
            kq['loi'] = f'{type(e).__name__}: {e}'[:200]
        json.dump(kq, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        tt = [x for x in kq.get('links', []) if 'tiktok' in x.lower()] + kq.get('tiktok_trong_html', []) + \
             (['MÔ TẢ có chữ tiktok'] if 'tiktok' in (kq.get('mo_ta') or '').lower() else [])
        print(d['stt'], d['handle'], '|', kq.get('quoc_gia'), '|', kq.get('so_video'), '|', kq.get('tong_view'), '|',
              kq.get('ngay_lap'), '| links', len(kq.get('links', [])), '| TIKTOK:', tt, kq.get('loi', ''), flush=True)
        time.sleep(2)
