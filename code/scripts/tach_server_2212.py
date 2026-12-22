"""THI NGHIEM TACH SERVER NORD (22/12/2026, nguoi dung "dong y") — nick chung server co yeu hon khong?

So lieu 22/12: nick chung server Nord co ti le 0 fl cao hon 18–20 diem, NHUNG chung_server_nord chon nick it view de ghep → co the lech san.
Boc tham 20 cap (A, B) ca hai dang bat lich, chung 1 server. B doi cho voi profile RONG E (E dang o chung server voi nick K):
  truoc: A+B | K+E      sau: A+E | K+B      → A giu nguyen IP, coi nhu dung rieng (nhom T). Khong dung toi nick tat lich.
Doi chung (C) = 1 nick boc tham trong moi cap dang chung con lai. Nhom phu: 'chuyen' = B (doi IP), 'nhan' = K (them ban chung).
Dieu kien: khong thuoc nick bao ve / A-B doi kenh / thi nghiem khac; B va K khac acc Nord, gio dang cach >= 60 phut.
20 profile rong E duoc giu cho toi ngay so (nick_moi.kho_san_sang bo qua) de A khong co ban moi.

    py -X utf8 scripts/tach_server_2212.py             # THU: boc tham + ghi ke hoach data/tach_server_2212/ke_hoach.json
    py -X utf8 scripts/tach_server_2212.py --that      # doi server theo DUNG ke hoach da ghi (chay lai duoc, bo cap da xong)
    py -X utf8 scripts/tach_server_2212.py --tra-lai [--that]   # tra server cu
Khong bao gio in user/mat khau proxy.
"""
import datetime as dt, json, os, random, sys
from collections import Counter, defaultdict
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from tang_bai import jl, tn_dang_chay

SO_CAP, NGAY_SO = 20, "2026-12-29"
OUT = os.path.join(DA, "data", "tach_server_2212"); KH = os.path.join(OUT, "ke_hoach.json")
TN = os.path.join(DA, "data", "thi_nghiem_tach_server_2212.json")


def ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def doc_profile():
    ra = {}
    for i, h, port, u, m, acc, bat, gio, fol, mo in db_app.ket_noi().execute(
            """select p.id, p.proxy_host, p.proxy_port, p.proxy_username, p.proxy_password, coalesce(p.tiktok_account,''), coalesce(s.enabled,0),
               coalesce(s.time_slots,'[]'), coalesce(f.name,''), coalesce(p.is_running,0) from profiles p
               left join profile_schedules s on s.profile_id=p.id left join folders f on f.id=p.folder_id
               where p.deleted_at is null and p.proxy_host like 'us%.proxy.nordvpn.com'"""):
        ra[i] = dict(h=h, port=port, u=u, m=m, loai="rong" if not acc else "bat" if bat else "tat", folder=fol, mo=mo,
                     gio=[int(t[:2]) * 60 + int(t[3:5]) for t in json.loads(gio)])
    return ra


def kc(a, b): return min(abs(a - b), 1440 - abs(a - b))
def cach(P, a, b): return min([kc(x, y) for x in P[a]["gio"] for y in P[b]["gio"]] or [9999])


def sat_gio(P, p, phut=20):
    n = dt.datetime.now(); return any(kc(g, n.hour * 60 + n.minute) <= phut for g in P[p]["gio"])


