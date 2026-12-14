"""Đổi tên/@/bio hàng loạt với vài luồng song song, chạy chung với lịch đăng (bản nhiều luồng của doi_68.py).

    python scripts/doi_hang_loat.py data/doi_ho_so_chay_23-10.tsv [--luong 3] [--nghi 90] [--gian 30] [--chi 94,96] [--bo 1,2]
                                    [--cho-nord "Acc 2"] [--folder "<tên folder>"]
    python scripts/doi_hang_loat.py data/avatar_lo_1.txt --avatar [--anh <thư mục ảnh>]   # đổi avatar: tệp là danh sách id

- --avatar: tệp là danh sách id profile; ảnh lấy ở <--anh>/<id>.jpg (mặc định Desktopvatar). Chỉ đổi acc còn ảnh mặc định
  (xem lại trên trang trước khi đổi). Mọi luật xếp lịch bên dưới giữ nguyên.

- Mặc định chỉ sửa profile trong folder_chinh của data/cau_hinh.json, --folder "" để bỏ lọc.
- Dừng êm: tạo tệp data/DUNG_doi_hang_loat → không mở profile mới, các luồng làm nốt rồi thoát (xoá tệp trước khi chạy lại).

- Mỗi luồng làm 1 profile một lúc: tổng profile mở = số luồng + bài app đang đăng (luật ≤10).
- Mỗi tài khoản Nord (theo proxy_username) chỉ 1 profile mở một lúc: 23/10 mở lẫn 2–3 profile cùng Acc 2 → Acc 2 bị
  407 (cả bài đăng lẫn profile đang đổi), Acc 3/4 vẫn sống.
- Hai lần mở profile cách nhau ít nhất --gian giây (giãn số lần mở qua Nord).
- Profile có slot đăng trong khoảng -8…+25 phút thì để sau (không mở lúc app đang đăng bài của nó).
- Proxy chết, hoặc post_history có bài lỗi proxy mới → tài khoản Nord đó ngưng mở profile 15 phút (không rõ tài khoản thì
  ngưng hết); 1 profile lỗi proxy 3 lần thì bỏ.
- Profile chưa đăng nhập / không có trong app → ghi lỗi rồi bỏ qua, không dừng cả lô.
- Kết quả: <bảng>.ket_qua.jsonl cạnh file bảng; chạy lại thì bỏ qua profile đã OK.
"""
import argparse, glob, json, os, re, shutil, sqlite3, sys, threading, time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

DU_AN = Path(__file__).resolve().parents[1]
APP = Path(os.environ['APPDATA']) / 'tiktokmanager'
os.chdir(DU_AN)
sys.path.insert(0, str(DU_AN))
sys.stdout.reconfigure(encoding='utf-8')

from doi_ho_so import _kiem_profile, chay_mot  # noqa: E402
from tool_profile.doi_avatar import chay_mot_avatar  # noqa: E402
from tool_profile.doi_ho_so import doc_bang, kiem_tra  # noqa: E402
from tool_profile.mcp_client import CHO_SAU_LOI_PROXY, TOI_DA_CUNG_LUC, MayChu  # noqa: E402

TRUOC, SAU = 8, 25  # phút quanh slot đăng của chính profile (SAU rộng vì "đăng bù" có thể đăng trễ)
LOI_DANG_PROXY = re.compile(r'407|proxy|ECONNRESET|socket hang up|tunnel', re.I)
khoa = threading.Lock()
NHAN_NORD = {}  # proxy_username → nhãn tài khoản Nord trong app (Acc 2…), đọc lúc bắt đầu
TEP_DUNG = DU_AN / 'data' / 'DUNG_doi_hang_loat'  # tạo tệp này để dừng êm (xoá trước khi chạy lại)


def ten_nord(nord):
    return 'mọi tài khoản Nord' if nord is None else NHAN_NORD.get(nord, 'Nord ?')


def in_(chu):
    print(f"{time.strftime('%H:%M:%S')} {chu}", flush=True)


def doc_db():
    """Bản sao profiles.db (+wal/shm) để đọc, không đụng DB app đang ghi."""
    dich = DU_AN / 'data' / 'db_doi_hang_loat'
    dich.mkdir(exist_ok=True)
    for f in glob.glob(str(APP / 'profiles.db*')):
        if f.endswith(('.db', '-wal', '-shm')):
            shutil.copy2(f, dich / Path(f).name)
    return sqlite3.connect(dich / 'profiles.db')


def sat_gio(slots, now):
    phut = now.hour * 60 + now.minute
    for s in slots:
        h, m = map(int, s.split(':'))
        d = (h * 60 + m - phut) % 1440
        if d <= SAU or d >= 1440 - TRUOC:
            return s
    return None


