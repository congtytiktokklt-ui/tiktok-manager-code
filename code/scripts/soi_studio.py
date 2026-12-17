"""BƯỚC B — Soi tab Posts của TikTok Studio để biết CHÍNH XÁC video nào bị TikTok ẩn / xét duyệt (Only me, Content under review…).
KHÔNG dùng check_account của Tiktok Manager: mở Chrome của chính nick -> vào tiktokstudio/content -> tự gọi API danh sách bài
(/tiktok/creator/manage/item_list/v1/, POST, đã ký sẵn bởi trang) -> lưu -> đóng. Chỉ ĐỌC, không bấm/sửa/xoá gì.
Dò ra 10/11 trên #100: mỗi bài có visibility (1 = Everyone, 2 = Only me), status (102 = bình thường), in_review.
  #100: 60 bài, đúng 2 bài vis=2 status=141 (330K + 100K view) = đúng số hụt 2 của soi_video_an.py.
An toàn: bỏ acc đã bán (data/da_ban.json nếu có + folder tên chứa 'BÁN'); bỏ nick trong ±20 phút quanh giờ đăng; mỗi lần 1 nick; nick ĐANG MỞ sẵn
(người dùng đang dùng) thì đọc nhưng KHÔNG đóng; lỗi Proxy die/407 -> DỪNG hẳn (luật chờ 15 phút).
LUẬT XOAY VÒNG NORD (người dùng duyệt 12/11) — thứ tự mở KHÔNG theo đúng danh sách mà chọn từng nick (chon_nick):
  - không mở 2 nick liền nhau cùng tài khoản Nord; xoay vòng đều 4 acc (acc không có trong 3 nick vừa mở được chọn trước);
  - ưu tiên acc không có profile đang mở; khi phân vân (cuối lô còn ít acc) chọn acc ít slot đăng bài trong [-8, +3] phút, rồi acc lâu chưa dùng;
  - trong cùng 1 acc vẫn giữ thứ tự danh sách (nick hụt / nhiều follower trước).
  Căn cứ lần 1 (1.125 lượt mở, 37 lỗi Proxy die): nick trước CÙNG Nord lỗi 5,7% vs KHÁC Nord 2,7%; 0/1/2 lượt cùng Nord trong 3 lượt
  trước = 1,8% / 3,1% / 9,1%; lúc profile cùng Nord đang đăng bài lỗi 3,8%, không ai đăng 0/196.
  Tài khoản Nord THẬT = proxy_username (cột nord_account_id của app sai/trống: 701 profile None, số còn lại 4/6 cũ) — dùng nord_cua().
Dùng: python -X utf8 scripts/soi_studio.py 100,980,93
      python -X utf8 scripts/soi_studio.py --tu-file data/sheet_tt_us/video_an_quet_1011.tsv   (lấy mọi nick ĐỎ + VÀNG)
Ra:   data/vi_pham_studio/studio_<ngày>.jsonl (mỗi dòng 1 nick, có danh sách bài bị ẩn) + bảng in ra màn hình."""
import sys, os, json, time, sqlite3, collections, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import may

OUT = os.path.join(DA, "data", "vi_pham_studio"); os.makedirs(OUT, exist_ok=True)
from db_app import DB   # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)
QUYEN = {1: "Everyone", 2: "Only me"}
JS = r"""(async()=>{
const u=performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/creator/manage/item_list/v1/')).pop();
if(!u) return {loi:'chua_co_api'};
const all=[];let cursor=0,trang=0;
while(trang<20){trang++;
  const r=await fetch(u,{method:'POST',credentials:'include',headers:{'content-type':'application/json'},
    body:JSON.stringify({cursor,size:50,query:{sort_orders:[{field_name:'create_time',order:2}],conditions:[]}})});
  const j=await r.json();
  if(!j.item_list){ if(cursor>0 && j.status_code===0) break;   // trang sau rỗng = hết danh sách (#96: 50 bài trang 1, trang 2 rỗng)
    return {loi:'api_tra_ve_la',st:r.status,head:JSON.stringify(j).slice(0,300)}; }
  j.item_list.forEach(x=>all.push({id:x.item_id,t:+x.create_time,desc:(x.desc||'').slice(0,80),pv:+x.play_count,like:+x.like_count,
    in_review:x.in_review,status:x.status,vis:x.visibility}));
  if(!j.has_more) break; cursor=j.cursor}
return {tong:all.length,bai:all}})()"""


