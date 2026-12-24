"""DO MUOT MAY (20/12/2026) — chi DOC: do xem may + web co muot trong luc dang chay viec that khong.

Moi --giay giay ghi 1 dong vao data/do_muot/<ngay>_<gio>.jsonl:
  CPU (% + tien trinh an nhieu nhat), RAM trong, o dia (MB/s; do tre o dia lay tu typeperf),
  mang (Mbps len/xuong + % duong truyen that cua card), so profile dang mo, so ffmpeg, GPU,
  do tre: web may nay, web may kia (Tailscale), web qua Cloudflare, API app, ping modem, ping Internet.
Chay kem typeperf (tep _dem.csv): toc do CPU so voi xung goc (<90% luc tai nang = bi ha xung),
  hang doi CPU, do tre o dia, trang nap lai tu dia, goi TCP gui lai (mang nghen).
Het gio in tom tat: trung vi / p95 / lon nhat + luc te nhat + so lan "giat" + nghi van.

Chay:    py -X utf8 -u scripts/do_muot.py [--phut 45] [--giay 10]
Xem lai: py -X utf8 scripts/do_muot.py --xem data/do_muot/<tep>.jsonl
"""
import argparse
import concurrent.futures as cf
import csv
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime

import psutil

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
THU_MUC = os.path.join(DA, "data", "do_muot")
AN = 0x08000000   # CREATE_NO_WINDOW
WEB_CF = "https://congty.kienhieu.id.vn/quyen-trang-thai"   # duong cong khai, vo hai — di tron duong ham Cloudflare
UA = {"User-Agent": "Mozilla/5.0 do_muot"}

# nguong tinh la "giat" (dem so lan vuot)
NGUONG = {"cpu": 85, "tre_web": 1000, "tre_cf": 2000, "tre_app": 1000, "ping_modem": 20, "ping_net": 150, "mang_pt": 80}
DEM = [r"\Processor Information(_Total)\% Processor Performance", r"\Processor Information(_Total)\% Processor Utility",
       r"\System\Processor Queue Length", r"\PhysicalDisk(_Total)\Avg. Disk sec/Read",
       r"\PhysicalDisk(_Total)\Avg. Disk sec/Write", r"\PhysicalDisk(_Total)\% Idle Time",
       r"\PhysicalDisk(_Total)\Current Disk Queue Length", r"\Memory\Pages Input/sec",
       r"\TCPv4\Segments Retransmitted/sec", r"\TCPv4\Segments Sent/sec"]


def phan_vi(ds, q):
    ds = sorted(x for x in ds if isinstance(x, (int, float)))
    if not ds: return None
    return ds[min(len(ds) - 1, int(round(q * (len(ds) - 1))))]


def http_ms(url, gioi_han=20):
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=gioi_han) as r:
            r.read()
        return round((time.perf_counter() - t) * 1000), True
    except Exception:
        return round((time.perf_counter() - t) * 1000), False


def ping_ms(ip):
    if not ip: return None, False
    try:
        o = subprocess.run(["ping", "-n", "1", "-w", "1000", ip], capture_output=True, text=True, errors="replace", timeout=5, creationflags=AN).stdout
    except Exception:
        return None, False
    m = re.search(r"[=<]\s*(\d+)\s*ms", o)
    return (int(m.group(1)), True) if m else (1000, False)   # mat goi = tinh 1000 ms


def app_ms():
    t = time.perf_counter()
    try:
        from mcp import call
        call("app_info", timeout=20)
        return round((time.perf_counter() - t) * 1000), True
    except Exception:
        return round((time.perf_counter() - t) * 1000), False


def gpu():
    try:
        o = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, errors="replace", timeout=10, creationflags=AN).stdout
        a, b = o.strip().splitlines()[0].split(",")
        return (int(a), int(b)), True
    except Exception:
        return (None, None), False


def mang_mac_dinh():
    """(ten card, dia chi modem) cua duong ra Internet."""
    ps = ("$r = Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Sort-Object RouteMetric | Select-Object -First 1; "
          "$r.InterfaceAlias + '|' + $r.NextHop")
    try:
        o = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, errors="replace", timeout=60,
                           creationflags=AN).stdout.strip()
        ten, _, gw = o.partition("|")
        return ten.strip(), gw.strip()
    except Exception:
        return "", ""