class TrangThai:
    def __init__(self, hang, nord):
        self.hang = hang            # profile chờ làm (HoSo)
        self.nord = nord            # profile_id → tài khoản Nord (proxy_username)
        self.dang = 0               # số luồng đang làm 1 profile
        self.dang_nord = set()      # tài khoản Nord đang có profile mở
        self.slots = {}
        self.nghi_den = {}          # tài khoản Nord → monotonic: trước mốc này không mở profile của tài khoản đó
        self.mo_cuoi = 0.0          # monotonic: lần mở profile gần nhất
        self.lan_proxy = {}
        self.loi_lien = 0
        self.dung = False

    def nghi(self, nord=None):
        """Ngưng mở profile của 1 tài khoản Nord (None = mọi tài khoản) 15 phút. Gọi khi đang giữ khoá."""
        den = time.monotonic() + CHO_SAU_LOI_PROXY
        for n in ([nord] if nord else set(self.nord.values())):
            self.nghi_den[n] = max(self.nghi_den.get(n, 0.0), den)


def lay_viec(st, gian):
    """HoSo kế tiếp, None nếu hết việc, 'cho' nếu phải đợi (Nord đang nghỉ/bận / giãn lần mở / sát giờ đăng)."""
    with khoa:
        if TEP_DUNG.exists() and not st.dung:  # dừng êm: không mở profile mới, làm nốt profile đang dở
            st.dung = True
            in_(f'Thấy {TEP_DUNG.name} → không mở profile mới, chờ các luồng làm nốt rồi dừng')
        if st.dung or (not st.hang and not st.dang):
            return None
        bay_gio = time.monotonic()
        if not st.hang or bay_gio - st.mo_cuoi < gian:
            return 'cho'
        now = datetime.now()
        h = next((h for h in st.hang if st.nord.get(h.profile_id) not in st.dang_nord
                  and bay_gio >= st.nghi_den.get(st.nord.get(h.profile_id), 0.0)
                  and not sat_gio(st.slots.get(h.profile_id, []), now)), None)
        if h is None:
            return 'cho'
        st.hang.remove(h)
        st.dang += 1
        st.dang_nord.add(st.nord.get(h.profile_id))
        st.mo_cuoi = bay_gio
        return h


def ghi(tep_kq, dong):
    with khoa, tep_kq.open('a', encoding='utf-8') as f:
        f.write(json.dumps(dong, ensure_ascii=False) + '\n')


def luong(may, st, thu_muc, tep_kq, a):
    while True:
        h = lay_viec(st, a.gian)
        if h is None:
            return
        if h == 'cho':
            time.sleep(5)
            continue
        t0 = time.time()
        try:
            if a.avatar:
                kq = chay_mot_avatar(may, h.profile_id, a.anh / f'{h.profile_id}.jpg', thu_muc, a.nghi)
            else:
                kq = chay_mot(may, h, thu_muc, False, False, None, a.nghi)
            dong = {'profile_id': kq.profile_id, 'ok': kq.ok, 'chu': kq.chu, 'username': kq.username, 'anh': kq.anh,
                    'proxy_chet': kq.proxy_chet}
            with khoa:
                st.loi_lien = 0
        except Exception as exc:  # lỗi gọi app: ghi lại, đi tiếp; 3 lần liền thì dừng cả lô
            kq = None
            dong = {'profile_id': h.profile_id, 'ok': False, 'chu': f'{type(exc).__name__}: {exc}'}
            with khoa:
                st.loi_lien += 1
                if st.loi_lien >= 3:
                    st.dung = True
        dong.update(giay=round(time.time() - t0), luc=time.strftime('%Y-%m-%d %H:%M:%S'))
        ghi(tep_kq, dong)
        nord = st.nord.get(h.profile_id)
        with khoa:
            st.dang -= 1
            st.dang_nord.discard(nord)
            if kq is not None and kq.proxy_chet:
                st.lan_proxy[h.profile_id] = st.lan_proxy.get(h.profile_id, 0) + 1
                if st.lan_proxy[h.profile_id] < 3:
                    st.hang.append(h)
                st.nghi(nord)
            con = len(st.hang) + st.dang
        in_(f"Profile {h.profile_id}: {'OK' if dong['ok'] else 'LỖI'} · {dong['chu']} ({dong['giay']}s) · còn {con}")
        if kq is not None and kq.proxy_chet:
            in_(f'Proxy chết → {ten_nord(nord)} ngưng mở profile {CHO_SAU_LOI_PROXY // 60} phút')
        if st.loi_lien >= 3:
            in_('3 lỗi ngoài dự kiến liên tiếp → dừng cả lô')


