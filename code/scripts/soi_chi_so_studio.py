"""SOI CHI SO GIU CHAN TRONG TIKTOK STUDIO (05/12) — so chi co trong Studio, app khong co lenh API (check_user/check_post khong tra).
CHI DOC: mo Chrome cua nick -> vao tiktokstudio/analytics/<awemeId> -> trang tu goi API /aweme/v2/data/insight/ (khong ky them)
-> goi lai API do bang awemeId cua cac video can soi -> luu -> dong. Khong bam/sua/xoa gi.

Lay duoc (1 lan goi / video, < 1 giay sau khi trang da tai):
  xem_tb_giay (thoi gian xem trung binh), xem_het (% xem het, 0..1), tong_gio_xem, view_studio, follow_moi,
  nguon view: fy / ho_so / tim_kiem / theo_doi / tin_nhan / am_thanh / khac (0..1),
  giu_chan (% con xem o tung giay: 0s, 1s, 2s...), giu_1s / giu_3s / giu_50pt (con xem o giua video),
  tu_khoa (tu khoa tim kiem dan toi video), vv_48h_gio (view tung gio 48h dau), vv_7ngay (view tung ngay).

Chon video (mac dinh): trong data/kho_video/kho_video.jsonl, video da qua 48h va chua qua 7 ngay (Studio "realtime"),
  con cong khai, khong acc ban / BETA, view >= 10 (0 view thi Studio khong co so giu chan):
  3 cao + 3 thap + 4 gan trung vi theo view 48h, moi nick 1 mau. Lay them bai cung nick trong cua so 48h–7 ngay.
An toan: giong soi_studio.py — bo nick +-20 phut quanh gio dang, toi da 10 profile mo, 407/Proxy die -> DUNG (cho 15 phut),
  bo qua nick dang mo san, xoay vong Nord (chon_nick).

    py -X utf8 scripts/soi_chi_so_studio.py                 # THU. Them --that de mo nick
    py -X utf8 scripts/soi_chi_so_studio.py --so 2 --thu    # chi xem quy mo
    py -X utf8 scripts/soi_chi_so_studio.py --aweme 771...,772...   # dung cac video nay
    py -X utf8 scripts/soi_chi_so_studio.py --chi-chon      # khong lay them video khac cua nick
    py -X utf8 -u scripts/soi_chi_so_studio.py --bung-no 30 --that   # 10:30 hang ngay
        (data/nghien_cuu/bung_no_moi_nhat.json, uu tien nick no), BO video da doc o studio_*.jsonl truoc → so tich luy dan
Ra: data/kho_video/studio_<ddmm>.jsonl (1 dong / video, theo awemeId) — kho_video.py tu ghep cot st_*.
"""
import sys, os, json, time, datetime as dt
if __name__ == "__main__" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import may
import hieu_qua_kenh as hq
from soi_studio import acc_da_ban, acc_beta, gio_dang, sat_gio_dang, nord_cua, ten_nord, lich_theo_nord, chon_nick

KHO = os.path.join(DA, "data", "kho_video")
NGUON = {"For You": "fy", "Personal Profile": "ho_so", "Search": "tim_kiem", "Follow": "theo_doi",
         "Direct Message": "tin_nhan", "Sound": "am_thanh", "Others": "khac"}
# goi lai URL insight trang vua dung (da co device_id, cookie), doi awemeId
JS = r"""(async(ds)=>{
const u0=performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/aweme/v2/data/insight/')&&n.includes('video_finish_rate')).pop();
if(!u0) return {loi:'chua_co_api'};
const ra={};
for(const aw of ds){
  try{
    const u=new URL(u0);
    u.searchParams.set('type_requests',JSON.stringify(JSON.parse(u.searchParams.get('type_requests')).map(x=>({...x,aweme_id:aw}))));
    const j=await (await fetch(u.toString(),{credentials:'include'})).json();
    if(j.status_code!==0){ra[aw]={loi:'status_code '+j.status_code+' '+(j.status_msg||'')};continue}
    const g=k=>((j[k]||{}).value||{}).value;
    ra[aw]={per:g('video_per_duration_realtime'),fin:g('video_finish_rate_realtime'),tong:g('video_total_duration_realtime'),
      vv:g('realtime_total_video_views'),fl:g('realtime_new_followers'),
      sau7:!!(j.video_finish_rate_realtime||{}).is_after_7d,
      nguon:(g('video_traffic_source_percent_realtime')||[]).map(x=>[x.key,x.value]),
      giu:((((j.video_retention_rate_realtime||{}).value)||{}).list||[]).map(x=>[+x.timestamp/1000,x.value]),
      tk:(((j.item_search_terms||{}).value)||[]).map(x=>[x.key,x.value]),
      h48:(j.video_vv_history_48_hours||[]).map(x=>x.status===0?x.value:null),
      d7:(j.video_vv_history_7d||[]).map(x=>x.status===0?x.value:null)};
  }catch(e){ra[aw]={loi:String(e).slice(0,200)}}
}
return ra})(DS)"""