def may_kia():
    try:
        import cum
        return cum.may_nay()["ma_may"], [(x["ma"], x["dia_chi"]) for x in cum.ds_may() if x.get("dia_chi")]
    except Exception:
        return "?", []


_truoc: dict = {}   # pid -> (ten, tong giay CPU)
_loai: dict = {}    # pid chrome -> la cua so profile app (khong phai tien trinh con)


def quet_tien_trinh(khoang):
    """Top tien trinh theo so nhan CPU da dung trong khoang + so profile dang mo + so ffmpeg."""
    hien, gop, so_prof, so_ff, song = {}, {}, 0, 0, set()
    for pr in psutil.process_iter(["name", "cpu_times"]):
        if pr.pid == 0: continue   # "System Idle Process" = phan CPU ranh
        ten = pr.info["name"] or "?"
        ct = pr.info["cpu_times"]
        if ct is not None:
            hien[pr.pid] = (ten, ct.user + ct.system)
        tl = ten.lower()
        if tl == "ffmpeg.exe": so_ff += 1
        if tl == "chrome.exe":
            song.add(pr.pid)
            if pr.pid not in _loai:
                try:
                    c = " ".join(pr.cmdline())
                    _loai[pr.pid] = "TiktokManager" in c and "--type=" not in c
                except Exception:
                    _loai[pr.pid] = False
            so_prof += _loai[pr.pid]
    for pid in [x for x in _loai if x not in song]: _loai.pop(pid)
    for pid, (ten, tong) in hien.items():
        cu = _truoc.get(pid)
        if cu and cu[0] == ten:
            gop[ten] = gop.get(ten, 0.0) + max(0.0, tong - cu[1])
    _truoc.clear(); _truoc.update(hien)
    top = sorted(gop.items(), key=lambda x: -x[1])[:6]
    return [[t.replace(".exe", ""), round(g / max(khoang, 0.1), 2)] for t, g in top if g > 0], so_prof, so_ff


