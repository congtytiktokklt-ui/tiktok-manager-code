"""AN (Only me) video CU co san tu truoc khi mua nick — nguoi dung yeu cau 01/12 ("nhieu dang video nhu nay an het di").
Video cu = bai ANH/video shop dang truoc khi minh nhan nick (thuong 1 bai ~08-11/11, region GB, "Trung", co bop, 0-20 view).
Tieu chi (doc TRUC TIEP danh sach bai trong TikTok Studio cua chinh nick):
  create_time < MOC cua nick (luot dang dau tien cua tool trong post_history tru 1 gio; chua dang bai nao → 25/11/2026 00:00)
  VA visibility = 1 (Everyone) VA status = 102 (binh thuong). Bai 141/xet duyet KHONG dung (viec cua soi/xoa).
  Nick co > 5 bai cu → BO QUA, bao lai (bat thuong, khong tu lam).
Cach an: trong trang Studio goi POST /tiktokstudio/api/web/item/visibility {"itemId","visibilityType":2} (cach cua app, do 01/12 tren #3:
  statusCode 0, doc lai vis=2). Sau khi an DOC LAI danh sach, xac nhan vis=2. Hoan tac: cung API visibilityType=1.

    py -X utf8 -u scripts/an_video_cu.py            # THU: in danh sach nick se lam
    py -X utf8 -u scripts/an_video_cu.py --that     # lam that (chay lai duoc: bo nick da xong trong ket_qua.jsonl)
    py -X utf8 -u scripts/an_video_cu.py --that --chi 3,5,7

An toan (giong soi_studio.py): bo acc da ban + folder BETA; bo nick +-20 phut quanh gio dang; bo nick dang mo san; moi luc 1 profile
(xoay vong Nord); 407 / Proxy die → DUNG (cho 15 phut); co viec mo profile khac (buoi_sang, nick_moi, chay.py...) → cho.
Ket qua: data/an_video_cu/ket_qua.jsonl (moi dong 1 nick: an[], loi), log in ra man hinh.
"""
import sys, os, json, time, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from mcp import may
import soi_studio as ss
import buoi_sang as bs
from db_app import DB

OUT = os.path.join(DA, "data", "an_video_cu"); os.makedirs(OUT, exist_ok=True)
KQ = os.path.join(OUT, "ket_qua.jsonl")
MOC_MAC_DINH = dt.datetime(2026, 11, 25).timestamp()
TOI_DA_BAI_CU = 5

JS_AN = r"""(async()=>{
const u=performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/creator/manage/item_list/v1/')).pop();
if(!u) return {loi:'chua_co_api'};
const q=new URL(u).searchParams; ['X-Bogus','X-Gnarly','msToken','_signature'].forEach(k=>q.delete(k));
const ra=[];
for(const id of IDS){
  const r=await fetch('/tiktokstudio/api/web/item/visibility?'+q.toString(),{method:'POST',credentials:'include',
    headers:{'content-type':'application/json'},body:JSON.stringify({itemId:id,visibilityType:2})});
  ra.push({id,st:r.status,t:(await r.text()).slice(0,150)});
  await new Promise(x=>setTimeout(x,1500));
}
return {ra}})()"""


def moc_nick(c):
    """pid -> moc (unix): luot dang dau tien cua tool - 1 gio."""
    d = {}
    for p, t in c.execute("select profile_id, min(posted_at) from post_history group by profile_id"):
        if t: d[p] = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp() - 3600
    return d


def ds_nick(c):
    ban, beta = ss.acc_da_ban(c), ss.acc_beta(c)
    ra = []
    for p, su, ck, ta in c.execute("select id, sec_uid, cookie, tiktok_account from profiles where deleted_at is null order by id"):
        if p in ban or p in beta: continue
        if not su or not ck or ck in ("", "[]"): continue
        if not (json.loads(ta or "{}").get("user") or {}).get("uniqueId"): continue
        ra.append(p)
    return ra


def da_xong():
    if not os.path.exists(KQ): return set()
    return {x["pid"] for x in map(json.loads, open(KQ, encoding="utf-8")) if x.get("xong")}


def cho_viec_khac():
    return True   # 01/12: khong cho viec khac nua — tool_profile/dieu_phoi.py xin cho theo acc Nord khi browser_open
    for _ in range(40):   # toi da 40 x 30s = 20 phut
        khac = [x for x in bs.viec_khac_dang_chay() if "an_video_cu" not in x]
        if not khac: return True
        print(f"  chờ việc khác mở profile: {khac[0][:80]}", flush=True); time.sleep(30)
    return False


