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
  5 view_48h CAO nhat + 5 THAP nhat. Mo nick nao thi lay luon cac video KHAC cua nick do trong cua so 48h–7 ngay (gan nhu mien phi).
An toan: giong soi_studio.py — bo nick +-20 phut quanh gio dang, toi da 10 profile mo, 407/Proxy die -> DUNG (cho 15 phut),
  nick dang mo san thi doc nhung KHONG dong, xoay vong Nord (chon_nick).

    py -X utf8 scripts/soi_chi_so_studio.py                 # 5 cao + 5 thap (CHUA gan vao buoi sang)
    py -X utf8 scripts/soi_chi_so_studio.py --so 2          # 2 cao + 2 thap (chay thu)
    py -X utf8 scripts/soi_chi_so_studio.py --aweme 771...,772...   # dung cac video nay
    py -X utf8 scripts/soi_chi_so_studio.py --chi-chon      # khong lay them video khac cua nick
Ra: data/kho_video/studio_<ddmm>.jsonl (1 dong / video, theo awemeId) — kho_video.py tu ghep cot st_*.
"""
import sys, os, json, time, sqlite3, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import may
from db_app import DB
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
    return [json.loads(l) for l in open(f, encoding="utf-8")]


def chon_video(kho, so, ban, beta):
    bay = dt.datetime.now().astimezone()
    tuoi = lambda h: (bay - dt.datetime.fromisoformat(h["tao"])).total_seconds() / 3600
    hop = [h for h in kho if 48 <= tuoi(h) <= 7 * 24 and not h["da_xoa"] and not h["rieng_tu"]
           and h["pid"] not in ban and h["pid"] not in beta and (h["play"] or 0) >= 10]
    hop.sort(key=lambda h: (h["view_48h"] if h["view_48h"] is not None else h["play"]))
    chon = hop[-so:][::-1] + [h for h in hop[:so] if h not in hop[-so:]]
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


def main():
    a = sys.argv[1:]
    so = int(a[a.index("--so") + 1]) if "--so" in a else 5
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban, beta = acc_da_ban(c), acc_beta(c)
    kho = doc_kho()
    theo_aw = {h["aweme"]: h for h in kho}
    if "--aweme" in a:
        chon = [theo_aw[x] for x in a[a.index("--aweme") + 1].split(",") if x in theo_aw]
        _, hop = chon_video(kho, so, ban, beta)
    else:
        chon, hop = chon_video(kho, so, ban, beta)
    # gom theo nick; them video khac cua nick trong cua so (tru --chi-chon)
    theo_nick = {}
    for h in chon: theo_nick.setdefault(h["pid"], []).append(h["aweme"])
    if "--chi-chon" not in a:
        for h in hop:
            if h["pid"] in theo_nick and h["aweme"] not in theo_nick[h["pid"]]: theo_nick[h["pid"]].append(h["aweme"])
    ra = os.path.join(KHO, f"studio_{dt.datetime.now():%d%m}.jsonl")
    print(f"Soi chỉ số Studio: {len(chon)} video chọn / {len(theo_nick)} nick, tổng {sum(map(len, theo_nick.values()))} video -> {ra}")
    for h in chon: print(f"  #{h['pid']} {h['aweme']} {h['tao'][5:16]} view48h={h['view_48h']} play={h['play']} {h['giay']}s")
    nord = nord_cua(c); ten_acc, lich = ten_nord(c), lich_theo_nord(c, nord)
    hang, gan_day, t_bat_dau, dem = list(theo_nick), [], time.time(), 0
    while hang:
        chay = may.json_tool("browser_running", {}).get("running") or []
        pid = chon_nick(hang, nord, gan_day, lich, {nord.get(r) for r in chay})
        s = sat_gio_dang(gio_dang(c, pid))
        if s: print(f"#{pid}: BỎ (sát giờ đăng {s})"); continue
        mo_san = pid in chay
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
            if "Proxy die" in v["loi"] or "407" in v["loi"]: print("DỪNG: lỗi proxy — chờ đủ 15 phút rồi chạy lại."); break
            continue
        with open(ra, "a", encoding="utf-8") as f:
            for aw, r in v.items():
                d = gon(aw, pid, (theo_aw.get(aw) or {}).get("giay"), r); d["luc"] = luc
                f.write(json.dumps(d, ensure_ascii=False) + "\n"); dem += 1
                if "loi" in d: print(f"  {aw}: LỖI {d['loi']}"); continue
                print(f"  #{pid} {aw}: xem TB {d['xem_tb_giay']}s ({d['ti_le_xem_tb']}), xem hết {d['xem_het']}, giữ 3s {d['giu_3s']}, "
                      f"FY {d['nguon'].get('fy')}, hồ sơ {d['nguon'].get('ho_so')}, tìm {d['nguon'].get('tim_kiem')}, view {d['view_studio']}")
        print(f"#{pid}: {len(v)} video trong {time.time() - t0:.0f}s" + (" (đang mở sẵn, không đóng)" if mo_san else ""))
        time.sleep(3)
    print(f"=== XONG: {dem} video, {time.time() - t_bat_dau:.0f}s ===")


if __name__ == "__main__":
    main()