def acc_da_ban(c):
    """Acc đã bán: data/da_ban.json (nếu có) + mọi folder có tên chứa 'BÁN' (theo TÊN folder)."""
    ban = set()
    f = os.path.join(DA, "data", "da_ban.json")
    if os.path.exists(f): ban = {int(k) for k in json.load(open(f, encoding="utf-8"))}
    fb = [i for i, n in c.execute("select id, name from folders") if "BÁN" in (n or "").upper()]
    if fb: ban |= {r[0] for r in c.execute(f"select id from profiles where folder_id in ({','.join(map(str, fb))})")}
    return ban


def acc_beta(c):
    """Nick ở folder tên chứa 'BETA': KHÔNG soi/xoá."""
    fb = [i for i, n in c.execute("select id, name from folders") if "BETA" in (n or "").upper()]
    return {r[0] for r in c.execute(f"select id from profiles where folder_id in ({','.join(map(str, fb))})")} if fb else set()


def gio_dang(c, pid):
    r = c.execute("select time_slots, enabled from profile_schedules where profile_id = ?", (pid,)).fetchone()
    return json.loads(r[0] or "[]") if r and r[1] else []


def sat_gio_dang(slots, phut=20):
    bay = dt.datetime.now()
    for s in slots:
        h, m = map(int, s.split(":"))
        moc = bay.replace(hour=h, minute=m, second=0, microsecond=0)
        for d in (-1, 0, 1):
            if abs((bay - (moc + dt.timedelta(days=d))).total_seconds()) <= phut * 60: return s
    return None


def nord_cua(c):
    """pid -> tài khoản Nord THẬT (user proxy). KHÔNG dùng cột nord_account_id (proxy_set của app không cập nhật nó)."""
    return dict(c.execute("select id, proxy_username from profiles"))


def ten_nord(c):
    """user proxy -> nhãn 'Acc 2'… để in log."""
    return {u: l for l, u in c.execute("select label, username from nord_accounts")}


def lich_theo_nord(c, nord):
    """tài khoản Nord -> phút-trong-ngày của mọi slot đăng (lịch đang bật) của các profile dùng acc đó."""
    d = collections.defaultdict(list)
    for p, ts, bat in c.execute("select profile_id, time_slots, enabled from profile_schedules"):
        if not bat or nord.get(p) is None: continue
        for s in json.loads(ts or "[]"):
            h, m = map(int, s.split(":")); d[nord[p]].append(h * 60 + m)
    return d


def so_slot_gan(phut, truoc=8, sau=3):
    """Số slot đăng trong [bây giờ - truoc, bây giờ + sau] phút (đăng bài mất vài phút sau giờ slot -> lùi 8 phút)."""
    bay = dt.datetime.now(); x = bay.hour * 60 + bay.minute
    return sum(1 for m in phut if -truoc <= (m - x + 720) % 1440 - 720 <= sau)


def chon_nick(hang, nord, gan_day, lich, nord_dang_mo):
    """Lấy (pop) nick kế tiếp theo LUẬT XOAY VÒNG NORD (xem docstring đầu file).
    hang: danh sách còn lại theo thứ tự ưu tiên; gan_day: acc Nord của các nick vừa mở (mới nhất ở cuối);
    nord_dang_mo: tập acc Nord đang có profile mở."""
    dau = {}
    for i, p in enumerate(hang): dau.setdefault(nord.get(p), i)   # nick đầu hàng của từng acc
    ung = [a for a in dau if not gan_day or a != gan_day[-1]] or list(dau)   # KHÔNG 2 nick liền cùng acc (trừ khi chỉ còn 1 acc)
    lan_cuoi = {a: i for i, a in enumerate(gan_day)}
    # thứ tự ưu tiên: acc không có profile đang mở > ít lần xuất hiện trong 3 nick vừa mở (4 acc -> xoay vòng đều)
    #                 > ít slot đăng quanh giờ này > lâu chưa dùng > nick đứng trước trong danh sách
    # (bản đầu xếp 'ít slot' trước 'xoay vòng' -> giả lập bỏ đói acc nhiều slot, cuối lô dồn nick 1 acc liền nhau -> đã đổi)
    a = min(ung, key=lambda a: (a in nord_dang_mo, gan_day[-3:].count(a), so_slot_gan(lich.get(a, [])), lan_cuoi.get(a, -1), dau[a]))
    return hang.pop(dau[a])