def lam_nick(pid, moc):
    v = ss.doc_nick(pid, False)
    if "loi" in v: return {"loi": v["loi"]}
    cu = [b for b in v["bai"] if b["t"] < moc and b["vis"] == 1 and b["status"] == 102]
    if not cu: return {"xong": True, "tong": v["tong"], "an": [], "ghi_chu": "không có bài cũ công khai"}
    if len(cu) > TOI_DA_BAI_CU: return {"loi": f"{len(cu)} bài cũ (> {TOI_DA_BAI_CU}) — bất thường, không tự làm", "tong": v["tong"]}
    ids = [b["id"] for b in cu]
    r = may.json_tool("browser_eval", {"profile": pid, "script": JS_AN.replace("IDS", json.dumps(ids)), "awaitPromise": True},
                      timeout=120).get("value") or {}
    time.sleep(6)
    v2 = ss.doc_nick(pid, True)
    vis = {b["id"]: b["vis"] for b in v2.get("bai", [])}
    ok = [i for i in ids if vis.get(i) == 2]
    return {"xong": len(ok) == len(ids), "tong": v["tong"], "an": ok, "chua_an": [i for i in ids if i not in ok],
            "chi_tiet": [{"id": b["id"], "t": b["t"], "pv": b["pv"], "desc": b["desc"][:40]} for b in cu], "api": r.get("ra") or r}


def main():
    that = "--that" in sys.argv
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ds = ds_nick(c)
    if "--chi" in sys.argv: ds = [p for p in ds if p in {int(x) for x in sys.argv[sys.argv.index("--chi") + 1].split(",")}]
    xong = da_xong(); ds = [p for p in ds if p not in xong]
    moc = moc_nick(c)
    print(f"{len(ds)} nick cần xử lý (đã xong trước đó {len(xong)})", flush=True)
    if not that: print("THỬ — thêm --that để làm thật"); return
    nord, ten_acc = ss.nord_cua(c), ss.ten_nord(c)
    lich = ss.lich_theo_nord(c, nord)
    gan_day, hang, lai, tong_an, vong = [], list(ds), [], 0, 1
    while hang or (lai and vong < 8):
        if not hang:   # vong sau cho nick bi hoan (sat gio dang / Nord ban / dang mo)
            vong += 1; print(f"Vòng {vong}: {len(lai)} nick bị hoãn, chờ 5 phút", flush=True); time.sleep(300)
            hang, lai = lai, []
        if not cho_viec_khac(): print("DỪNG: việc khác mở profile chạy quá 20 phút — chạy lại sau.", flush=True); break
        chay = may.json_tool("browser_running", {}).get("running") or []
        if len(chay) >= 10: print("Chờ: đã 10 profile mở", flush=True); time.sleep(60); continue
        pid = ss.chon_nick(hang, nord, gan_day, lich, {nord.get(r) for r in chay})
        acc = ten_acc.get(nord.get(pid), "?")
        if pid in chay: print(f"#{pid}: BỎ (đang mở sẵn)", flush=True); lai.append(pid); continue
        if ss.sat_gio_dang(ss.gio_dang(c, pid)): lai.append(pid); continue
        if any(nord.get(r) == nord.get(pid) for r in chay):
            lai.append(pid); continue   # cung acc Nord dang mo (dang dang bai) → de luot sau
        gan_day.append(nord.get(pid))
        try:
            kq = lam_nick(pid, moc.get(pid, MOC_MAC_DINH))
        except Exception as e:
            kq = {"loi": str(e)[:300]}
        finally:
            try: may.json_tool("browser_close", {"profiles": [pid]}, timeout=60)
            except Exception: pass
        dong = {"pid": pid, "luc": dt.datetime.now().isoformat(timespec="seconds"), "nord": acc, **kq}
        with open(KQ, "a", encoding="utf-8") as f: f.write(json.dumps(dong, ensure_ascii=False) + "\n")
        if "loi" in kq:
            print(f"#{pid}: LỖI {kq['loi'][:150]} | {acc}", flush=True)
            if "Proxy die" in kq["loi"] or "407" in kq["loi"]:
                print("DỪNG: lỗi proxy — chờ 15 phút rồi chạy lại (tự bỏ nick đã xong).", flush=True); break
            continue
        tong_an += len(kq["an"])
        print(f"#{pid}: ẩn {len(kq['an'])}" + (f", CHƯA ẩn được {kq['chua_an']}" if kq.get("chua_an") else "") + f" | {acc}", flush=True)
        time.sleep(3)
    print(f"=== XONG lượt: ẩn {tong_an} video; còn hoãn {len(lai)} nick (chạy lại lệnh để làm tiếp) ===", flush=True)


if __name__ == "__main__":
    main()
