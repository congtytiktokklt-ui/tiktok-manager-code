"""DANG BU (11/12/2026) — bai lich dang LOI thi dang bu 1 lan, thay vi mat han bai do.

Vi sao: 10–11/12 moi ngay ~40–45 bai lich dang loi (tai video hong ~40%, "Service ky web" 530/502 ~35%...) va
KHONG bai nao duoc dang lai → nick do mat 1 bai/ngay. Nghien cuu 09/12: ngay 2 bai hon ngay 1 bai ~+1,7 fl/nick.
(Do lai 11/12: "khung khong chay" cua nick cu ~0% tu 10/12; con so 220 khung hut 08/12 phan lon la dem lech do
nick moi bat giua ngay / nang 1→2 khung. Cho mat that la bai LOI.)

    py -X utf8 scripts/dang_bu.py           # THU: in nick se dang bu, KHONG dang
    py -X utf8 scripts/dang_bu.py --that    # dang bu that (schedule_trigger = dang video ke tiep cua lich nick)

Dieu kien dang bu 1 bai loi:
- bai loi trong hom nay (gio may), sau do nick CHUA co bai thanh cong nao;
- loi tam thoi (tai video, service ky, upload huy, phan hoi hong, rot mang luc kiem tra phien). BO QUA dang nhap/ban — can nguoi (loi proxy: xem duoi);
- lich nick dang BAT, profile chua xoa, khong o da_ban.json;
- so bai thanh cong hom nay < so khung lich (khong vuot so bai/ngay — nick bi bop 1 bai van 1 bai);
- khong sat khung lich: khung ke tiep > 45 phut nua va khung vua qua > 20 phut (tranh dang trung voi bo lich);
- 14/12 (nguoi dung): van loi thi cach 2 tieng thu lai, moi nick toi da 3 lan bu/ngay.
- 14/12 toi: VIDEO NGUON BI XOA — app thu lai dung 1 video chet 3 lan (≈1,5 ngay) roi moi sang video sau; kenh xoa
  nhieu video lien tiep → nick ket nhieu ngay (#146). Bu loi tai video → yt-dlp hoi YouTube; video da xoa/rieng tu
  thi kich tiep ngay (toi da 8 lan) cho toi khi app qua video chet va dang duoc video song. Lan kich vao video chet
  hong o buoc tai, KHONG dang gi.
- 14/12 toi: LOI PROXY (proxy authorization / tunnel / 407): khong bo han nua — loi da qua ≥15 phut thi proxy_lookup
  proxy cua nick (toi da 5 nick/luot), song moi bu, chet thi de luot sau. Nick proxy de cuoi luot.
  (Nord bao "authorization required" chap chon theo acc, doi server khong het — 59/258 14/12.)
Moi lan toi da 25 nick, lan luot tung nick (cho ket qua o post_history). Gap 407/Proxy die → DUNG ca luot.
Trang thai: data/dang_bu/<ddmm>.json · nhat ky data/dang_bu/log.txt. Chay moi gio qua task 'dang bu bai loi' (08–22h).
"""
import datetime as dt
import json
import os
import re
import sys
import time
from contextlib import closing, contextmanager

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app  # noqa: E402
import su_co_dang
import muc_10k
import khoa_viec

OUT = os.path.join(DA, "data", "dang_bu"); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(OUT, "log.txt")
KHOA = os.path.join(OUT, "dang_chay.lock")
TOI_DA_LUOT = 25       # 22/12 nguoi dung: 15 → 25 (129 nick M1 chua kip bu); ~2 phut/nick nen van gon trong 1 gio
CACH_LAN_PHUT = 115    # 14/12: bu chua duoc thi 2 tieng sau thu lai (115 vi task moi gio lech vai phut)
TOI_DA_NICK = 3        # so lan bu toi da cua 1 nick trong ngay
CACH_KHUNG_SAU = 45    # phut toi khung ke tiep
CACH_KHUNG_TRUOC = 20  # phut tu khung vua qua
CHO_KET_QUA_PHUT = 12
LOI_BO_QUA = re.compile(r"Kiểm tra phiên|Login expired|đăng nhập|\b407\b|Proxy die|banned|bị cấm|khoá|suspend", re.I)
LOI_TAM = re.compile(r"tải video|Service ký web|ERR_CANCELED|error decoding|Chuẩn bị upload|không phải JSON|Internal Server Error|"
                     r"Xử lý video|timed out|timeout", re.I)