def an(b):   # bài bị ẩn / bất thường
    return b["vis"] != 1 or b["status"] != 102 or b["in_review"]


def doc_trang(pid):
    # Page.goto co the qua 30 giay trong khi trang van dang tai.
    # Chi doi them neu con tren dung Studio. Khong tu dang nhap hay xu ly xac minh.
    url = "https://www.tiktok.com/tiktokstudio/content"
    js = """(()=>{const t=document.body?.innerText||'';
    if(/captcha|security check|verify to continue|xác minh để tiếp tục/i.test(t))return 'xac_minh';
    if(location.pathname.includes('/login')||/log in to tiktok|đăng nhập vào tiktok/i.test(t))return 'dang_nhap';
    return location.origin==='https://www.tiktok.com' && location.pathname.startsWith('/tiktokstudio/')?'studio':'khac'})()"""
    for _ in range(2):
        try:
            may.json_tool("browser_goto", {"profile": pid, "url": url, "waitUntil": "domcontentloaded"}, timeout=150)
        except Exception as e:
            chu = str(e).lower()
            if "timeout" not in chu or "407" in chu or "proxy die" in chu:
                raise
        for i in range(12):
            time.sleep(3)
            if i in (0, 5, 11):
                tt = may.json_tool("browser_eval", {"profile": pid, "script": js}, timeout=30).get("value")
                if tt == "dang_nhap":
                    return {"loi": "Studio yêu cầu đăng nhập"}
                if tt == "xac_minh":
                    return {"loi": "Studio yêu cầu xác minh"}
            if tt != "studio":
                continue
            v = may.json_tool("browser_eval", {"profile": pid, "script": JS, "awaitPromise": True}, timeout=120).get("value")
            if isinstance(v, dict) and v.get("loi") != "chua_co_api":
                return v
        if tt != "studio":
            return {"loi": "Không tới được trang nội dung Studio"}
    return {"loi": "Studio không trả danh sách bài sau hai lần tải"}


def doc_nick(pid, mo_san):
    if not mo_san:
        kq = may.json_tool("browser_open", {"profiles": [pid]}, timeout=240)
        if kq.get("failed"): return {"loi": "không mở được: " + json.dumps(kq, ensure_ascii=False)[:300]}
        time.sleep(4)
    return doc_trang(pid)


