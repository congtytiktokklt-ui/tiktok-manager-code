"""Đọc bio + follower/tim/số video công khai TikTok (app KHÔNG lưu bio). Đọc thẳng từ máy bị TikTok chặn ("Please wait…", cần JS),
nên chạy fetch trong Chrome của 1 profile KHÔNG gắn acc TikTok — không đụng nick thật.
Số profile đọc ghi trong data/sheet_tt_us/profile_doc.txt (mỗi máy tự ghi số của mình; script từ chối profile đang gắn acc / đã bán).
Chạy tiếp được (bỏ pid đã có trong tệp kết quả). 3 lỗi liền thì dừng. ~2,7 s/nick.
Dùng (hoặc chạy cả lượt bằng scripts/quet_hang_ngay.py):
      python -X utf8 scripts/doc_bio.py --mo                                   # mở Chrome profile đọc + vào tiktok.com
      python -X utf8 scripts/doc_bio.py <tệp json [{pid, uid}]> <tệp kết quả jsonl>
      python -X utf8 scripts/doc_bio.py --dong                                 # đóng Chrome profile đọc + in danh sách còn mở
      (tạo tệp vào: scripts/lap_ds_quet_follower.py hoặc python -X utf8 scripts/dem_ho_so.py --ghi-ds-bio <tệp>)"""
import sys, os, json, time, sqlite3, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import may
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from db_app import DB   # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)
F_DOC = os.path.join(DA, "data", "sheet_tt_us", "profile_doc.txt")
JS = r"""(async () => {
  const r = await fetch('/@%s?lang=en', {credentials: 'include'});
  const h = await r.text();
  const m = h.match(/<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>([\s\S]*?)<\/script>/);
  if (!m) return {st: r.status, len: h.length, waf: h.includes('_wafchallengeid')};
  const d = JSON.parse(m[1]).__DEFAULT_SCOPE__['webapp.user-detail'] || {};
  const u = (d.userInfo || {}).user || {};
  const t = (d.userInfo || {}).stats || {};
  return {st: r.status, code: d.statusCode, uid: u.uniqueId, nick: u.nickname, sig: u.signature,
          fl: t.followerCount, tim: t.heartCount, vid: t.videoCount, luc: new Date().toISOString()};
})()"""