LOI_MANG = re.compile(r"Kiểm tra phiên: (timeout|connect error)")   # rot mang, khong phai nick hong
STOP = re.compile(r"\b407\b|Proxy die|aborted", re.I)
LOI_PROXY = re.compile(r"proxy authori|tunnel error|\b407\b|Proxy die", re.I)
CHET = re.compile(r"Video unavailable|removed by the uploader|Private video|has been terminated|no longer available|"
                  r"copyright", re.I)
TOI_DA_QUA_CHET = 8    # so lan kich qua video chet toi da / nick / luot
TOI_DA_DO_PROXY = 5    # so proxy_lookup toi da / luot (khong do proxy hang loat)


def ghi(s):
    dong = f"[{dt.datetime.now():%d/%m %H:%M}] {s}"
    print(dong)
    with open(LOG, "a", encoding="utf-8") as f: f.write(dong + "\n")


def doc(p, md):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return md


def gio_may(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)


def phut_toi_khung(slots, now):
    """(phut toi khung ke tiep, phut tu khung vua qua) — tinh vong qua nua dem."""
    sau, truoc = 10 ** 6, 10 ** 6
    for s in slots:
        try: h, m = map(int, s.split(":"))
        except ValueError: continue
        for ngay in (-1, 0, 1):
            k = now.replace(hour=h, minute=m, second=0, microsecond=0) + dt.timedelta(days=ngay)
            d = (k - now).total_seconds() / 60
            if d >= 0: sau = min(sau, d)
            else: truoc = min(truoc, -d)
    return sau, truoc


