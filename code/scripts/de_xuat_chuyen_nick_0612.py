"""06/12/2026 DE XUAT chuyen nick (CHI LAP DANH SACH, KHONG DOI GI): nguoi dung "day manh test + nghien cuu chu de".
  Nhom A: nick dang chay kenh nau an LO MAT (data/giau_mat.json, >= 3/8 anh bia co mat nguoi).
  Nhom B: nick o chu de YEU (nau an / satisfying / xe may moc / the hinh) it follower, chua co dau hieu len.
Kenh thay lay tu kho_kenh.da_duyet() (>= 30 Shorts, chua nick nao dung): nua so nick sang chu de THU (tim_kenh/dang_thu), nua sang chu de THANG.
Nick bi LOAI khoi de xuat: id >= 398 (A/B nuoi + Chrome + kenh nho), nick trong thi_nghiem_kenh_nho, da ban, folder != 'dang nuoi', lich tat,
nick chet (quet code 10221), nick < 7 ngay tuoi, nick fl > FL_TOI_DA (khong dung vao nick dang len).

    py -X utf8 scripts/de_xuat_chuyen_nick_0612.py        # ghi data/de_xuat_chuyen_nick_0612.json + .md (khong ghi vao app)
"""
import glob, json, os, re, sys
from datetime import datetime
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, kho_kenh, loc_giau_mat
import tim_link_yt as t

FL_TOI_DA = 30
TUOI_TOI_THIEU = 7
CD_YEU = {"nau an - cong thuc", "satisfying - phuc hoi", "xe - may moc", "the hinh - suc khoe"}
CD_THANG = ["ao thuat - mo hinh", "hai - fail", "quan su - chien tranh", "thien nhien - sinh ton", "game vui", "meo vat - DIY"]
OUT = os.path.join(DA, "data", "de_xuat_chuyen_nick_0612")