def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    # --tiep [mốc]: chạy tiếp — bỏ nick đã đọc OK (trong tệp kết quả hôm nay + hôm qua, từ mốc giờ nếu có, vd 2026-11-11T14:58)
    tiep, moc = "--tiep" in a, ""
    if tiep:
        i = a.index("--tiep")
        if i + 1 < len(a) and a[i + 1][:2] == "20": moc = a.pop(i + 1)
        a.pop(i)
    het_luc = None   # --het-luc <giờ ISO>: tới giờ này thì dừng (để script điều phối xoá video bị gõ rồi chạy tiếp)
    if "--het-luc" in a:
        i = a.index("--het-luc"); het_luc = dt.datetime.fromisoformat(a.pop(i + 1)); a.pop(i)
    if a[0] == "--tu-file":
        ds = [int(l.split("\t")[1]) for l in open(a[1], encoding="utf-8-sig") if l[:2] in ("ĐỎ", "VÀ")]
    else:
        ds = [int(x) for x in a[0].split(",") if x.strip()]
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban, beta = acc_da_ban(c), acc_beta(c)
    uid = {p: (json.loads(t or "{}").get("user") or {}).get("uniqueId") for p, t in c.execute("select id, tiktok_account from profiles")}
    nord = nord_cua(c)   # tài khoản Nord thật (user proxy)
    ten_acc, lich = ten_nord(c), lich_theo_nord(c, nord)
    gan_day = []         # acc Nord của các nick vừa MỞ (cho luật xoay vòng)
    hoan = set()
    ra = os.path.join(OUT, f"studio_{dt.datetime.now():%Y-%m-%d}.jsonl")
    if tiep:
        xong = set()
        for d in (0, 1):   # lượt dài có thể qua nửa đêm -> đọc cả tệp hôm qua
            f = os.path.join(OUT, f"studio_{dt.datetime.now() - dt.timedelta(days=d):%Y-%m-%d}.jsonl")
            if os.path.exists(f):
                for l in open(f, encoding="utf-8"):
                    x = json.loads(l)
                    if "bai" in x and x["luc"] >= moc: xong.add(x["pid"])
        print(f"--tiep {moc or ''}: bỏ {len([p for p in ds if p in xong])} nick đã đọc OK", flush=True)
        ds = [p for p in ds if p not in xong]
    print(f"Soi Studio {len(ds)} nick -> {ra}", flush=True)
    tong_an = []
    hang = list(ds)
    while hang:
        if het_luc and dt.datetime.now() >= het_luc:
            print(f"DỪNG: hết chu kỳ ({het_luc:%H:%M}) — điều phối sẽ xoá rồi chạy tiếp.", flush=True); break
        chay = may.json_tool("browser_running", {}).get("running") or []
        pid = chon_nick(hang, nord, gan_day, lich, {nord.get(r) for r in chay})
        acc = ten_acc.get(nord.get(pid), "?")
        if pid in ban: print(f"#{pid}: BỎ (đã bán)", flush=True); continue
        if pid in beta: print(f"#{pid}: BỎ (folder BETA)", flush=True); continue
        s = sat_gio_dang(gio_dang(c, pid))
        if s: print(f"#{pid}: BỎ (sát giờ đăng {s}, chạy lại sau)", flush=True); continue
        mo_san = pid in chay
        if not mo_san and len(chay) >= 10:
            print("DỪNG: đã có 10 profile đang mở (luật tối đa 10).", flush=True); break
        # Luật Nord: mỗi acc Nord chỉ nên 1 profile mở một lúc -> chờ (tối đa 3 phút) nếu profile khác CÙNG acc Nord đang mở (đang đăng bài)
        if not mo_san and nord.get(pid) is not None:
            for _ in range(7):
                ban_nord = [r for r in (may.json_tool("browser_running", {}).get("running") or []) if r != pid and nord.get(r) == nord.get(pid)]
                if not ban_nord: break
                print(f"#{pid}: chờ — profile {ban_nord} cùng acc Nord {acc} đang mở", flush=True); time.sleep(30)
            else:
                if pid not in hoan: hoan.add(pid); hang.append(pid); print(f"#{pid}: HOÃN xuống cuối hàng", flush=True)
                else: print(f"#{pid}: BỎ (acc Nord bận lâu, chạy lại sau)", flush=True)
                continue
        gan_day.append(nord.get(pid))
        try:
            v = doc_nick(pid, mo_san)
        except Exception as e:
            v = {"loi": str(e)[:300]}
        finally:
            if not mo_san:
                try: may.json_tool("browser_close", {"profiles": [pid]}, timeout=60)
                except Exception: pass
        dong = {"pid": pid, "uid": uid.get(pid), "luc": dt.datetime.now().isoformat(timespec="seconds"), "mo_san": mo_san, "nord": acc, **v}
        if "bai" in v: dong["an"] = [b for b in v["bai"] if an(b)]
        with open(ra, "a", encoding="utf-8") as f: f.write(json.dumps(dong, ensure_ascii=False) + "\n")
        if "loi" in v:
            print(f"#{pid} @{uid.get(pid)}: LỖI {v['loi'][:150]} | {acc}", flush=True)
            if "Proxy die" in v["loi"] or "407" in v["loi"]:
                print("DỪNG: lỗi proxy — chờ đủ 15 phút rồi chạy lại.", flush=True); break
            continue
        print(f"#{pid} @{uid.get(pid)}: {v['tong']} bài, {len(dong['an'])} bị ẩn/bất thường" + (" (đang mở sẵn, không đóng)" if mo_san else "") + f" | {acc}", flush=True)
        for b in dong["an"]:
            tong_an.append((pid, b))
            print(f"    {dt.datetime.fromtimestamp(b['t']):%d/%m %H:%M}  {QUYEN.get(b['vis'], 'vis=' + str(b['vis']))}"
                  f"  status={b['status']}{'  ĐANG XÉT DUYỆT' if b['in_review'] else ''}  {b['pv']:,} view  {b['desc'][:50]}"
                  f"  https://www.tiktok.com/@{uid.get(pid)}/video/{b['id']}", flush=True)
        time.sleep(5)
    print(f"=== XONG: {len(tong_an)} bài bị ẩn/bất thường ===", flush=True)


if __name__ == "__main__":
    main()