def giam_sat(st, moc, xong):
    """Mỗi phút: đọc lại slot đăng và bài đăng lỗi proxy mới."""
    while not xong.is_set():
        try:
            db = doc_db()
            slots = {pid: json.loads(ts or '[]') for pid, ts in db.execute(
                'select profile_id, time_slots from profile_schedules where enabled=1')}
            loi = [r for r in db.execute(
                "select profile_id, error, posted_at from post_history where result!='success' and posted_at>? order by posted_at",
                (moc,)) if LOI_DANG_PROXY.search(r[1] or '')]
            db.close()
        except (sqlite3.Error, OSError) as exc:
            in_(f'Đọc DB lỗi ({exc}), thử lại sau 1 phút')
            xong.wait(60)
            continue
        with khoa:
            st.slots = slots
        for pid, err, luc in loi:
            nord = st.nord.get(pid)
            in_(f'⚠ Bài đăng lỗi proxy: profile {pid} ({ten_nord(nord)}) lúc {luc}: {err[:120]}')
            with khoa:
                st.nghi(nord)
            in_(f'{ten_nord(nord)} ngưng mở profile {CHO_SAU_LOI_PROXY // 60} phút để Nord nhả kết nối')
        if loi:
            moc = loi[-1][2]
        xong.wait(60)


def main():
    ts = argparse.ArgumentParser()
    ts.add_argument('tep', type=Path)
    ts.add_argument('--luong', type=int, default=3)
    ts.add_argument('--nghi', type=float, default=90, help='giây nghỉ của luồng sau mỗi profile')
    ts.add_argument('--gian', type=float, default=30, help='giây tối thiểu giữa 2 lần mở profile')
    ts.add_argument('--chi', default='')
    ts.add_argument('--bo', default='')
    ts.add_argument('--cho-nord', default='', help='tài khoản Nord vừa bị chặn, chờ 15 phút lúc bắt đầu, vd "Acc 2"')
    ts.add_argument('--folder', default=__import__('cau_hinh').doc()['folder_chinh'], help='chỉ sửa profile trong folder này ("" = mọi folder)')
    ts.add_argument('--avatar', action='store_true', help='đổi avatar; tệp là danh sách id profile')
    ts.add_argument('--anh', type=Path, default=Path.home() / 'Desktop' / 'avatar', help='thư mục ảnh <id>.jpg cho --avatar')
    a = ts.parse_args()
    if not 1 <= a.luong <= TOI_DA_CUNG_LUC - 2:  # chừa 2 chỗ cho bài đăng
        ts.error(f'--luong từ 1 đến {TOI_DA_CUNG_LUC - 2}')
    if a.avatar:
        ds = [SimpleNamespace(profile_id=int(x)) for x in re.findall(r'\d+', a.tep.read_text(encoding='utf-8'))]
        thieu = [h.profile_id for h in ds if not (a.anh / f'{h.profile_id}.jpg').is_file()]
        if thieu:
            in_(f'Bỏ {len(thieu)} profile chưa có ảnh trong {a.anh}: {thieu}')
            ds = [h for h in ds if h.profile_id not in thieu]
    else:
        ds = doc_bang(a.tep)
        loi = kiem_tra(ds)
        if loi:
            in_('Sửa bảng rồi chạy lại: ' + ' | '.join(loi))
            return 1
    if a.chi:
        chi = {int(x) for x in a.chi.split(',')}
        ds = [h for h in ds if h.profile_id in chi]
    if a.bo:
        bo = {int(x) for x in a.bo.split(',')}
        ds = [h for h in ds if h.profile_id not in bo]
    if a.folder:  # chỉ sửa acc trong folder làm việc chính
        db = doc_db()
        trong = {pid for pid, in db.execute(
            'select p.id from profiles p join folders f on f.id = p.folder_id where f.name = ?', (a.folder,))}
        db.close()
        ngoai = sorted(h.profile_id for h in ds if h.profile_id not in trong)
        if ngoai:
            in_(f'Bỏ {len(ngoai)} profile ngoài folder {a.folder}: {ngoai}')
        ds = [h for h in ds if h.profile_id in trong]
    tep_kq = a.tep.with_suffix('.ket_qua.jsonl')
    xong_truoc = set()
    if tep_kq.exists():
        xong_truoc = {j['profile_id'] for j in map(json.loads, tep_kq.read_text(encoding='utf-8').splitlines()) if j['ok']}
    hang = [h for h in ds if h.profile_id not in xong_truoc]
    may = MayChu(APP / 'mcp-endpoint.json')
    for dong in _kiem_profile(may, [h.profile_id for h in hang]):
        pid = int(re.search(r'Profile (\d+)', dong).group(1))
        in_(f'Bỏ qua: {dong}')
        ghi(tep_kq, {'profile_id': pid, 'ok': False, 'chu': dong, 'luc': time.strftime('%Y-%m-%d %H:%M:%S')})
        hang = [h for h in hang if h.profile_id != pid]
    thu_muc = Path('nhat_ky') / datetime.now().strftime('%Y%m%d-%H%M%S')
    viec = 'ĐỔI AVATAR · ' if a.avatar else ''
    in_(f'{viec}Bắt đầu {len(hang)} profile (bỏ qua {len(xong_truoc & {h.profile_id for h in ds})} đã OK) · {a.luong} luồng · '
        f'nghỉ {a.nghi:g}s · giãn mở {a.gian:g}s · nhật ký {DU_AN / thu_muc} · kết quả {tep_kq}')
    db = doc_db()
    NHAN_NORD.update({u: nhan for nhan, u in db.execute('select label, username from nord_accounts')})
    st = TrangThai(hang, dict(db.execute('select id, proxy_username from profiles where deleted_at is null')))
    db.close()
    for nhan in filter(None, (x.strip() for x in a.cho_nord.split(','))):  # tài khoản vừa bị chặn ở lượt trước
        st.nghi(next(u for u, n in NHAN_NORD.items() if n == nhan))
        in_(f'{nhan} chờ {CHO_SAU_LOI_PROXY // 60} phút trước khi mở profile')
    xong = threading.Event()
    moc = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')
    gs = threading.Thread(target=giam_sat, args=(st, moc, xong), daemon=True)
    gs.start()
    time.sleep(3)  # đợi giám sát đọc slot lần đầu
    ds_luong = [threading.Thread(target=luong, args=(may, st, thu_muc, tep_kq, a)) for _ in range(a.luong)]
    for t in ds_luong:
        t.start()
    for t in ds_luong:
        t.join()
    xong.set()
    if not a.avatar:
        kiem_lai_bao_oan(may, ds, tep_kq)
    tat_ca = {}
    for j in map(json.loads, tep_kq.read_text(encoding='utf-8').splitlines() if tep_kq.exists() else []):
        tat_ca[j['profile_id']] = j
    hu = sorted(p for p, j in tat_ca.items() if not j['ok'])
    in_(f"XONG. OK {sum(j['ok'] for j in tat_ca.values())}/{len(tat_ca)}; lỗi {len(hu)}: {hu}")
    return 0


