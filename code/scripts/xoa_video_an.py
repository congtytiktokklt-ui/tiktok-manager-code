"""XOÁ video bị TikTok ẩn (Only me + Content under review) trong Studio — CHỈ chạy khi người dùng ra lệnh xoá đúng các video đó.
Không thể hoàn tác. An toàn:
  - phải đưa MÃ video (item_id, lấy từ soi_studio.py); script đọc danh sách bài trước, nếu tập video bị ẩn của nick KHÁC tập mã đưa vào -> DỪNG;
  - lọc Studio theo Privacy = 'Only me' (danh sách chỉ còn video bị ẩn) rồi mới bấm '…' -> Delete -> xác nhận 'Delete post?';
  - sau mỗi lần xoá đọc lại API (chờ tới 30 s vì dữ liệu cập nhật chậm), chỉ tiếp khi đúng 1 mã mục tiêu biến mất;
  - bỏ acc đã bán, bỏ nick sát giờ đăng ±20 phút; nick đang mở sẵn thì không chạy (người dùng có thể đang thao tác).
Cách 10/11: đã xoá 6 video của #93, #980, #100 (mỗi nick 2) đúng theo cách này.
Dùng: python -X utf8 scripts/xoa_video_an.py <pid> <mã1,mã2,...>
Xong nhớ ghi data/xoa_tay.json (pid: so, ngay, ghi_chu, ids) để soi_video_an.py không báo nhầm."""
import sys, os, time, json, sqlite3
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import may
import soi_studio
from db_app import ket_noi   # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ev(pid, js): return may.json_tool("browser_eval", {"profile": pid, "script": js}, timeout=30).get("value")


def ds_an(pid):
    v = may.json_tool("browser_eval", {"profile": pid, "script": soi_studio.JS, "awaitPromise": True}, timeout=120)["value"]
    if "bai" not in v: raise SystemExit(f"Không đọc được danh sách bài: {v}")
    return v["tong"], [b["id"] for b in v["bai"] if soi_studio.an(b)]


def loc_only_me(pid):
    may.json_tool("browser_goto", {"profile": pid, "url": "https://www.tiktok.com/tiktokstudio/content", "waitUntil": "domcontentloaded"}, timeout=150)
    time.sleep(12)
    ev(pid, r"""(()=>{const s=[...document.querySelectorAll('span')].find(e=>e.innerText.trim()==='Privacy'&&e.getBoundingClientRect().y<130);if(!s)return 'khong thay';(s.closest('div[class*="edss2sz8"]')||s).click();return 'mo'})()""")
    time.sleep(2)
    # chỉ lấy 'Only me' BÊN TRONG hộp lọc (hộp có nút Apply + Clear) — ô quyền riêng tư của video bị ẩn cũng có chữ 'Only me' (lỗi #170 11/11)
    r = ev(pid, r"""(()=>{const hop=[...document.querySelectorAll('div')].filter(d=>d.offsetParent&&[...d.querySelectorAll('button')].some(b=>b.innerText.trim()==='Apply')&&[...d.querySelectorAll('button')].some(b=>b.innerText.trim()==='Clear')&&/Only me/.test(d.innerText)&&/Friends/.test(d.innerText)&&!/Posts \(Created on\)/.test(d.innerText)).sort((a,b)=>a.innerText.length-b.innerText.length)[0];
if(!hop)return 'khong thay hop loc';const v=[...hop.querySelectorAll('span,label,div')].filter(e=>e.childElementCount==0&&e.innerText&&e.innerText.trim()==='Only me');if(v.length!==1)return 'so Only me trong hop loc='+v.length;
(v[0].closest('label')||v[0]).click();const a=[...hop.querySelectorAll('button')].filter(b=>b.innerText.trim()==='Apply');setTimeout(()=>a[0].click(),500);return 'ok'})()""")
    time.sleep(5)
    return r


def chi_con_only_me(pid, so):
    """Chốt trước khi bấm '…': mọi ô quyền riêng tư đang hiện đều là 'Only me' và có 1..so dòng.
    Bộ lọc của TikTok có lúc hiện THIẾU video (ca #111 11/11: 2 video bị ẩn, lọc chỉ hiện 1) -> vẫn xoá được các dòng đang hiện,
    vì main() đã kiểm MỌI video bất thường của nick = đúng danh sách cần xoá (nên dòng Only me nào cũng là mục tiêu).
    0 dòng -> dừng (video không hiện trong bộ lọc, ca #113)."""
    o = ev(pid, r"""(()=>[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&['Everyone','Only me','Friends'].includes(b.innerText.trim())).map(b=>b.innerText.trim()))()""") or []
    return (1 <= len(o) <= so and all(x == "Only me" for x in o)), o


