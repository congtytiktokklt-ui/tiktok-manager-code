"""Kiểm trước @ trong bảng đổi hồ sơ đã có người dùng chưa, qua trang công khai tiktok.com/@x (không mở profile, không tốn Nord).
@ đã có người → tìm @ thay thế còn trống, ghi bảng mới. "Không có trang" chưa chắc dùng được (tên cấm/giữ chỗ), nhưng lọc
được phần lớn ca trùng.

    python scripts/kiem_at_trong.py data/doi_ho_so_chay_23-10.tsv                 # kiểm @ của acc chưa OK
    python scripts/kiem_at_trong.py data/doi_ho_so_chay_23-10.tsv --ghi          # + thay @ trùng trong bảng (sao lưu .bak)

Trang trả mã webapp.user-detail.statusCode: 0 = có tài khoản, 10221 = không có. Hay gặp trang chờ WAF ("Please wait...")
→ thử lại với phiên mới. Kết quả nhớ ở data/kiem_at_trong.json (chạy lại không hỏi lại @ đã biết).
"""
import argparse, json, os, random, re, shutil, sqlite3, sys, time
from pathlib import Path
from curl_cffi import requests

DU_AN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DU_AN))
sys.stdout.reconfigure(encoding='utf-8')
from tool_profile.doi_ho_so import doc_bang  # noqa: E402

NHO = DU_AN / 'data' / 'kiem_at_trong.json'
HOP_LE = re.compile(r'^[a-z0-9._]{2,24}$')
sys.path.insert(0, str(DU_AN / 'scripts'))
from cau_hinh import doc as _doc_cau_hinh  # noqa: E402
# Đuôi thử thêm khi @ đã có người dùng: lấy "duoi_at_thay_the" trong data/cau_hinh.json (hỏi người dùng), không có thì dùng số.
DUOI = _doc_cau_hinh().get('duoi_at_thay_the') or ['_1', '_2', '_3', '.1', '.2', '.3']


def hoi(u, lan=8):
    """'co:<uid>' (có tài khoản, kèm uid để biết có phải acc mình) / 'khong' / 'waf' (hết lượt thử)."""
    for i in range(lan):
        try:
            h = requests.Session(impersonate='chrome').get(f'https://www.tiktok.com/@{u}?lang=en', timeout=20).text
        except Exception:
            h = ''
        m = re.search(r'id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', h, re.S)
        if m:
            d = json.loads(m.group(1))['__DEFAULT_SCOPE__'].get('webapp.user-detail', {})
            if d.get('statusCode') == 0:
                return 'co:' + str(((d.get('userInfo') or {}).get('user') or {}).get('id') or '')
            if d.get('statusCode') == 10221:
                return 'khong'
        time.sleep(2 + i + random.random())
    return 'waf'


def da_biet(kq):
    return bool(kq) and (kq == 'khong' or kq.startswith('co:'))


def hop_le(u):
    return HOP_LE.fullmatch(u) and not u.endswith('.') and '..' not in u and not u.startswith('.')


def ung_vien(at):
    goc = re.sub(r'\.(tv|daily|clips|hq|studio|lab|time|club|zone|official|pro|shop)$', '', at)
    phang = goc.replace('.', '').replace('_', '')
    ds = [phang + d for d in DUOI] + [goc + d for d in DUOI if '.' not in goc] + [f'the.{phang}', f'{phang}.us']
    return [u for u in dict.fromkeys(ds) if hop_le(u) and u != at]


def da_xong(tep_kq):
    """(acc OK trong kết quả, @ hiện tại trong DB, uid TikTok trong DB). uid không đổi khi đổi @: trang @ mới "có người"
    mà uid trùng acc mình = acc mình đã đổi @ (lô song song vừa lưu, hoặc lần trước TikTok lưu @ rồi mới từ chối tên/bio,
    23/10 profile 444) → không phải trùng."""
    ok = {j['profile_id'] for j in map(json.loads, tep_kq.read_text(encoding='utf-8').splitlines()) if j['ok']} if tep_kq.exists() else set()
    db = sqlite3.connect(f"file:{__import__('db_app').DB.replace(chr(92), '/')}?mode=ro", uri=True)
    u = {pid: (json.loads(ta or '{}').get('user') or {}) for pid, ta in db.execute('select id, tiktok_account from profiles')}
    db.close()
    return ok, {p: x.get('uniqueId') or '' for p, x in u.items()}, {p: str(x.get('uid') or '') for p, x in u.items()}