def kiem_lai_bao_oan(may, ds, tep_kq: Path) -> None:
    """14/12: API TikTok tra bio cu toi vai phut sau Save → 13/12 bao 0/40 ca 2 may, hom sau check_user thay da doi dung.
    Cuoi luot (da qua vai phut) hoi lai API cho nick 'TikTok chua nhan'; dung het (tru ten dang khoa) → ghi dong OK moi."""
    from tool_profile.doi_ho_so import _doc_api_ho_so, _giong, ghi_ten_cho
    if not tep_kq.exists():
        return
    cuoi = {}
    for j in map(json.loads, tep_kq.read_text(encoding='utf-8').splitlines()):
        cuoi[j['profile_id']] = j
    theo_id = {h.profile_id: h for h in ds}
    can_kiem = [p for p, j in cuoi.items() if not j['ok'] and 'TikTok chưa nhận' in (j.get('chu') or '') and p in theo_id]
    if not can_kiem:
        return
    in_(f'Hỏi lại TikTok {len(can_kiem)} nick báo "chưa nhận" (API hay trả bản cũ vài phút)...')
    sua = 0
    for p in can_kiem:
        h, api = theo_id[p], _doc_api_ho_so(may, p)
        if not api.get('username'):
            continue
        h = SimpleNamespace(ten=h.ten, bio=h.bio, username=cuoi[p].get('username') or h.username)  # @ bien the (.daily…)
        sai = [t for t in ('username', 'ten', 'bio') if not _giong(api.get(t), getattr(h, t))]
        if sai and sai != ['ten']:
            continue
        if sai == ['ten']:  # @/bio da dung, ten khoa 7 ngay
            ghi_ten_cho(p, h)
        ghi(tep_kq, {'profile_id': p, 'ok': True, 'username': api['username'], 'luc': time.strftime('%Y-%m-%d %H:%M:%S'),
                     'chu': 'Hỏi lại API: đã đổi đúng' + (' (tên khoá 7 ngày, đổi sau)' if sai else '') + '.'})
        sua += 1
    in_(f'Hỏi lại xong: {sua}/{len(can_kiem)} thật ra đã đổi đúng.')


if __name__ == '__main__':
    raise SystemExit(main())