def bat_typeperf(tep_csv, giay, so):
    try:
        return subprocess.Popen(["typeperf", *DEM, "-si", str(giay), "-sc", str(so), "-o", tep_csv, "-f", "CSV", "-y"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=AN)
    except Exception:
        return None


def chay(phut, giay):
    os.makedirs(THU_MUC, exist_ok=True)
    goc = datetime.now().strftime("%Y%m%d_%H%M")
    tep, tep_csv = os.path.join(THU_MUC, goc + ".jsonl"), os.path.join(THU_MUC, goc + "_dem.csv")
    toi, kia = may_kia()
    nic, gw = mang_mac_dinh()
    st = psutil.net_if_stats().get(nic)
    toc_do = st.speed if st else 0
    so_mau = max(1, int(phut * 60 / giay))
    tp = bat_typeperf(tep_csv, giay, so_mau + 1)
    print(f"Do may {toi}: {so_mau} lan x {giay}s | card mang '{nic}' {toc_do} Mbps | modem {gw} | may kia {kia} -> {tep}", flush=True)
    psutil.cpu_percent(None)
    d0, n0 = psutil.disk_io_counters(), psutil.net_io_counters(pernic=True).get(nic)
    quet_tien_trinh(1)
    moc = t_truoc = time.perf_counter()
    pool = cf.ThreadPoolExecutor(8)
    try:
        with open(tep, "a", encoding="utf-8") as f:
            f.write(json.dumps({"dau": True, "may": toi, "nic": nic, "toc_do": toc_do, "modem": gw, "giay": giay,
                                "csv": os.path.basename(tep_csv)}) + "\n")
            for i in range(so_mau):
                time.sleep(max(0.0, moc + (i + 1) * giay - time.perf_counter()))
                bay = time.perf_counter(); kh = bay - t_truoc; t_truoc = bay
                cpu = psutil.cpu_percent(None)
                top, so_prof, so_ff = quet_tien_trinh(kh)
                d1, n1 = psutil.disk_io_counters(), psutil.net_io_counters(pernic=True).get(nic)
                vm = psutil.virtual_memory()
                dong = {"luc": datetime.now().strftime("%H:%M:%S"), "cpu": cpu, "top": top,
                        "ram_trong_gb": round(vm.available / 2**30, 1), "profile": so_prof, "ffmpeg": so_ff,
                        "mb_doc": round((d1.read_bytes - d0.read_bytes) / kh / 1e6, 1),
                        "mb_ghi": round((d1.write_bytes - d0.write_bytes) / kh / 1e6, 1)}
                if n0 and n1:
                    len_, xuong = (n1.bytes_sent - n0.bytes_sent) * 8 / kh / 1e6, (n1.bytes_recv - n0.bytes_recv) * 8 / kh / 1e6
                    dong.update(mbps_len=round(len_, 1), mbps_xuong=round(xuong, 1),
                                mang_pt=round(100 * max(len_, xuong) / toc_do, 1) if toc_do else None)
                d0, n0 = d1, n1
                # Do tre SAU khi quet tien trinh xong (quet giu GIL ~0,3s — lam cung luc se cong sai vao so do).
                # Web may nay roi API app: lan luot (khong tu lam cham nhau); cac do khac song song.
                web_app = pool.submit(lambda: (http_ms("http://127.0.0.1:8686/app/api/live"), app_ms()))
                viec = {"tre_cf": pool.submit(http_ms, f"{WEB_CF}?t={i}"),
                        "ping_modem": pool.submit(ping_ms, gw),
                        "ping_net": pool.submit(ping_ms, "1.1.1.1"),
                        "gpu": pool.submit(gpu)}
                for ma, dc in kia:
                    viec["tre_" + ma] = pool.submit(http_ms, f"http://{dc}/app/api/live")
                try:
                    (dong["tre_web"], ok1), (dong["tre_app"], ok2) = web_app.result(timeout=60)
                    for k, ok in (("tre_web", ok1), ("tre_app", ok2)):
                        if not ok: dong.setdefault("loi", []).append(k)
                except Exception:
                    dong.setdefault("loi", []).append("tre_web+app")
                for k, fu in viec.items():
                    try:
                        gt, ok = fu.result(timeout=40)
                    except Exception:
                        gt, ok = None, False
                    if k == "gpu":
                        dong["gpu"], dong["gpu_mb"] = gt
                        continue
                    dong[k] = gt
                    if not ok: dong.setdefault("loi", []).append(k)
                f.write(json.dumps(dong, ensure_ascii=False) + "\n"); f.flush()
                print(f"{dong['luc']} cpu {cpu:>4}% | mang {dong.get('mbps_len')}/{dong.get('mbps_xuong')} Mbps ({dong.get('mang_pt')}%)"
                      f" | dia {dong['mb_doc']}/{dong['mb_ghi']} MB/s | web {dong.get('tre_web')} cf {dong.get('tre_cf')} app {dong.get('tre_app')}"
                      f" | ping {dong.get('ping_modem')}/{dong.get('ping_net')} | prof {so_prof} ff {so_ff}"
                      + (f" | LOI {dong['loi']}" if dong.get("loi") else ""), flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
        if tp:
            try: tp.wait(timeout=giay * 3)
            except Exception: tp.terminate()
    tom_tat(tep)


def doc_csv(tep_csv):
    """typeperf CSV -> {ten bo dem ngan: [so]}."""
    ra = {}
    try:
        with open(tep_csv, encoding="utf-8-sig", errors="replace") as f:
            hang = list(csv.reader(f))
    except OSError:
        return ra
    if len(hang) < 2: return ra
    for j, ten in enumerate(hang[0][1:], 1):
        ngan = ten.split("\\")[-1]
        if "Disk sec" in ngan: ngan += " (ms)"
        ds = []
        for h in hang[1:]:
            try:
                v = float(h[j])
                ds.append(v * 1000 if "Disk sec" in ten else v)
            except (ValueError, IndexError):
                pass
        ra[ngan] = ds
    return ra


def tom_tat(tep):
    with open(tep, encoding="utf-8") as f:
        ds = [json.loads(x) for x in f if x.strip()]
    dau = next((x for x in ds if x.get("dau")), {})
    ds = [x for x in ds if not x.get("dau")]
    if not ds:
        print("Chua co mau nao."); return
    print(f"\n=== TOM TAT {os.path.basename(tep)} | may {dau.get('may')} | {len(ds)} mau {ds[0]['luc']}→{ds[-1]['luc']}"
          f" | card '{dau.get('nic')}' {dau.get('toc_do')} Mbps ===")
    khoa = [k for k in ds[0] if k not in ("luc", "top", "loi")]
    for k in sorted({k for x in ds for k in x if k not in ("luc", "top", "loi")}, key=lambda z: (z not in khoa, z)):
        vs = [x.get(k) for x in ds]
        so = [v for v in vs if isinstance(v, (int, float))]
        if not so: continue
        lon = max(so); luc = next(x["luc"] for x in ds if x.get(k) == lon)
        vuot = ""
        if k in NGUONG or k.startswith("tre_"):
            ng = NGUONG.get(k, 3000)
            n = sum(1 for v in so if (v < ng if k == "ram_trong_gb" else v > ng))
            vuot = f" | >{ng}: {n} lan ({round(100 * n / len(so))}%)"
        print(f"  {k:<13} trung vi {phan_vi(so, .5):>8} | p95 {phan_vi(so, .95):>8} | lon nhat {lon:>8} luc {luc}{vuot}")
    loi = {}
    for x in ds:
        for k in x.get("loi", []): loi[k] = loi.get(k, 0) + 1
    if loi: print("  LOI/qua gio:", loi)
    tong = {}
    for x in ds:
        for t, g in x.get("top", []): tong[t] = tong.get(t, 0) + g
    print("  An CPU trung binh (nhan):", ", ".join(f"{t} {round(g / len(ds), 2)}" for t, g in sorted(tong.items(), key=lambda z: -z[1])[:8]))
    for x in sorted(ds, key=lambda z: -(z.get("cpu") or 0))[:3]:
        print(f"  CPU dinh {x['cpu']}% luc {x['luc']}: {x.get('top')}")
    dem = doc_csv(os.path.join(os.path.dirname(tep), dau.get("csv", ""))) if dau.get("csv") else {}
    for ten, so in dem.items():
        if so: print(f"  [dem] {ten:<34} trung vi {round(phan_vi(so, .5), 2):>8} | p95 {round(phan_vi(so, .95), 2):>8} | lon nhat {round(max(so), 2):>8}")
    # nghi van
    nv = []
    g = lambda k, q=.95: phan_vi([x.get(k) for x in ds], q)
    if (g("mang_pt") or 0) > 70: nv.append(f"mang gan day: p95 {g('mang_pt')}% cua {dau.get('toc_do')} Mbps")
    if (g("ping_net") or 0) > 150: nv.append(f"Internet tre khi tai nang: ping p95 {g('ping_net')} ms")
    if (g("ping_modem") or 0) > 20: nv.append(f"mang noi bo tre: ping modem p95 {g('ping_modem')} ms")
    if (g("cpu") or 0) > 85: nv.append(f"CPU gan day: p95 {g('cpu')}%")
    if (g("ram_trong_gb", .05) or 99) < 4: nv.append(f"RAM can: con {g('ram_trong_gb', .05)} GB (p5)")
    if (g("tre_cf") or 0) > 2000: nv.append(f"web qua Cloudflare cham: p95 {g('tre_cf')} ms")
    if (g("tre_app") or 0) > 1000: nv.append(f"app phan hoi cham: p95 {g('tre_app')} ms")
    for ten in ("Avg. Disk sec/Read (ms)", "Avg. Disk sec/Write (ms)"):
        if dem.get(ten) and phan_vi(dem[ten], .95) > 50: nv.append(f"o dia cham: {ten} p95 {round(phan_vi(dem[ten], .95))} ms")
    hp = dem.get("% Processor Performance") or []
    if hp and (g("cpu", .5) or 0) > 30 and phan_vi(hp, .5) < 90: nv.append(f"CPU bi ha xung: {round(phan_vi(hp, .5))}% xung goc")
    print("  NGHI VAN:", "; ".join(nv) if nv else "khong thay diem nghen ro rang")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phut", type=float, default=45)
    ap.add_argument("--giay", type=int, default=10)
    ap.add_argument("--xem", help="tom tat lai 1 tep .jsonl da do")
    a = ap.parse_args()
    if a.xem: return tom_tat(a.xem)
    chay(a.phut, a.giay)


if __name__ == "__main__":
    main()
