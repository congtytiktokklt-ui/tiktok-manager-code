"""GOI SO CHO AI (12/12/2026) — 1 lenh in TAT CA so nhan vien AI can, gon (~2-3k token), de AI KHONG phai tu luc file/DB.
Nguoi dung: "1 ngay ke ca toi khong lam gi AI cung ton qua nhieu quota". Task AI (Van hanh, Tang truong, Ho so, Giam doc tuan)
chay lenh nay DAU TIEN; chi soi sau khi goi so chi ra van de (muc DO / VANG).

  py -X utf8 scripts/goi_so_ai.py          # in goi so (chu gon) — may nay
  py -X utf8 scripts/goi_so_ai.py --json   # JSON

Den: DO = can AI xu ly ngay; VANG = xem; XANH = khong co gi → task Van hanh ghi 1 dong roi ket thuc.
Chi doc. Nguon: data/cong_ty/chi_so.jsonl, web_do (thi nghiem, chu de, lo nick), data/cho_duyet.json, data/tu_kiem/tu_kiem.json.
"""
from __future__ import annotations

import json
import os
import sys

SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
if __name__ == "__main__" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import web_do  # noqa: E402


def _j(p, mac=None):
    try:
        with open(os.path.join(DA, p), encoding="utf-8-sig") as f: return json.load(f)
    except (OSError, ValueError): return mac