def main():
    ts = argparse.ArgumentParser()
    ts.add_argument('tep', type=Path)
    ts.add_argument('--ghi', action='store_true')
    a = ts.parse_args()
    ds = doc_bang(a.tep)
    tep_kq = a.tep.with_suffix('.ket_qua.jsonl')
    ok, at_db, uid_db = da_xong(tep_kq)
    nho = json.loads(NHO.read_text(encoding='utf-8')) if NHO.exists() else {}
    dung = {h.username for h in ds}  # @ đã có trong bảng (kể cả acc OK) → không chọn trùng

    def tra(u):
        if not da_biet(nho.get(u)):
            nho[u] = hoi(u)
            NHO.write_text(json.dumps(nho, ensure_ascii=False, indent=0), encoding='utf-8')
            time.sleep(1 + random.random())
        return nho[u]

    # Đi từ cuối bảng lên: lô đổi hồ sơ đi từ đầu xuống, tránh kiểm đúng acc nó vừa đổi
    can = [h for h in reversed(ds) if h.profile_id not in ok and at_db.get(h.profile_id) != h.username]
    print(f'Kiểm {len(can)} @ (bỏ {len(ds) - len(can)} acc đã đổi xong)', flush=True)
    thay = {}
    for i, h in enumerate(can, 1):
        kq = tra(h.username)
        if kq.startswith('co:') and kq[3:] and kq[3:] == uid_db.get(h.profile_id):
            print(f'{i}/{len(can)} profile {h.profile_id}: @{h.username} đã là của acc này (đổi @ rồi, tên/bio chưa)', flush=True)
        elif kq.startswith('co:'):
            moi = next((u for u in ung_vien(h.username) if u not in dung and tra(u) == 'khong'), None)
            thay[h.profile_id] = (h.username, moi)
            dung.add(moi or '')
            print(f'{i}/{len(can)} profile {h.profile_id}: @{h.username} ĐÃ CÓ NGƯỜI → {("@" + moi) if moi else "chưa tìm được"}', flush=True)
        elif kq == 'waf':
            print(f'{i}/{len(can)} profile {h.profile_id}: @{h.username} chưa kiểm được (WAF)', flush=True)
        elif i % 50 == 0:
            print(f'{i}/{len(can)} ...', flush=True)
    ok, at_db, _ = da_xong(tep_kq)  # đọc lại: acc lô song song vừa đổi xong trong lúc kiểm thì không thay @
    bo = sorted(p for p, (c, _) in thay.items() if p in ok or at_db.get(p) == c)
    for p in bo:
        del thay[p]
    if bo:
        print(f'Bỏ {len(bo)} acc vừa được lô song song đổi xong (@ "có người" là chính acc mình): {bo}')
    print(f'XONG kiểm: {len(thay)} @ trùng, {sum(1 for _, m in thay.values() if m)} đã có @ thay thế', flush=True)
    if a.ghi and thay:
        shutil.copy2(a.tep, a.tep.with_suffix('.tsv.bak'))
        dong = a.tep.read_text(encoding='utf-8').splitlines()
        for k, d in enumerate(dong[1:], 1):
            o = d.split('\t')
            pid = int(o[0])
            if pid in thay and thay[pid][1]:
                o[2] = thay[pid][1]
                dong[k] = '\t'.join(o)
        a.tep.write_text('\n'.join(dong) + '\n', encoding='utf-8')
        print(f'Đã thay @ trong {a.tep} (sao lưu {a.tep.with_suffix(".tsv.bak").name})')
    json.dump({str(p): {'cu': c, 'moi': m} for p, (c, m) in thay.items()},
              open(DU_AN / 'data' / 'at_thay_the.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
