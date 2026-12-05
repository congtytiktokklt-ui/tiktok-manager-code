"""UU TIEN SHORT cho nick 'both' (it short, cat 1 phut) — nguoi dung chot 01/12: "khi lay video uu tien lay short cua kenh truoc".
Phat hien 01/12: 96 nick both co 72 short cho dang ma 0 short nao duoc dang — app xep ca hang cho theo popular, video dai trieu view luon
dung truoc. Import lai bao nhieu lan cung bi xep lai (thu #144) → cach duy nhat: HANG CHO CHI GOM SHORT cho toi khi gan het,
roi moi nap video dai (buoi_sang 1c lam: nick both ma hang cho toan short chi nap them khi con <= 2).

    py -X utf8 -u scripts/uu_tien_short.py            # THU
    py -X utf8 -u scripts/uu_tien_short.py --that     # lam that: clear + nap shorts-only + tra cau hinh (giu split 1 phut, postOrder, gio)
An toan: ne +-15 phut gio dang; >= 6 loi tai video / 20 phut → nghi 15 phut; 3 nick loi lien → DUNG. Sao luu cau hinh truoc khi lam.
"""
import sys, os, json, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, nap_dung, soi_studio as ss
from ap_dung_2110 import loi_tai_gan_day

SAO = os.path.join(DA, "data", "sao_luu", "cfg_uu_tien_short_0112.json")


def ds():
    c = db_app.ket_noi()
    return [(p, json.loads(t or "[]"), n) for p, t, n in c.execute("""
        select s.profile_id, s.time_slots, sum(v.status='pending' and v.video_type='shorts')
        from profile_schedules s join channel_videos v on v.profile_id=s.profile_id and v.auto=0
        where s.enabled=1 and s.content_type='both' group by 1
        having sum(v.status='pending' and v.video_type='shorts') >= 1
           and sum(v.status='pending' and v.video_type='video') >= 1""")]


def main():
    that = "--that" in sys.argv
    hang = ds()
    print(f"{len(hang)} nick both có short chờ đăng nhưng hàng chờ còn lẫn video dài: {[(p, n) for p, _, n in hang]}")
    if not that: print("THỬ — thêm --that để làm thật"); return
    sao = json.load(open(SAO, encoding="utf-8")) if os.path.exists(SAO) else {}
    lien_loi = 0; con = list(hang)
    while con:
        pid, slots, n = con.pop(0)
        while loi_tai_gan_day(20) >= 6: print("lỗi tải ≥6/20 phút → nghỉ 15 phút"); time.sleep(900)
        if ss.sat_gio_dang(slots, 15): print(f"#{pid}: sát giờ đăng, để sau"); con.append((pid, slots, n)); time.sleep(30); continue
        if str(pid) not in sao:
            sao[str(pid)] = nap_dung.cau_hinh(pid); json.dump(sao, open(SAO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        try:
            kq = nap_dung.nap(pid, "short", xoa_truoc=True)
        except Exception as e:
            kq = {"loi": str(e)[:200]}
        ok = kq.get("cau_hinh_ok") and kq.get("sau", {}).get("shorts", 0) >= 1 and not kq.get("sau", {}).get("video")
        print(f"#{pid}: {'OK' if ok else 'LỖI'} {kq.get('truoc')} → {kq.get('sau')} cấu hình {'đúng' if kq.get('cau_hinh_ok') else kq.get('db') or kq.get('loi')}")
        if ok: lien_loi = 0
        else:
            lien_loi += 1
            if kq.get("sau") is not None and not kq["sau"].get("shorts"):   # khong ra short → nap lai both cho khoi can
                print(f"  #{pid}: nạp lại both", nap_dung.nap(pid, "both"))
            if lien_loi >= 3: print("DỪNG: 3 nick lỗi liền"); break
        time.sleep(5)


if __name__ == "__main__":
    main()