def goi() -> dict:
    import web_app, cho_duyet, chat_luong_quet, moc_1k, db_app
    import datetime as dt
    from contextlib import closing
    import kiem_cum
    cum = kiem_cum.ca_cum()
    viec = kiem_cum.hien_tai()
    quet = chat_luong_quet.so()
    try:
        import dieu_hanh
        van_hanh = dieu_hanh.doc()
        # Danh sach chi tiet tung nick da co qua muc_10k.py, giu goi so gon.
        (van_hanh.get("dich") or {}).pop("goi_dau", None)
    except (Exception, SystemExit):
        van_hanh = None
    with closing(db_app.ket_noi()) as c:
        moc = moc_1k.do_moc(c, chi_tiet=True)
    chuoi = web_app.chuoi_do(8)
    hom = chuoi[-1] if chuoi else {}
    canh = []   # (muc, chu)
    if van_hanh and van_hanh["su_co"]["cho"]:
        from su_co_dang import bao
        canh.append(("DO", bao(van_hanh["su_co"]) + ". Đang giữ lượt bù, kiểm tra dịch vụ trước khi xử lý từng nick."))
    if viec.get("thieu_studio"):
        canh.append(("VANG", "Sau 12 giờ, Studio chưa có bài hợp lệ. Kiểm log và lịch trước khi kết luận"))
    if viec.get("luc", "") < (dt.datetime.now()-dt.timedelta(minutes=90)).strftime("%Y-%m-%d %H:%M"):
        canh.append(("VANG", "Trạng thái tác vụ đã cũ hoặc chưa có, cần kiểm lại"))
    if not viec.get("doc"):
        canh.append(("VANG", "Chưa có thông tin tác vụ Windows"))
    else:
        if viec["loi"]:
            canh.append(("VANG", "Lỗi hoặc bị dừng lúc kiểm " + viec["luc"] + " · " + ", ".join(viec["loi"])))
        if viec["thieu"]:
            canh.append(("VANG", "Thiếu tác vụ · " + ", ".join(viec["thieu"])))
        if (viec.get("kho") or {}).get("loi"):
            canh.append(("VANG", "Có bước lỗi trong lần tìm kênh gần nhất"))
    for ma, so in cum.items():
        if not so:
            canh.append(("VANG", ma + " chưa có số cụm hôm nay"))
    if not hom or hom.get("ngay") != dt.date.today().isoformat():
        canh.append(("DO", "Chưa có bảng chỉ số hôm nay"))
    for ten, q in quet.items():
        if not q["co_tep"] or not q["doc"] or q["hong"] or (ten == "fl" and not q["can"]):
            canh.append(("DO", f"{ten} thiếu dữ liệu hoặc dòng hỏng, chưa kết luận"))
        elif q["loi"] or q["thieu"]:
            thieu = q["loi"] + (q["thieu"] or 0)
            tep = os.path.join(DA, "data", "luot_xem", dt.date.today().strftime("%d%m.jsonl"))
            dang_do = (ten == "view" and q["thieu"] and os.path.isfile(tep)
                       and 0 <= dt.datetime.now().timestamp()-os.path.getmtime(tep) < 90)
            canh.append(("DO" if not dang_do and thieu > (q["doc"] + thieu) * .1 else "VANG",
                         f"{ten} {thieu} nick chưa có số hợp lệ, không tính bằng 0"))
    if hom:
        n = (hom.get("ok24") or 0) + (hom.get("loi24") or 0)
        pl = 100 * (hom.get("loi24") or 0) / n if n else 0
        if pl >= 15: canh.append(("DO", f"lỗi đăng 24h {pl:.0f}%"))
        elif pl >= 8: canh.append(("VANG", f"lỗi đăng 24h {pl:.0f}%"))
        if len(chuoi) >= 4 and all(type(s.get("tang_fl_1n")) in (int, float) and
                s["ngay"] == (dt.date.today()-dt.timedelta(days=i)).isoformat()
                for i, s in enumerate(reversed(chuoi[-4:]))):
            tb3 = sum((x.get("tang_fl_1n") or 0) for x in chuoi[-4:-1]) / 3
            if tb3 and (hom.get("tang_fl_1n") or 0) < 0.6 * tb3: canh.append(("VANG", f"+fl hôm nay {hom.get('tang_fl_1n')} < 60% TB 3 ngày ({tb3:.0f})"))
        nk = hom.get("nick_doc") or 0
        if nk and (hom.get("dung_yen") or 0) > 0.3 * nk: canh.append(("VANG", f"đứng im {hom.get('dung_yen')}/{nk} nick"))
    try:
        import shutil
        gb = shutil.disk_usage(DA).free / 1e9
        if gb < 20: canh.append(("DO", f"ổ trống {gb:.0f} GB"))
    except OSError: pass
    tk = _j("data/tu_kiem/tu_kiem.json", {}) or {}
    if str(tk.get("luc", ""))[:10] != dt.date.today().isoformat():
        canh.append(("VANG", "Chưa có tự kiểm hôm nay"))
    else:
        for x in tk.get("muc", []):
            if x.get("trang_thai") in ("nghi", "loi"):
                canh.append(("DO" if x["trang_thai"] == "loi" else "VANG",
                             "Tự kiểm · " + str(x.get("ten", "?"))[:110]))
    for x in (tk.get("nghi_loi") or tk.get("loi") or [])[:5]:
        canh.append(("VANG", "tự kiểm: " + (x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))[:120]))
    try:   # canh_app moi gio (app tat / lich dung / proxy YT) — dong canh bao hom nay
        import datetime as dt
        cb = open(os.path.join(DA, "data", "canh_app", f"canh_bao_{dt.date.today():%d%m}.md"), encoding="utf-8").read().splitlines()
        cb = [x.strip("-• ") for x in cb if x.strip() and not x.startswith("#")]
        if cb: canh.append(("VANG", f"canh app hôm nay {len(cb)} dòng, mới nhất: {cb[-1][:110]}"))
    except OSError: pass
    lo = web_do.lo_nick()["ds"][:8]
    for x in lo:
        n = x["bai_ok"] + x["bai_loi"]
        if n >= 20 and x["bai_loi"] / n >= 0.2: canh.append(("DO", f"lô {x['lo']} lỗi đăng {100 * x['bai_loi'] // n}%"))
        if x["bai_do"] and x["khong_xem"] >= 0.15*x["bai_do"]:
            canh.append(("VANG", f"lô {x['lo']} đang bật có {x['khong_xem']}/{x['bai_do']} bài từ 24h không có lượt xem trên {x['nick_do']} nick đã đo"))
    import so_thi_nghiem
    tn = so_thi_nghiem.bang(web_do)["ds"]
    # 22/12: truoc dem ca thi nghiem DA CHOT → luon bao vuot tran 2, doi nghien cuu khong bao gio de xuat moi
    tn = [x for x in tn if not x.get("da_chot")]
    if len(tn) >= 2:
        canh.append(("VANG", f"{len(tn)} thí nghiệm đang chạy (trần 2), chưa mở thêm, chuẩn bị sẵn đề xuất kế tiếp"))
    tn_gon = [{"chinh": x["chi_so_chinh"], "ma": x["ma"], "kl": x["ket_luan"], "so": x["ngay_so"], "view": [x["T"]["view_tv"], x["C"]["view_tv"], x["t_view"]],
               "fl": [x["T"]["fl_ngay"], x["C"]["fl_ngay"], x["t_fl"]],
               "nhom": [[x[k]["tang"],x[k]["nhanh"],x[k]["n_fl"]] for k in ("T","C")],
               "truoc": [x["T"].get("fl_truoc"), x["C"].get("fl_truoc"), x.get("t_truoc")], "thieu": x.get("con_thieu") or [], "it_nick": x.get("it_nick"), "lich": x.get("lich"), "chi_so_hen": x.get("chinh"), "cong_bang": x.get("cong_bang"), "trung": x.get("trung") or {}} for x in tn]
    for x in tn:
        if x["ngay_so"] and x["ngay_so"] <= dt.date.today().isoformat():
            canh.append(("VANG", f"Đến hạn {x['ma']} · {x['ket_luan']} · kiểm mẫu, không nhân rộng khi thiếu số hoặc chưa rõ"))
    # 19/12: luat da duyet co LAM THAT khong (scripts/soat_luat.py, task 11:30) — truoc day task bao 'chay OK' ma luat
    # tang bai / doi kenh ket ~10 ngay khong ai thay. Moi canh bao la viec cua Van hanh: sua goc hoac dua cho_duyet.
    sl = _j(f"data/soat_luat/{dt.date.today():%d%m}.json")
    if sl is None: canh.append(("VANG", "Chưa có soát luật tự động hôm nay — chạy py -X utf8 scripts/soat_luat.py"))
    for x in (sl or {}).get("canh_bao") or []: canh.append(("VANG", "luật tự động: " + x))
    bang = web_do.chu_de()
    if bang.get("ngay_quet") != dt.date.today().isoformat() or not moc.get("bien_dong"):
        canh.append(("VANG", "Chưa đủ hai ngày quét liên tiếp mới nhất, không suy diễn số tăng"))
    cd = bang["ds"]
    cd_gon = [{"cd": x["chu_de"], "nick": x["nick"], "fl": x["fl_ngay"], "tv": x["view_tv"], "1k": x["pt_1k"], "xu": x["xu_huong_pt"],
               "tang": x["n_tang"], "mau": x["n_fl"], "fl_tv": x["fl_trung_vi"], "tuoi": x["theo_tuoi"],
               "ts": x["trong_so"], "thu": x["thu"]} for x in cd if x["nick"] >= 3]
    quyet, theo = cho_duyet.chia()
    # 22/12: truoc chi dua so luong → Van hanh khong biet viec nao, viec nam 13-16 ngay
    for ma, ngay, v in cho_duyet.qua_han():
        canh.append(("VANG", f"THEO DÕI QUÁ HẠN {ma} ({ngay} ngày): {str(v.get('viec', ''))[:140]} → {str(v.get('de_xuat', ''))[:140]} · kiểm thật rồi đóng/làm/đưa người dùng quyết HÔM NAY"))
    cho = {k: (v.get("viec") or k)[:90] for k, v in quyet.items()}
    den = "DO" if any(m == "DO" for m, _ in canh) else "VANG" if canh else "XANH"
    return {"cum": cum, "kiem": viec, "quet": quet, "moc": moc, "van_hanh": van_hanh, "theo_doi": len(theo), "may": (_j("data/may.json", {}) or {}).get("ma_may"), "den": den, "canh": [f"{m}: {c}" for m, c in canh],
            "chi_so_7n": [{k: x.get(k) for k in ("ngay", "tong_fl", "tang_fl_1n", "tang_fl_tb_nick", "ok24", "loi24", "nick_doc", "bat_lich", "view_tv", "dung_yen")}
                          for x in chuoi],
            "lo_nick": [{k: x[k] for k in ("lo", "nick", "bat_lich", "bai_ok", "bai_loi", "view_tv", "pt_0view", "co_fl", "fl_ngay",
                                               "nick_do", "bai_do", "khong_xem", "han_che", "han_che_do")} for x in lo],
            "thi_nghiem": tn_gon, "chu_de": cd_gon, "cho_duyet": cho}