def doc_json(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def khoa_kenh(url):
    m = re.search(r"(@[^/?]+|channel/[^/?]+)", url or "")
    return m.group(1).lower() if m else ""


def chu_de_theo_kenh():
    """handle -> chu_de, lay tu cac file ke hoach (file moi nhat ghi de)."""
    ra = {}
    fs = sorted(glob.glob(os.path.join(DA, "data", "**", "*.json"), recursive=True), key=os.path.getmtime)
    def di(o):
        if isinstance(o, dict):
            if o.get("chu_de") and (o.get("handle") or o.get("kenh")):
                h = (o.get("handle") or khoa_kenh(o.get("kenh"))).lower()
                if h.startswith("@") and "nau an short" not in str(o["chu_de"]): ra[h] = o["chu_de"]
            for v in o.values(): di(v)
        elif isinstance(o, list):
            for v in o: di(v)
    for f in fs:
        if os.path.getsize(f) < 5_000_000:
            d = doc_json(f)
            if d is not None: di(d)
    return ra


def main():
    c = db_app.ket_noi()
    quet = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)[-1]
    fl, chet = {}, set()
    for l in open(quet, encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("code") == 0 and d.get("fl") is not None: fl[d["pid"]] = d["fl"]
        elif d.get("code") == 10221: chet.add(d["pid"])
    kn = doc_json(os.path.join(DA, "data", "thi_nghiem_kenh_nho.json"), {})
    loai_tn = {int(x) for x in re.findall(r"\b\d{3}\b", json.dumps(kn))} if kn else set()
    cd_kenh, gm = chu_de_theo_kenh(), doc_json(loc_giau_mat.CACHE, {})
    cid_theo_h = {}
    for f in glob.glob(os.path.join(DA, "data", "tim_link_*", "danh_gia.jsonl")):
        for k in t.doc_jsonl(f): cid_theo_h[(k.get("handle") or "").lower()] = k["cid"]
    thu = (doc_json(os.path.join(DA, "data", "thu_chu_de.json"), {}) or {}).get("chu_de", {})
    cd_thu = [cd for cd, v in thu.items() if v.get("trang_thai") in ("tim_kenh", "dang_thu")]
    now = datetime.now()
    def ten_tt(x):
        try: return "@" + json.loads(x)["user"]["uniqueId"]
        except Exception: return ""
    ung = []
    for pid, url, ct, tao, folder, tiktok in c.execute(
            "select p.id, s.youtube_url, s.content_type, p.created_at, p.folder_id, p.tiktok_account from profiles p "
            "join profile_schedules s on s.profile_id = p.id where p.deleted_at is null and s.enabled = 1"):
        if folder != 2 or pid in chet or pid >= 398 or pid in loai_tn: continue
        if pid not in fl or fl[pid] > FL_TOI_DA: continue
        try: tuoi = (now - datetime.fromisoformat(str(tao)[:19].replace("T", " "))).days
        except ValueError: tuoi = 99
        if tuoi < TUOI_TOI_THIEU: continue
        h = khoa_kenh(url)
        cd = cd_kenh.get(h, "chua ro")
        cid = cid_theo_h.get(h)
        lo_mat = bool(cid and gm.get(cid) and gm[cid]["mat"] >= loc_giau_mat.NGUONG_MAT)
        nhom = "A lo mat" if lo_mat else ("B chu de yeu" if cd in CD_YEU else None)
        if nhom: ung.append(dict(pid=pid, tiktok=ten_tt(tiktok), kenh_cu=h, chu_de_cu=cd, fl=fl[pid], tuoi=tuoi, nhom=nhom, ct=ct))
    # kenh thay: kho da duyet, ap luat Short (>=30) va khong chia phan, tieng Anh
    kho = [k for k in kho_kenh.da_duyet() if (k.get("so_shorts_mau") or 0) >= 30 and (k.get("en") or 0) >= 0.9 and not k.get("hindi")]
    theo = {}
    for k in kho: theo.setdefault(k["chu_de"], []).append(k)
    print("Kho kenh dung duoc theo chu de:", {cd: len(v) for cd, v in sorted(theo.items(), key=lambda x: -len(x[1]))})
    # thu tu uu tien: xen ke chu de THU (co kenh) va chu de THANG
    hang = []
    for i in range(30):
        for ds in (cd_thu, CD_THANG):
            kha = [cd for cd in ds if theo.get(cd)]
            if kha: hang.append(kha[i % len(kha)])
    ung.sort(key=lambda x: (x["nhom"], x["fl"]))
    xong, bo_nhom = [], 0
    for u in ung:
        cd_moi = next((cd for cd in hang if theo.get(cd)), None)
        if not cd_moi: bo_nhom += 1; continue
        hang.remove(cd_moi)
        k = theo[cd_moi].pop(0)
        xong.append({**u, "chu_de_moi": cd_moi, "kenh_moi": t.link(k), "ten_kenh_moi": k.get("ten"), "sub": k.get("sub"), "shorts": k.get("so_shorts_mau")})
    json.dump(xong, open(OUT + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(OUT + ".md", "w", encoding="utf-8") as f:
        f.write(f"# De xuat chuyen nick 06/12 (CHUA LAM GI) — {len(xong)} nick, con {bo_nhom} nick het kenh thay\n\n")
        f.write("Luu y: ten/@/bio TikTok cua nick van theo chu de cu → can Phong Ho so doi sau khi doi kenh; hang cho cu phai clear + kiem = 0 (bai hoc 28/11); sau nap phai luu lai contentType='short' (bai hoc 02/12).\n\n")
        f.write("| nick | nhom | fl | tuoi | kenh cu (chu de) | → kenh moi (chu de) | sub | shorts |\n|---|---|---|---|---|---|---|---|\n")
        for x in xong:
            f.write(f"| {x['pid']} {x['tiktok'] or ''} | {x['nhom']} | {x['fl']} | {x['tuoi']}n | {x['kenh_cu']} ({x['chu_de_cu']}) | {x['kenh_moi'].split('youtube.com/')[-1]} ({x['chu_de_moi']}) | {x['sub']} | {x['shorts']} |\n")
    from collections import Counter
    print("Ung vien:", len(ung), Counter(u["nhom"] for u in ung), "| co kenh thay:", len(xong), "| het kenh:", bo_nhom)
    print("Sang chu de:", Counter(x["chu_de_moi"] for x in xong))


if __name__ == "__main__":
    main()