def da_an_cu(pid):
    """Ma video CU (bai shop dang truoc khi nhan nick) do chinh may AN (status 140) bang an_video_cu.py.
    03/12: cac video nay nam chung bo loc Only me voi video bi go -> truoc day lam chot an toan DUNG ca nick (10 nick ket 141)."""
    f = os.path.join(DA, "data", "an_video_cu", "ket_qua.jsonl")
    if not os.path.exists(f): return set()
    ra = set()
    for d in open(f, encoding="utf-8"):
        try: x = json.loads(d)
        except ValueError: continue
        if x.get("pid") == pid: ra |= set(x.get("an") or [])
    return ra


def xoa_dong_theo_ma(pid, ma):
    """Bam '…' -> Delete -> xac nhan, o DUNG dong co link /video/<ma> (khong bam dong cuoi: bo loc Only me con co video cu da an)."""
    js = r"""(()=>{const a=[...document.querySelectorAll('a[href*="/video/__MA__"]')].filter(e=>e.offsetParent);if(a.length<1)return 'khong thay dong';
const qrr=b=>b.offsetParent&&['Everyone','Only me','Friends'].includes(b.innerText.trim());
let r=a[0];for(let i=0;i<15&&r;i++){r=r.parentElement;if(r&&[...r.querySelectorAll('button')].some(qrr))break;}
if(!r)return 'khong thay dong';const q=[...r.querySelectorAll('button')].filter(qrr);if(q.length!==1||q[0].innerText.trim()!=='Only me')return 'dong la: '+q.map(b=>b.innerText.trim());
const b=[...r.querySelectorAll('button')].filter(x=>x.offsetParent);b[b.length-1].click();return 'ok'})()""".replace("__MA__", ma)
    r1 = ev(pid, js)
    if r1 != "ok": return r1, None, None
    time.sleep(1.5)
    r2 = ev(pid, r"""(()=>{const v=[...document.querySelectorAll('*')].filter(e=>e.childElementCount==0&&e.innerText&&e.innerText.trim()==='Delete'&&e.offsetParent);if(v.length!==1)return 'so Delete='+v.length;(v[0].closest('[role=menuitem],li,button')||v[0]).click();return 'ok'})()""")
    time.sleep(1.5)
    r3 = ev(pid, r"""(()=>{const t=document.body.innerText.includes('Delete post?');const b=[...document.querySelectorAll('button')].filter(x=>x.innerText.trim()==='Delete'&&x.offsetParent);if(!t||b.length!==1)return 'KHONG thay hop xac nhan';b[0].click();return 'ok'})()""")
    return r1, r2, r3


def xoa_dong_cuoi(pid):
    ev(pid, r"""(()=>{const b=[...document.querySelectorAll('button')].filter(x=>x.offsetParent);b[b.length-1].click()})()""")
    time.sleep(1.5)
    r2 = ev(pid, r"""(()=>{const v=[...document.querySelectorAll('*')].filter(e=>e.childElementCount==0&&e.innerText&&e.innerText.trim()==='Delete'&&e.offsetParent);if(v.length!==1)return 'so Delete='+v.length;(v[0].closest('[role=menuitem],li,button')||v[0]).click();return 'ok'})()""")
    time.sleep(1.5)
    r3 = ev(pid, r"""(()=>{const t=document.body.innerText.includes('Delete post?');const b=[...document.querySelectorAll('button')].filter(x=>x.innerText.trim()==='Delete'&&x.offsetParent);if(!t||b.length!==1)return 'KHONG thay hop xac nhan';b[0].click();return 'ok'})()""")
    return r2, r3