def doc_kho():
    f = os.path.join(KHO, "kho_video.jsonl")
    theo_ma = {}
    with open(f, encoding="utf-8") as fp:
        for dong in fp:
            if not dong.strip():
                continue
            x = json.loads(dong)
            theo_ma[x["aweme"]] = x
    return list(theo_ma.values())


def da_doc():
    """14/12: awemeId da doc OK (khong doc lai, de mau tich luy)."""
    ra = set()
    for f in os.listdir(KHO):
        if f.startswith("studio_") and f.endswith(".jsonl"):
            for l in open(os.path.join(KHO, f), encoding="utf-8"):
                try: d = json.loads(l)
                except ValueError: continue
                if hq.du_so(d) and d.get("aweme"): ra.add(d["aweme"])
    return ra


def chon_bung_no(theo_aw, so, ban, beta, bo):
    """14/12: video no (bung_no.py) — nick no truoc, roi view cao. Studio van tra so sau 7 ngay (sau_7_ngay)."""
    try: bn = json.load(open(os.path.join(DA, "data", "nghien_cuu", "bung_no_moi_nhat.json"), encoding="utf-8"))
    except Exception: return []
    nick_no = {d["pid"] for d in bn.get("nick_no", [])}
    ds = sorted(bn.get("video_no", []), key=lambda d: (d["pid"] not in nick_no, -d["view"]))
    return [theo_aw[d["aweme"]] for d in ds if d["aweme"] in theo_aw and d["aweme"] not in bo
            and d["pid"] not in ban and d["pid"] not in beta
            and theo_aw[d["aweme"]]["pid"] == d["pid"]
            and not theo_aw[d["aweme"]].get("da_xoa")
            and not theo_aw[d["aweme"]].get("rieng_tu")][:so]


def can_soi(c):
    from moc_1k import nhom_15
    from web_do import fl_theo_ngay, kho_video
    ds = fl_theo_ngay()
    hom = dt.date.today()
    ra = {}
    if hom.isoformat() in ds:
        nhom_15(c, ds, hom, ds[hom.isoformat()], can_soi=ra)
        # Bo sung nick lon tuoi dung 3 ngay co luot xem. Giu nguyen so mau va gio.
        import dieu_hanh
        dieu_hanh.tinh(c, ds, hq.loc(kho_video(), hq.phan_cong()), dt.datetime.now().astimezone(), ra)
    return ra