def _db():
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def _pid_da_ban():
    """CHẶN CỨNG nick ĐÃ BÁN: pid trong data/da_ban.json + mọi folder có tên chứa 'BÁN'.
    Theo TÊN folder, không theo số, vì mỗi máy đánh số folder khác nhau (cùng cách với lap_ds_soi_vi_pham.py)."""
    ban = set()
    try: ban |= {int(k) for k in json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8"))}
    except OSError: pass
    try:
        c = _db()
        f_ban = {i for i, n in c.execute("select id, name from folders") if "BÁN" in unicodedata.normalize("NFC", n or "").upper()}
        ban |= {p for p, f in c.execute("select id, folder_id from profiles") if f in f_ban}
    except sqlite3.Error: pass
    return ban


def profile_doc():
    """Số profile dùng để đọc, lấy từ data/sheet_tt_us/profile_doc.txt. Từ chối nếu profile đó gắn acc TikTok / đã xoá / đã bán."""
    if not os.path.exists(F_DOC):
        sys.exit(f"THIẾU {F_DOC}\n-> ghi vào đó số của 1 profile KHÔNG gắn acc TikTok rồi chạy lại.")
    doc = int(open(F_DOC, encoding="utf-8").read().strip())
    r = _db().execute("select tiktok_account, deleted_at from profiles where id = ?", (doc,)).fetchone()
    if not r or r[1]: sys.exit(f"DỪNG: profile {doc} (trong {F_DOC}) không có hoặc đã xoá.")
    try: u = (json.loads(r[0] or "{}").get("user") or {}).get("uniqueId") or ""
    except ValueError: u = "?"
    if u: sys.exit(f"DỪNG: profile {doc} đang gắn acc TikTok @{u} -> KHÔNG được dùng để quét (sẽ đụng nick thật). Sửa {F_DOC}.")
    if doc in _pid_da_ban(): sys.exit(f"DỪNG: profile {doc} là acc ĐÃ BÁN. Sửa {F_DOC}.")
    return doc


def mo_trinh_duyet(doc):
    print(may.json_tool("browser_open", {"profiles": [doc]}, timeout=180)); time.sleep(4)
    print(may.json_tool("browser_goto", {"profile": doc, "url": "https://www.tiktok.com/@tiktok", "waitUntil": "domcontentloaded"}, timeout=120))
    time.sleep(5)


MA_TAM = (None, 0, 100004)   # khong co uid ma ma nay = loi thoang qua (28/12: 100004 o nick van dang bai deu), khong phai nick chet
CHO_THU_LAI = (10, 30)       # giay cho truoc lan thu lai 1, 2


def _doc_duoc(v):
    """Co so that, hoac ma loi chac chan (nick khong co / bi khoa)."""
    return isinstance(v, dict) and bool(v.get("uid") or v.get("code") not in MA_TAM)


def _qua_gio(exc):
    return "timeout" in str(exc).lower() or "không trả lời sau" in str(exc)


def _doc_1(doc, uid):
    """Doc 1 nick. 28/12: qua gio / ma loi tam → thu lai 2 lan (truoc do 1 lan qua gio lam gay ca luot). Van qua gio → None."""
    v = None
    for cho in (*CHO_THU_LAI, None):
        try:
            kq = may.json_tool("browser_eval", {"profile": doc, "script": JS % uid, "awaitPromise": True}, timeout=60)
            v = kq.get("value", kq) if isinstance(kq, dict) else kq
            if _doc_duoc(v): return v
        except Exception as exc:
            if not _qua_gio(exc): raise
        if cho: print("  thử lại", uid, "sau", cho, "giây"); time.sleep(cho)
    return v


def quet(tep_ds, ra, doc):
    ds = json.load(open(tep_ds, encoding="utf-8"))
    ban = _pid_da_ban()
    if any(x["pid"] in ban for x in ds):
        print("BỎ QUA nick đã bán:", sorted(x["pid"] for x in ds if x["pid"] in ban))
        ds = [x for x in ds if x["pid"] not in ban]
    # chi bo qua nick da doc duoc that; dong loi tam thi doc lai (dong sau thay dong truoc)
    xong = {x["pid"] for x in map(json.loads, open(ra, encoding="utf-8")) if _doc_duoc(x)} if os.path.exists(ra) else set()
    loi_lien = mo_lai = 0
    with open(ra, "a", encoding="utf-8") as f:
        for x in ds:
            if x["pid"] in xong: continue
            try:
                v = _doc_1(doc, x["uid"])
            except Exception as exc:   # Chrome bị đóng giữa chừng → mở lại (tối đa 3 lần) rồi đọc lại nick này
                if "CHƯA mở" not in str(exc) or mo_lai >= 3: raise
                mo_lai += 1; print("Chrome", doc, "bị đóng → mở lại lần", mo_lai)
                mo_trinh_duyet(doc)
                v = _doc_1(doc, x["uid"])
            if v is not None: f.write(json.dumps({"pid": x["pid"], "uid_db": x["uid"], **(v if isinstance(v, dict) else {"loi": str(v)[:200]})}, ensure_ascii=False) + "\n"); f.flush()
            ok = _doc_duoc(v)   # v None = quá giờ cả 3 lần: không ghi, lượt sau đọc lại
            loi_lien = 0 if ok else loi_lien + 1
            print(x["pid"], x["uid"], "→", (repr((v.get("sig") or "")[:50]) if ok else v))
            if loi_lien >= 3:
                print("DỪNG: 3 lỗi liền (TikTok chặn?)"); break
            time.sleep(2)


if __name__ == "__main__":
    DOC = profile_doc()
    if sys.argv[1:] == ["--mo"]:
        print("Mở Chrome profile đọc", DOC); mo_trinh_duyet(DOC)
    elif sys.argv[1:] == ["--dong"]:
        print(may.json_tool("browser_close", {"profiles": [DOC]}, timeout=60)); time.sleep(2)
        print("Profile còn mở:", may.json_tool("browser_running", {}, timeout=60))
    elif len(sys.argv) == 3:
        print("Đọc bằng Chrome profile", DOC); quet(sys.argv[1], sys.argv[2], DOC)
    else:
        sys.exit(__doc__)