def video_chet(vid):
    """yt-dlp hoi YouTube: video da xoa/rieng tu → True. Song, hoac khong ro (chan bot, rot mang) → False."""
    import shutil
    import subprocess
    lenh = [shutil.which("yt-dlp")] if shutil.which("yt-dlp") else [sys.executable, "-m", "yt_dlp"]
    try:
        r = subprocess.run(lenh + ["-s", "--no-warnings", "--print", "id", f"https://www.youtube.com/watch?v={vid}"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except Exception:
        return False
    return r.returncode != 0 and bool(CHET.search(r.stderr or ""))


def proxy_song(c, pid):
    """proxy_lookup proxy cua nick (khong in user/pass). True/False/None (khong hoi duoc)."""
    from mcp import call
    t, h, po, u, pw = c.execute("select proxy_type, proxy_host, proxy_port, proxy_username, proxy_password from profiles "
                                "where id=?", (pid,)).fetchone()
    if not h: return None
    px = f"{t or 'http'}://{u}:{pw}@{h}:{po}" if u else f"{t or 'http'}://{h}:{po}"
    try: r = call("proxy_lookup", {"proxy": px}, timeout=60)
    except Exception: return None
    txt = str(r.get("result", {}).get("content", [{}])[0].get("text", "")).replace(" ", "")
    return '"alive":true' in txt


def kich(pid, x):
    """schedule_trigger 1 lan + cho ket qua trong post_history → (ket qua, loi, video_id, phan hoi trigger)."""
    from mcp import call
    sau = x["sau"]
    try: t = json.dumps(call("schedule_trigger", {"profile": pid, "useAiContent": x["ai"], "aiTargetLang": x["lang"]},
                             timeout=180), ensure_ascii=False)
    except Exception as e: t = f"loi {e!r}"
    if STOP.search(t): return "", "", "", t
    for _ in range(CHO_KET_QUA_PHUT * 6):
        with closing(db_app.ket_noi()) as c:
            r = c.execute("select result, coalesce(error,''), coalesce(video_id,'') from post_history where "
                          "profile_id=? and id>? and source='scheduler' and result in ('success','failed') "
                          "order by id limit 1", (pid, sau)).fetchone()
        if r: return r[0], r[1], r[2], t
        time.sleep(10)
    return "", "", "", t


def ung_vien(c, tt, chi_pid=None):
    suc = su_co_dang.doc(c, gio_xem=3)
    gioi_han = su_co_dang.han_muc(suc)
    if gioi_han == 0:
        return [], {"chung": su_co_dang.bao(suc) + ". Chờ lịch chính đăng được rồi xét lại."}
    now = dt.datetime.now()
    hom_nay = now.date()
    from tinh_hinh_dang_bai import acc_da_ban
    da_ban = acc_da_ban(c)
    lich = {p: (json.loads(ts or "[]"), ai, lang) for p, ts, ai, lang in c.execute(
        "select s.profile_id, s.time_slots, s.use_ai_content, s.ai_target_lang from profile_schedules s "
        "join profiles p on p.id = s.profile_id where s.enabled = 1 and p.deleted_at is null")}
    tu = (now - dt.timedelta(hours=24)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    ls = {}
    # Bai rieng thanh cong van tinh vao chi tieu nick, bai rieng loi khong kich hoat dang bu.
    for i, p, r, e, t in c.execute("select id, profile_id, result, coalesce(error,''), posted_at from post_history "
                                   "where posted_at >= ? and (result != 'failed' or source='scheduler') order by posted_at,id", (tu,)):
        g = gio_may(t)
        if g.date() == hom_nay: ls.setdefault(p, []).append((i, r, e, g))
    chon, bo = [], {}
    for p, v in ls.items():
        if chi_pid is not None and p != chi_pid: continue
        if p not in lich or p in da_ban: continue
        cu = tt.get(str(p))
        lan = cu.get("lan", 1) if cu else 0
        if any(x[1] not in ("success", "failed") for x in v): continue
        loi = [x for x in v if x[1] == "failed"]
        if not loi: continue
        cuoi = loi[-1]
        if su_co_dang.KY.search(cuoi[2] or "") and not c.execute(
                "select 1 from post_history where source='scheduler' and result='success' and id>? and posted_at>? limit 1",
                (cuoi[0], cuoi[3].astimezone(dt.timezone.utc).isoformat()[:19])).fetchone():
            bo[p] = "Chờ bài thành công sau lỗi ký web"
            continue
        if any(x[1] == "success" and (x[3],x[0]) > (cuoi[3],cuoi[0]) for x in v): continue
        if cu:
            if cu.get("ket_qua") in ("cho_xac_nhan","chua_ro") and cu["loi_id"] == cuoi[0]:
                bo[p] = "chưa rõ lượt trước, không gửi lại"; continue
            if lan >= TOI_DA_NICK: bo[p] = f"đã thử {lan} lần hôm nay"; continue
            h, m = map(int, cu["bu_luc"].split(":"))
            if now.hour * 60 + now.minute - h * 60 - m < CACH_LAN_PHUT: bo[p] = "mới thử, chờ đủ 2 tiếng"; continue
        proxy = bool(LOI_PROXY.search(cuoi[2]))
        mang = LOI_MANG.search(cuoi[2]) and not proxy
        if proxy:
            if (now - cuoi[3]).total_seconds() < 15 * 60: bo[p] = "lỗi proxy, chờ đủ 15 phút"; continue
        elif not mang and (LOI_BO_QUA.search(cuoi[2]) or not LOI_TAM.search(cuoi[2])): bo[p] = "lỗi cần người/không rõ: " + cuoi[2][:60]; continue
        slots, ai, lang = lich[p]
        ok = sum(1 for x in v if x[1] == "success")
        if ok >= len(slots): bo[p] = f"đủ bài hôm nay ({ok}/{len(slots)})"; continue
        sau, truoc = phut_toi_khung(slots, now)
        if sau <= CACH_KHUNG_SAU or truoc <= CACH_KHUNG_TRUOC: bo[p] = f"sát khung lịch (còn {sau:.0f}′ / qua {truoc:.0f}′) → lượt sau"; continue
        chon.append({"pid": p, "loi_id": cuoi[0], "loi": cuoi[2][:120], "luc_loi": cuoi[3].strftime("%H:%M"),
                     "ai": bool(ai), "lang": lang or "en", "lan": lan + 1, "proxy": proxy})
    bang = {}
    if len(chon) > 1:
        try:
            from web_do import fl_theo_ngay
            _, bang = muc_10k.do(fl_theo_ngay(), hom_nay, {x["pid"] for x in chon})
        except (OSError, ValueError, KeyError, TypeError, ImportError):
            pass
    chon = muc_10k.thu_tu(chon, bang)
    return chon[:gioi_han or TOI_DA_LUOT], bo


def con_thieu(c, tt, x, qua):
    # Danh sach dau luot co the da cu vi cho bai truoc toi 12 phut.
    ds, _ = ung_vien(c, tt, x["pid"])
    if not ds:
        return False
    moi = ds[0]
    if any(moi[k] != x[k] for k in ("lan", "ai", "lang", "proxy")):
        return False
    if not qua:
        return moi["loi_id"] == x["loi_id"]
    # Sau khi gap video da xoa, khong kich neu trong luc cho da co bai thanh cong.
    return "tải video" in moi["loi"] and not c.execute(
        "select 1 from post_history where profile_id=? and result='success' and id>? limit 1",
        (x["pid"], x["loi_id"])).fetchone()


def doc_ngay(ngay):
    return muc_10k.doc_ngay(ngay, OUT)


def luu(tep, tt):
    with open(tep+".tmp","w",encoding="utf8") as f:
        json.dump(tt,f,ensure_ascii=False,indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tep+".tmp",tep)


@contextmanager
def giu_nick(pid):
    phien = "dang-bu-" + str(os.getpid())
    giu = khoa_viec.giu(phien,"bu",nick=[pid],gio=1)
    try:
        yield giu
    finally:
        if giu:
            khoa_viec.tha(phien,"bu")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--that", action="store_true")
    ap.add_argument("--nick", type=int, help="Chỉ xử lý nick này nếu đủ điều kiện")
    a = ap.parse_args()
    if not a.that:
        return chay(False,a.nick)
    import msvcrt
    # Windows tu nha khoa neu task dung bat ngo. Doc so sau khi da khoa.
    with open(KHOA+".mutex","a+b") as f:
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            print("Đang có lượt đăng bù"); return
        return chay(True,a.nick)


def chay(that, chi_pid=None):
    ngay = dt.date.today()
    tep_tt, tt = doc_ngay(ngay)
    with closing(db_app.ket_noi()) as c:
        if muc_10k.doi_chieu(c,tt) and that:
            luu(tep_tt,tt)
        chon, bo = ung_vien(c, tt, chi_pid)
        han = su_co_dang.han_muc(su_co_dang.doc(c, gio_xem=3))
    print(f"Sẽ đăng bù {len(chon)} nick:", [(x['pid'], x['luc_loi'], x['loi'][:40]) for x in chon])
    if bo: print(f"Bỏ qua {len(bo)}:", "; ".join(f"#{p} {ly}" for p, ly in list(bo.items())[:20]))
    if not that: print("(THỬ — chưa đăng. Thêm --that.)"); return
    if not chon: return
    with open(KHOA,"w") as f:
        f.write(str(os.getpid()))
    try:
        do_proxy = 0
        ket_qua = []
        for i, x in enumerate(chon, 1):
            if ngay != dt.date.today(): break
            if len(ket_qua)>=3 and ket_qua[-3:].count("success") < 2:
                ghi("Hai trong ba lượt bù gần nhất không thành công, chờ lượt sau"); break
            with closing(db_app.ket_noi()) as c:
                moi = su_co_dang.han_muc(su_co_dang.doc(c, gio_xem=3))
            if moi is not None and len(ket_qua)>=moi: break
            if han == 9 and len(ket_qua) >= 3 and ket_qua[-3:].count("success") != 3: break
            pid = x["pid"]
            if x.get("proxy"):
                if do_proxy >= TOI_DA_DO_PROXY: continue
                do_proxy += 1
                with closing(db_app.ket_noi()) as c:
                    song = proxy_song(c, pid)
                if not song:
                    ghi(f"{i}/{len(chon)} #{pid}: proxy nick {'chưa sống' if song is False else 'không kiểm được'} → lượt sau"); continue
            with giu_nick(pid) as giu:
                if not giu: continue
                qua = 0
                while True:
                    from mcp import call
                    from tool_profile import dieu_phoi
                    dieu_phoi.cho_het_nghi("schedule_trigger",profile=pid)
                    with closing(db_app.ket_noi()) as c:
                        if ngay != dt.date.today() or not con_thieu(c, tt, x, qua):
                            ghi(f"#{pid}: lịch hoặc lịch sử đăng đã thay đổi")
                            if not qua: qua = -1
                            break
                        sau = c.execute("select coalesce(max(id),0) from post_history").fetchone()[0]
                    gui = dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")
                    cho = {**x,"bu_luc":dt.datetime.now().strftime("%H:%M"),"ket_qua":"cho_xac_nhan",
                           "sau":sau,"gui":gui}
                    luu(tep_tt,{**tt,str(pid):cho})
                    kq, loi, vid, t = kich(pid, cho)
                    if STOP.search(t):
                        from tool_profile import dieu_phoi as _dp
                        _dp.bao_407()
                        ghi(f"#{pid}: 407/Proxy die khi kích đăng bù → DỪNG lượt"); return
                    if kq=="failed" and not STOP.search(loi) and "tải video" in loi and vid and qua < TOI_DA_QUA_CHET and video_chet(vid):
                        qua += 1
                        time.sleep(5); continue
                    break
                if qua < 0: continue
                tt[str(pid)] = {**cho, "ket_qua": kq or "chua_ro", "loi_bu": loi[:200], "qua_video_chet": qua}
                luu(tep_tt,tt)
                ket_qua.append(kq)
                if not kq:
                    ghi(f"#{pid}: chưa thấy kết quả, dừng lượt để đối chiếu"); return
            ghi(f"{i}/{len(chon)} #{pid} (lỗi {x['luc_loi']}: {x['loi'][:50]}) → bù: {kq or 'chưa thấy kết quả'}"
                + (f" — {loi[:80]}" if loi else ""))
            if su_co_dang.KY.search(loi or ""):
                ghi("Lỗi ký web 400 thiếu url. Dừng lượt bù để chờ lịch chính xác nhận phục hồi.")
                return
            if STOP.search(loi):
                from tool_profile import dieu_phoi as _dp; _dp.bao_407()   # 16/12: bao chung → job khac cung nghi 15 phut
                ghi("Gặp 407/Proxy die → DỪNG lượt"); return
            time.sleep(15)
    finally:
        if os.path.exists(KHOA): os.remove(KHOA)
        ok = sum(1 for v in tt.values() if v.get("ket_qua") == "success")
        if chon: ghi(f"Hôm nay đã bù thành công {ok}/{len(tt)} nick theo lần cuối")


if __name__ == "__main__":
    main()