def chon_video(kho, so, ban, beta, bo=frozenset(), uu_tien=None):
    bay = dt.datetime.now().astimezone()
    tuoi = lambda h: (bay - dt.datetime.fromisoformat(h["tao"])).total_seconds() / 3600
    hop = [h for h in kho if 48 <= tuoi(h) <= 7 * 24 and not h["da_xoa"] and not h["rieng_tu"]
           and h["pid"] not in ban and h["pid"] not in beta and (h["play"] or 0) >= 10 and h["aweme"] not in bo]
    hop = [h for h in hop if type(h.get("view_48h")) in (int, float) and h["view_48h"] >= 0]
    hop.sort(key=lambda h: h["view_48h"])
    if so <= 0: return [], hop
    # Moi nick mot mau truoc. Lay ca giua phan bo de co nhom tham chieu.
    chon, da_co = [], set()
    def lay(ds, n):
        for h in ds:
            if n <= 0: break
            if h["pid"] in da_co: continue
            da_co.add(h["pid"])
            chon.append(h)
            n -= 1
    giua = so // 2
    lay(reversed(hop), so - giua)
    lay(hop, so - giua)
    # Danh toi da nua nhom giua cho nick nhieu view chua ro ly do it follow.
    if uu_tien:
        lay(sorted((h for h in hop if h["pid"] in uu_tien),
                   key=lambda h: (-uu_tien[h["pid"]], -h["view_48h"])), giua)
    lay(sorted(hop, key=lambda h: abs(h["view_48h"]-hop[len(hop)//2]["view_48h"])), 2*so-len(chon))
    return chon, hop


def gon(aw, pid, giay, r):
    """Doi ket qua JS -> dong ghi file (ten cot tieng Viet)."""
    if "loi" in r: return {"aweme": aw, "pid": pid, "loi": r["loi"]}
    giu = r.get("giu") or []
    def giu_o(s):
        sau = [v for t, v in giu if t >= s]
        return sau[0] if sau else None
    nguon = {NGUON.get(k, k): round(v, 4) for k, v in r.get("nguon") or []}
    return {"aweme": aw, "pid": pid, "xem_tb_giay": r.get("per"), "xem_het": r.get("fin"),
            "ti_le_xem_tb": round(r["per"] / giay, 3) if r.get("per") is not None and giay else None,
            "tong_gio_xem": round((r.get("tong") or 0) / 3600, 1), "view_studio": r.get("vv"), "follow_moi": r.get("fl"),
            "nguon": nguon, "giu_1s": giu_o(1), "giu_3s": giu_o(3), "giu_50pt": giu_o(giay / 2) if giay else None,
            "giu_chan": giu, "tu_khoa": (r.get("tk") or [])[:5], "vv_48h_gio": r.get("h48"), "vv_7ngay": r.get("d7"), "sau_7_ngay": r.get("sau7")}


def doc_nick(pid, mo_san, ds_aw):
    if not mo_san:
        kq = may.json_tool("browser_open", {"profiles": [pid]}, timeout=240)
        if kq.get("failed") or kq.get("loi") or kq.get("error"): return {"loi": "không mở được: " + json.dumps(kq, ensure_ascii=False)[:300]}
        time.sleep(4)
    may.json_tool("browser_goto", {"profile": pid, "url": f"https://www.tiktok.com/tiktokstudio/analytics/{ds_aw[0]}",
                                   "waitUntil": "domcontentloaded"}, timeout=150)
    js = JS.replace("DS", json.dumps(ds_aw))
    for _ in range(10):   # cho trang tu goi API insight (de co URL day du)
        time.sleep(3)
        v = may.json_tool("browser_eval", {"profile": pid, "script": js, "awaitPromise": True}, timeout=180).get("value")
        if isinstance(v, dict) and v.get("loi") != "chua_co_api": return v
    return {"loi": "trang Studio không gọi API insight (hết phiên? chưa vào được Studio?)"}


def tham_so(a):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--so", type=int, default=5)
    # Ho tro ca lenh Windows da cai tu truoc khong kem so.
    ap.add_argument("--bung-no", type=int, nargs="?", const=30, default=0)
    ap.add_argument("--aweme")
    for ten in ("--chi-chon", "--1-lan", "--that", "--thu"):
        ap.add_argument(ten, action="store_true")
    k = ap.parse_args(a)
    if min(k.so, k.bung_no) < 0:
        ap.error("Số video phải từ 0 trở lên")
    return k


def main():
    a = sys.argv[1:]
    k = tham_so(a)
    so = k.so
    from db_app import ket_noi
    c = ket_noi()
    ban, beta = acc_da_ban(c), acc_beta(c)
    gan = hq.phan_cong()
    con = {p for p, in c.execute("select id from profiles where deleted_at is null")}
    kho = [h for h in doc_kho() if h["pid"] in con and hq.hien_tai(h, gan.get(h["pid"]))]
    theo_aw = {h["aweme"]: h for h in kho}
    if "--aweme" in a:
        chon = [theo_aw[x] for x in dict.fromkeys(k.aweme.split(",")) if x in theo_aw
                and theo_aw[x]["pid"] not in ban and theo_aw[x]["pid"] not in beta
                and not theo_aw[x].get("da_xoa") and not theo_aw[x].get("rieng_tu")]
        _, hop = chon_video(kho, so, ban, beta)
    else:
        bo = da_doc()
        uu_tien = can_soi(c)
        chon, hop = chon_video(kho, so, ban, beta, bo, uu_tien)
        chon.sort(key=lambda h: -uu_tien.get(h["pid"], 0))
        if k.bung_no:
            co = {h["aweme"] for h in chon}
            chon += [h for h in chon_bung_no(theo_aw, k.bung_no, ban, beta, bo) if h["aweme"] not in co]
    # gom theo nick; them video khac cua nick trong cua so (tru --chi-chon)
    theo_nick = {}
    for h in chon: theo_nick.setdefault(h["pid"], []).append(h["aweme"])
    if "--chi-chon" not in a:
        for h in hop:
            if h["pid"] in theo_nick and h["aweme"] not in theo_nick[h["pid"]]: theo_nick[h["pid"]].append(h["aweme"])
    ra = os.path.join(KHO, f"studio_{dt.datetime.now():%d%m}.jsonl")
    print(f"Soi chỉ số Studio: {len(chon)} video chọn / {len(theo_nick)} nick, tổng {sum(map(len, theo_nick.values()))} video -> {ra}")
    for h in ([] if k.thu else chon): print(f"  #{h['pid']} {h['aweme']} {h['tao'][5:16]} view48h={h['view_48h']} play={h['play']} {h['giay']}s")
    if k.thu or not k.that:
        c.close()
        print("THỬ · chỉ tính số video, không mở hồ sơ")
        return
    nord = nord_cua(c); ten_acc, lich = ten_nord(c), lich_theo_nord(c, nord)
    hang, gan_day, t_bat_dau, dem = list(theo_nick), [], time.time(), 0
    so_lan_proxy = tot = 0
    while hang:
        chay = may.json_tool("browser_running", {}).get("running") or []
        pid = chon_nick(hang, nord, gan_day, lich, {nord.get(r) for r in chay})
        if (pid in acc_da_ban(c) | acc_beta(c) or not c.execute(
                "select 1 from profiles where id=? and deleted_at is null", (pid,)).fetchone()
                or hq.phan_cong().get(pid) != gan.get(pid)):
            print(f"#{pid}: BỎ (hồ sơ thay đổi)")
            continue
        s = sat_gio_dang(gio_dang(c, pid))
        if s: print(f"#{pid}: BỎ (sát giờ đăng {s})"); continue
        if pid in chay:
            print(f"#{pid}: BỎ (hồ sơ đang được dùng)")
            continue
        mo_san = False
        if not mo_san and len(chay) >= 10: print("DỪNG: đã có 10 profile đang mở (luật tối đa 10)."); break
        gan_day.append(nord.get(pid))
        t0 = time.time()
        try:
            v = doc_nick(pid, mo_san, theo_nick[pid])
        except Exception as e:
            v = {"loi": str(e)[:300]}
        finally:
            if not mo_san:
                try: may.json_tool("browser_close", {"profiles": [pid]}, timeout=60)
                except Exception: pass
        luc = dt.datetime.now().isoformat(timespec="seconds")
        if "loi" in v and isinstance(v["loi"], str):
            print(f"#{pid}: LỖI {v['loi'][:200]} | {ten_acc.get(nord.get(pid), '?')}")
            if "Proxy die" in v["loi"] or "407" in v["loi"]:
                # 14/12: chay hang ngay → nghi 15 phut (luat) roi doc tiep nick khac, toi da 3 lan / luot
                so_lan_proxy += 1
                if so_lan_proxy > 3 or "--1-lan" in a: print("DỪNG: lỗi proxy lần thứ 4 — chạy lại sau."); break
                print(f"Lỗi proxy (lần {so_lan_proxy}/3) → nghỉ 15 phút rồi đọc tiếp nick khác"); time.sleep(900)
            continue
        with open(ra, "a", encoding="utf-8") as f:
            for aw, r in v.items():
                d = gon(aw, pid, (theo_aw.get(aw) or {}).get("giay"), r); d["luc"] = luc
                f.write(json.dumps(d, ensure_ascii=False) + "\n"); dem += 1
                if "loi" in d: print(f"  {aw}: LỖI {d['loi']}"); continue
                if not hq.du_so(d):
                    print(f"  {aw}: chưa đủ số view và follow")
                    continue
                tot += 1
                print(f"  #{pid} {aw}: xem TB {d['xem_tb_giay']}s ({d['ti_le_xem_tb']}), xem hết {d['xem_het']}, giữ 3s {d['giu_3s']}, "
                      f"FY {d['nguon'].get('fy')}, hồ sơ {d['nguon'].get('ho_so')}, tìm {d['nguon'].get('tim_kiem')}, view {d['view_studio']}")
        print(f"#{pid}: {len(v)} video trong {time.time() - t0:.0f}s" + (" (đang mở sẵn, không đóng)" if mo_san else ""))
        time.sleep(3)
    c.close()
    print(f"=== Studio: {tot}/{dem} dòng hợp lệ, {time.time() - t_bat_dau:.0f}s ===")
    if theo_nick and not tot:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