def lap():
    P = doc_profile(); g = defaultdict(list)
    for p, v in P.items(): g[v["h"]].append(p)
    ban = set(map(int, jl(os.path.join(DA, "data", "da_ban.json"), []) or []))
    bv = {int(k) for k in (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    ab = {x.get("pid") for x in (jl(os.path.join(DA, "data", "thi_nghiem_doi_kenh_1912.json"), {}) or {}).get("nick", [])}
    d_ten = jl(os.path.join(DA, "data", "thi_nghiem_ten_theo_clip_2112.json"), {}) or {}
    tc = {int(p) for v in d_ten.values() if isinstance(v, list) for p in v if str(p).isdigit()}   # thi nghiem doi ten theo clip
    tc |= {25, 67, 77, 79, 107, 137, 219, 237, 241, 247, 249, 281, 283, 295, 301, 311, 327, 339, 373, 375, 379, 385}   # cho doi kenh bu A/B
    xau = ban | bv | ab | tc | tn_dang_chay()
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%S")
    ok = {r[0] for r in db_app.ket_noi().execute("select distinct profile_id from post_history where result='success' and posted_at>?", (moc,))}
    tot = lambda p: P[p]["loai"] == "bat" and p not in xau and p in ok and P[p]["folder"] == "Acc đang nuôi"
    cap = sorted(sorted(v) for v in g.values() if len(v) == 2 and all(map(tot, v)))
    chu = sorted((k, e) for v in g.values() if len(v) == 2 for k, e in (v, v[::-1]) if P[e]["loai"] == "rong" and tot(k))
    r = random.Random(2212); r.shuffle(cap); r.shuffle(chu)
    ke, dung, con = [], set(), []
    for v in cap:
        A, B = r.sample(v, 2)
        x = next(((k, e) for k, e in chu if k not in dung and P[k]["u"] != P[B]["u"] and cach(P, k, B) >= 60), None) if len(ke) < SO_CAP else None
        if x:
            dung.add(x[0]); ke.append(dict(A=A, B=B, K=x[0], E=x[1], host_cap=P[A]["h"], host_K=P[x[0]]["h"], xong=False))
        else: con.append(A)   # A da boc tham → 1 nick / cap lam doi chung
    return ke, con, P


def kiem(P, ke):
    """Sai lech so voi ke hoach → [ly do] (rong = dung)."""
    loi = []
    for x in ke:
        dich = (x["host_cap"], x["host_K"], x["host_K"], x["host_cap"]) if x["xong"] else (x["host_cap"], x["host_cap"], x["host_K"], x["host_K"])
        for t, h in zip("ABKE", dich):
            if x[t] not in P or P[x[t]]["h"] != h: loi.append(f"#{x[t]} ({t}) không ở server mong đợi")
        if x["E"] in P and P[x["E"]]["loai"] != "rong": loi.append(f"#{x['E']} không còn rỗng")
    return loi


def doi(x, P, ve_cu=False):
    """Doi host cua B va E cho nhau, giu nguyen user/pass cua tung profile. → True neu doc lai DB dung."""
    from mcp import may
    hB, hE = (x["host_cap"], x["host_K"]) if ve_cu else (x["host_K"], x["host_cap"])
    may.json_tool("proxy_set", {"items": [{"profile": p, "proxy": f"https://{h}:{P[p]['port']}:{P[p]['u']}:{P[p]['m']}"} for p, h in ((x["B"], hB), (x["E"], hE))]})
    M = doc_profile()
    return all(M.get(p) and M[p]["h"] == h and all(M[p][k] == P[p][k] for k in ("port", "u", "m")) for p, h in ((x["B"], hB), (x["E"], hE)))


def ghi_tn(d):
    fl = {}
    import glob
    fs = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_????.jsonl")), key=os.path.getmtime)
    for l in open(fs[-1], encoding="utf-8") if fs else []:
        try: o = json.loads(l); fl[o["pid"]] = o.get("fl")
        except (ValueError, KeyError): pass
    xong = [x for x in d["ke"] if x["xong"]]
    nick = [{"pid": x[t], "nhom": n, "fl": fl.get(x[t])} for x in xong for t, n in (("A", "T"), ("B", "chuyen"), ("K", "nhan"))]
    nick += [{"pid": p, "nhom": "C", "fl": fl.get(p)} for p in d["doi_chung"]]
    ghi(TN, {"ten": "Tách server Nord: nick được dùng RIÊNG server (T) vs vẫn CHUNG 2 nick (C)", "bat_dau": "2026-12-22", "so_ket_qua": NGAY_SO,
             "trang_thai": "dang_chay", "cach_so": "+fl/ngày và view 22–29/12, T vs C; xem thêm nhóm 'nhan' (bị thêm bạn chung) và 'chuyen' (đổi IP)",
             "hoan_tac": "py -X utf8 scripts/tach_server_2212.py --tra-lai --that", "nguoi_dung": "22/12 đồng ý",
             "giu_cho_rong": [x["E"] for x in xong], "nick": nick})


def main():
    a, that = sys.argv[1:], "--that" in sys.argv
    if "--tra-lai" in a:
        d = jl(KH); P = doc_profile(); n = 0
        for x in d["ke"]:
            if not x["xong"]: continue
            if kiem(P, [x]) or P[x["B"]]["mo"] or sat_gio(P, x["B"]): print(f"#{x['B']}: bỏ (lệch / đang mở / sát giờ), chạy lại sau"); continue
            if that:
                if not doi(x, P, True): print("SAI khi trả, dừng"); break
                x["xong"] = False; ghi(KH, d)
            n += 1
        print(("Đã trả" if that else "THỬ: sẽ trả"), n, "cặp"); return
    if not that:
        if any(x["xong"] for x in (jl(KH, {}) or {}).get("ke", [])): print("Đã có cặp đổi thật → không bốc thăm lại"); return
        ke, con, P = lap(); ghi(KH, {"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "ke": ke, "doi_chung": con})
        for x in ke: print(f"#{x['A']} ở lại {x['host_cap'].split('.')[0]} (với rỗng #{x['E']}) | #{x['B']} → {x['host_K'].split('.')[0]} chung #{x['K']}, cách giờ {cach(P, x['B'], x['K'])}′")
        tat = [x[t] for x in ke for t in "ABKE"] + con
        print(f"Cặp đổi {len(ke)} | đối chứng {len(con)} | trùng nick {len(tat) - len(set(tat))} | lệch {kiem(P, ke)}"); print("THỬ — thêm --that"); return
    d = jl(KH)
    if not d: print("Chưa có kế hoạch → chạy THỬ trước"); return
    for x in d["ke"]:
        if x["xong"]: continue
        P = doc_profile(); loi = kiem(P, [x])
        if loi: print(f"#{x['B']}: BỎ — {loi}"); continue
        if P[x["B"]]["mo"] or P[x["E"]]["mo"] or sat_gio(P, x["B"]): print(f"#{x['B']}: hoãn (đang mở / sát giờ đăng), chạy lại sau"); continue
        x["xong"] = doi(x, P); ghi(KH, d)
        print(f"#{x['B']} ⇄ rỗng #{x['E']}: {'đúng' if x['xong'] else 'SAI'}")
        if not x["xong"]: print("Dừng để kiểm tay"); break
    ghi_tn(d); P = doc_profile()
    print(f"XONG {sum(x['xong'] for x in d['ke'])}/{len(d['ke'])} | lệch: {kiem(P, d['ke'])} | server >2 profile: {sum(v > 2 for v in Counter(v['h'] for v in P.values()).values())}")


if __name__ == "__main__":
    main()