def main():
    if len(sys.argv) < 3: print(__doc__); return
    pid, muc = int(sys.argv[1]), set(sys.argv[2].split(","))
    c = ket_noi()
    ban = soi_studio.acc_da_ban(c)   # da_ban.json (nếu có) + folder tên chứa 'BÁN'
    if pid in ban: raise SystemExit("Acc đã bán — không đụng.")
    if pid in soi_studio.acc_beta(c): raise SystemExit("Nick folder BETA — không đụng.")
    s = soi_studio.sat_gio_dang(soi_studio.gio_dang(c, pid))
    if s: raise SystemExit(f"Sát giờ đăng {s} — chạy lại sau.")
    if pid in (may.json_tool("browser_running", {}).get("running") or []): raise SystemExit("Nick đang mở sẵn — người dùng có thể đang thao tác, đóng rồi chạy lại.")
    nord = soi_studio.nord_cua(c)   # tài khoản Nord thật = user proxy (cột nord_account_id sai/trống)
    for _ in range(7):   # luật Nord: không mở khi profile khác CÙNG acc Nord đang mở (đang đăng)
        chay = may.json_tool("browser_running", {}).get("running") or []
        if len(chay) >= 10: raise SystemExit("Đã có 10 profile đang mở — chạy lại sau.")
        ban_nord = [r for r in chay if nord.get(pid) is not None and nord.get(r) == nord.get(pid)]
        if not ban_nord: break
        print(f"  chờ — profile {ban_nord} cùng acc Nord đang mở", flush=True); time.sleep(30)
    else:
        raise SystemExit("Acc Nord bận lâu — chạy lại sau.")
    kq = may.json_tool("browser_open", {"profiles": [pid]}, timeout=240); time.sleep(4)
    if kq.get("failed"): raise SystemExit("LỖI PROXY/MỞ: " + json.dumps(kq, ensure_ascii=False)[:300])
    da_xoa = []
    try:
        may.json_tool("browser_goto", {"profile": pid, "url": "https://www.tiktok.com/tiktokstudio/content", "waitUntil": "domcontentloaded"}, timeout=150)
        time.sleep(10)
        tong, an = ds_an(pid)
        print(f"#{pid} trước: {tong} bài, bị ẩn {an}")
        # mọi video bất thường hiện có phải nằm trong danh sách cần xoá (có thể ÍT hơn: TikTok/người dùng đã tự xoá bớt — ca #111 12/11)
        # 03/12: video NGOAI danh sach chi duoc phep neu la video CU do chinh may an (an_video_cu.py) — khong xoa chung, giu nguyen
        cu = da_an_cu(pid)
        la = set(an) - muc - cu
        if la: raise SystemExit(f"DỪNG: video bị ẩn {sorted(an)} có video NGOÀI danh sách cần xoá {sorted(la)}.")
        while set(an) & muc:
            ma = sorted(set(an) & muc)[0]
            r = loc_only_me(pid); print("  lọc Only me:", r)
            if r != "ok": raise SystemExit(f"DỪNG: không lọc được Only me ({r}) — không bấm gì thêm.")
            dung, o = chi_con_only_me(pid, len(an))
            if not dung: raise SystemExit(f"DỪNG: danh sách đang hiện không chỉ gồm video Only me ({o}) — không bấm gì thêm.")
            kq = xoa_dong_theo_ma(pid, ma); print("  xoá", ma, ":", kq)
            if kq[0] != "ok": raise SystemExit(f"DỪNG: không thấy đúng dòng video {ma} ({kq[0]}) — không bấm gì thêm.")
            for _ in range(6):
                time.sleep(5); t2, an2 = ds_an(pid)
                if len(an2) < len(an): break
            if set(an2) != set(an) - {ma}: raise SystemExit(f"DỪNG: kết quả lạ sau khi xoá: {tong}->{t2}, ẩn {an2}")
            print(f"  đã xoá {ma} -> còn {t2} bài, ẩn {an2}")
            da_xoa.append(ma)
            tong, an = t2, an2
    finally:
        may.json_tool("browser_close", {"profiles": [pid]}, timeout=60)
        if da_xoa:   # ghi sổ xoá tay để soi_video_an.py không báo nhầm
            f = os.path.join(DA, "data", "xoa_tay.json")
            d = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
            cu = d.get(str(pid), {"so": 0, "ids": []})
            d[str(pid)] = {"so": cu.get("so", 0) + len(da_xoa), "ngay": time.strftime("%Y-%m-%d"),
                           "ghi_chu": (cu.get("ghi_chu", "") + " | " if cu.get("ghi_chu") else "") + f"{time.strftime('%d/%m %H:%M')} tự xoá {len(da_xoa)} video Only me + Content under review (status 141)",
                           "ids": cu.get("ids", []) + da_xoa}
            json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"#{pid} XONG, đã xoá {len(da_xoa)}.")


if __name__ == "__main__":
    main()