if __name__ == "__main__":
    g = goi()
    if "--json" in sys.argv: print(json.dumps(g, ensure_ascii=False)); sys.exit(0)
    print(f"GÓI SỐ {g['may']} — ĐÈN {g['den']}")
    print("Cụm · lần tổng hợp ngày gần nhất, dữ liệu thiếu hiển thị ?")
    for ma, so in g["cum"].items():
        if not so:
            print(ma, "chưa kiểm")
            continue
        k = so.get("kiem") or {}
        loi = len(k["loi"]) if k.get("doc") else "?"
        tb = so["truoc"]["tang_fl_tb_nick"]
        print(ma, so["ngay"], so["nick_doc"], "nick, tăng/ngày", so["tang_fl_tb_nick"],
              "TB trước", tb["tb"], "trên", tb["ngay"], "ngày, % lỗi đăng", so["ty_loi"], "tác vụ lỗi/dừng", loi)
    print("Cảnh báo:", "; ".join(g["canh"]) or "không")
    v = g["van_hanh"]
    if v:
        d = v.get("dich") or {}
        if d.get("doc"):
            print("10k nick bật lịch", {k:d[k] for k in ("ngay","dat","doc","bat","moi","mau","du","thu")})
            print("Vướng khi tăng", [x["pid"] for x in d["vuong"]], "bù", v.get("bu"),
                  "chủ đề hai kỳ", [(x["cd"],x["tang"],x["mau"],x["nhanh"]) for x in d["goi_y"]])
        else:
            print("10k chưa kiểm",d.get("loi","thiếu số hôm nay"))
        print("Lỗi 24h", v["top"], "lượt cuối lỗi tải", v["ket"], "kho dưới 3 ngày", v["sap_het"])
        print("Đứng 3 ngày, đã có bài, tuổi từ 7 ngày", {k:v["nhom"].get(k,{}).get("so",0) for k in ("it_view","co_view","thieu_view")})
    print("Quét (đọc/lỗi/chưa quét):", " ".join(f"{k} {v['doc']}/{v['loi']}/{v['thieu'] if v['thieu'] is not None else '?'}" for k,v in g["quet"].items()))
    m = g["moc"]
    if m.get("ngay"):
        n = m["nhom"]
        for x in m.get("cai_to", []):
            if not x["cho"]:
                print("Cùng nhóm trước/sau 17/12, nhanh = bình quân từ 10/ngày, không quy nguyên nhân", x)
        for x in m.get("sau_doi", []):
            print(f"Đổi kênh tự động {x['ngay']} ngày, cùng {x['mau']} nick, số tăng trước {x['truoc']} sau {x['tang']}, từ +10 có {x['nhanh']}, trung vị {x['tv']}, thiếu {x['thieu']}, khác lần gán {x['khac']}")
        print("Qua mốc trong ngày", [(x["moc"], x["dat"]) for x in m["qua_moc"]] if m.get("bien_dong") else "?")
        print("Cùng mẫu qua 3 lần quét", m["so_sanh"], "· tuổi, tăng, từ +10, mẫu",
              [(x["tuoi"], x["tang"], x["nhanh"], x["mau"]) for x in m["tuoi"]])
        print(f"{m['ngay']} ≥1k {m['tren']+m['dung']}, ngày 15 đạt {n['dat']}/{n['co_so']}, 7–14 ngày có view ít follow {n['som']}, ưu tiên", [x["pid"] for x in n["canh_bao"]])
        print(f"7–14 ngày bật lịch dưới 10 follow, ít view {n['som_it']}, thiếu số {n['som_thieu']}, nhóm có view có số follow Studio {n['co_studio']}/{n['som']}")
        if n["du_15_lan"]:
            print(f"Đủ ngày 1–15, {n['du_15_lan']} nick. Mốc, số đạt, ngày đầu ghi nhận trung vị", [(x["moc"], x["dat"], x["ngay_tv"]) for x in n["toc_do"]])
        b = m.get("bien_dong")
        if b:
            print(f"Hai ngày liên tiếp, cùng {b['mau']} hồ sơ, {b['tang']} tăng, {b['dung']} không đổi, {b['giam']} giảm, ròng {b['rong']}")
        print("Đạt 100 ngày 15 theo follow ngày 7", ", ".join(
            f"{x['nhom']} → {x['dat']}/{x['mau']}" for x in n["ngay7"] if x["mau"]))
    print("Chỉ số 7 ngày (ngày tong_fl +fl +fl/nick ok/lỗi nick bật view_tv đứng_im):")
    for x in g["chi_so_7n"]:
        print(f"  {x['ngay']} {x['tong_fl']} +{x['tang_fl_1n']} {x['tang_fl_tb_nick']} {x['ok24']}/{x['loi24']} {x['nick_doc']} {x['bat_lich']} {x['view_tv']} {x['dung_yen']}")
    print("Lô nick (lô nick bật ok/lỗi cả lô, số nick bật đã đo, bài 0 view/tổng bài 24h trên kênh đang bật, cờ hạn chế/số bài đọc được cờ, có_fl cả lô, +fl/ngày)")
    for x in g["lo_nick"]:
        print(f"  {x['lo']} {x['nick']} {x['bat_lich']} {x['bai_ok']}/{x['bai_loi']} {x['nick_do']} {x['khong_xem']}/{x['bai_do']} {x['han_che']}/{x.get('han_che_do')} {x['co_fl']} {x['fl_ngay']}")
    print("Thí nghiệm (mã kết_luận ngày_so | view T/C/t | fl T/C/t):")
    import so_thi_nghiem, phat_hien
    ch = so_thi_nghiem.doi_nghien_cuu()["cau_hoi"]
    print(f"CÂU HỎI ĐANG CHỜ {len(ch)} (làm câu đầu tiên hôm nay):", " | ".join(f"[{x['ngay']}] {x['hoi'][:160]}" for x in ch) or "không có")
    ph = phat_hien.cho_web(); h = ph.get("hashtag") or {}
    print("Follow/1.000 xem trong Studio, trung vị theo nick, gộp máy (dùng số này, không dùng số tổng vì 1 video nổ kéo lệch):", [(x["ten"], x["fl_1k"], f"{x['nick']} nick") for x in ph.get("studio") or []])
    if h: print("Hashtag và dịp lớn, % lượt xem so với bài khác cùng nick:", [(x["ten"], x["pt"], x["muc"] or "chưa rõ", f"{x['nick']} nick") for x in h["so_tag"] + h["loai"] + h["dip"]],
                "| tag tốt", [x["ten"] for x in h["tot"]], "| tag kém", [x["ten"] for x in h["kem"]], "| trái mùa 7 ngày tới", h["trai_mua"], "| dịp sắp tới", h["sap_toi"])
    for x in g["thi_nghiem"]: print(f"  {x['ma']} chính={x['chinh']} {x['kl']} {x['so']} | {x['view']} | {x['fl']} | tăng, ≥10/ngày, mẫu T/C {x['nhom']}"
                                     f" | chỉ số đã hẹn {x['chi_so_hen']} | quá ít nick {x['it_nick']} | còn bật lịch {x['lich']}"
                                     f" | 7 ngày TRƯỚC T/C/t {x.get('truoc')} | thiếu {x.get('thieu')} | trùng nick {x.get('trung')}")
    print("Chủ đề 3 ngày (tăng/mẫu, follow/ngày TB và trung vị, view TV, %1k view, xu%, trọng số, thử). Tuổi từ bài đầu, tăng và tăng ≥10/ngày trên mẫu. Chỉ tham khảo.")
    for x in g["chu_de"]:
        tuoi = " ".join(f"{y['nhom']}d={y['tang']},{y['nhanh']}/{y['mau']}" for y in x["tuoi"] if y["mau"] >= 15)
        print(f"  {x['cd']} {x['tang']}/{x['mau']} {x['fl']} {x['fl_tv']} {x['tv']} {x['1k']} {x['xu']} {x['ts']} {x['thu'] or ''} {tuoi}")
    print("Chờ người dùng quyết:", "; ".join(f"{k}: {v}" for k, v in g["cho_duyet"].items()) or "không")
