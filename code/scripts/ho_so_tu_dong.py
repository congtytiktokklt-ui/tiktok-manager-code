"""PHONG HO SO TU DONG (12/12/2026) — thay nhan vien AI "doi-ho-so-nick-moi" (ton ~1,5-2 trieu token Claude/may/ngay).
Nguoi dung duyet: "doi viec dat ten/bio sang DeepSeek". Chay bang Windows task moi chieu, KHONG ton luot Claude.

  py -X utf8 scripts/ho_so_tu_dong.py           # THU: kiem lan truoc + de xuat lo moi (in ra, khong ghi, khong goi DeepSeek)
  py -X utf8 scripts/ho_so_tu_dong.py --ten     # THU co goi DeepSeek dat ten (in bang, khong chay doi)
  py -X utf8 scripts/ho_so_tu_dong.py --that    # lam that: dat ten (DeepSeek) → data/doi_ho_so_<ddmm>.tsv → chay nen doi_hang_loat.py

Luat (giu nguyen nhu task AI cu, data/luu_tru/tac_vu_ai/cu_1212/doi-ho-so-nick-moi.md):
1. Kiem lan truoc: ket qua data/doi_ho_so_*.ket_qua.jsonl 3 ngay. Viec nen lan truoc con chay (log ghi trong 15 phut) → dung.
2. Lam lai nick hong (chua dung tren DB); hong >= 2 lan → bo, ghi data/ho_so_tu_dong/bo.json.
3. Lo moi: dang nhap >= 24h, co kenh, chua doi @/ten (cung cach tinh voi dem_ho_so.py), khong phai acc da ban. Toi da 40/lan.
4. Ten: tieng Anh tu nhien kieu My theo CHU DE, KHONG ten nguoi, KHONG tu rieng/thuong hieu cua kenh nguon (chong mao danh,
   #13 bi BAN 09/12), Ten <= 30, @ 2-24 [a-z0-9_.] khong ket thuc '.', bio <= 80. Ten vi pham → bo nick khoi lo (lan sau dat lai).
Ket qua tom tat: data/ho_so_tu_dong/lan_chay.jsonl (1 dong/lan) — web/goi so doc.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request

SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8")
import db_app  # noqa: E402

OUT = os.path.join(DA, "data", "ho_so_tu_dong")
NGAY = 86400
TOI_DA = 40
TU_CHUNG = {"the", "and", "for", "with", "clips", "shorts", "daily", "official", "channel", "videos", "video", "world", "tv",
            "news", "best", "top", "fun", "life", "story", "stories", "zone", "hub", "time", "show", "real", "how", "make",
            "build", "builds", "tips", "made", "home", "wild", "tiny", "little", "big", "farm", "food", "cook", "cooking"}
TEN_NGUOI = {"tony", "elle", "rosie", "fran", "john", "mike", "sam", "alex", "emma", "jack", "anna", "tom", "chris", "kate",
             "david", "james", "sarah", "lisa", "mark", "paul", "nick", "ben", "max", "leo", "mia", "zoe", "lily", "ella"}


def _j(p, mac=None):
    try:
        with open(p, encoding="utf-8-sig") as f: return json.load(f)
    except (OSError, ValueError): return mac


def doc_db():
    c = sqlite3.connect(f"file:{db_app.DB.replace(chr(92), '/')}?mode=ro", uri=True)
    link = {p for p, u in c.execute("select profile_id, youtube_url from profile_schedules") if (u or "").strip()}
    ps = {}
    for pid, f, ta, tao in c.execute("select id, folder_id, tiktok_account, created_at from profiles where deleted_at is null"):
        try: u = json.loads(ta or "{}").get("user") or {}
        except ValueError: u = {}
        ps[pid] = {"folder": f, "u": u, "tao": tao, "link": pid in link}
    return ps


def da_doi(u: dict) -> bool:
    """Cung cach tinh voi dem_ho_so.py: doi @ hoac doi ten sau luc tao acc >= 1 ngay."""
    uid, tao, nick = u.get("uniqueId") or "", u.get("createTime") or 0, u.get("nickName") or ""
    chu = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())  # noqa: E731
    d_at = bool(tao) and (u.get("uniqueIdModifyTime") or 0) > tao + NGAY
    d_ten = ((u.get("nickNameModifyTime") or 0) > tao + NGAY and nick.strip().lower() != uid.lower()) if tao else (bool(chu(nick)) and chu(nick) != chu(uid))
    return d_at or d_ten


def kiem_lan_truoc(ps: dict) -> dict:
    """{'dung':[pid], 'hong':{pid: so_lan}, 'dang_chay': bool, 'tep': [...]}"""
    moc = time.time() - 3 * NGAY
    tep = [p for p in glob.glob(os.path.join(DA, "data", "doi_ho_so_*.ket_qua.jsonl")) if os.path.getmtime(p) >= moc]
    dang_chay = any(time.time() - os.path.getmtime(p) < 900 for p in glob.glob(os.path.join(DA, "nhat_ky", "doi_ho_so_*.log")))
    kq = {}
    for p in sorted(tep, key=os.path.getmtime):
        for l in open(p, encoding="utf-8"):
            try: x = json.loads(l)
            except ValueError: continue
            pid = x.get("profile_id")
            if pid is None: continue
            o = kq.setdefault(pid, {"lan_hong": 0, "ok": False, "user": x.get("username")})
            if x.get("ok"): o["ok"] = True
            else: o["lan_hong"] += 1
    dung, hong = [], {}
    for pid, o in kq.items():
        u = (ps.get(pid) or {}).get("u") or {}
        if o["ok"] or da_doi(u): dung.append(pid)
        else: hong[pid] = o["lan_hong"]
    return {"dung": dung, "hong": hong, "dang_chay": dang_chay, "tep": [os.path.basename(p) for p in tep]}


def chon_lo(ps: dict, hong: dict) -> tuple[list[int], list[int]]:
    ban = set()
    for k in ("data/da_ban.json",):
        d = _j(os.path.join(DA, k), {})
        ban |= {int(x) for x in (d.get("pid") or d.get("ds") or d if isinstance(d, (list, dict)) else []) if str(x).isdigit()}
    bo = set(map(int, (_j(os.path.join(OUT, "bo.json"), {}) or {}).keys()))
    tu_id = int((_j(os.path.join(DA, "data", "cau_hinh.json"), {}) or {}).get("ho_so_tu_dong_tu_id") or 0)   # moi may: chi doi nick id >= (M2: bo nick cu/dien thoai)
    lam_lai = [p for p, n in hong.items() if n < 2 and p not in ban and p not in bo and ps.get(p) and ps[p]["folder"] == 2]
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).isoformat()
    moi = sorted(p for p, x in ps.items() if p >= tu_id and x["folder"] == 2 and x["u"].get("uniqueId") and x["link"] and (x["tao"] or "") < moc
                 and (x["tao"] or "") >= "2026-11-25" and not da_doi(x["u"]) and p not in ban and p not in bo and p not in hong)
    return lam_lai[:TOI_DA], moi[:max(0, TOI_DA - len(lam_lai))]


def thong_tin_kenh(pids: list[int]) -> dict:
    kn = {x.get("profile_id"): x for x in (_j(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}).get("phan_cong", [])}
    cd = {}
    try:
        import web_do
        for p, rs in web_do.kho_video().items():
            r = max(rs, key=lambda x: x.get("ngay") or "")
            if r.get("chu_de"): cd[p] = r["chu_de"]
    except Exception: pass
    return {p: {"chu_de": cd.get(p) or (kn.get(p) or {}).get("chu_de") or "", "ten_kenh": (kn.get(p) or {}).get("ten_kenh") or "",
                "kenh": (kn.get(p) or {}).get("kenh") or ""} for p in pids}


def _deepseek(prompt: str) -> str:
    c = db_app.ket_noi()
    cf = dict(c.execute("select key, value from config where key in ('deepseek_api_token','deepseek_model')").fetchall())
    if not cf.get("deepseek_api_token"): raise RuntimeError("App chưa có DeepSeek token")
    body = json.dumps({"model": cf.get("deepseek_model") or "deepseek-chat", "temperature": 1.1, "response_format": {"type": "json_object"},
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    rq = urllib.request.Request("https://api.deepseek.com/chat/completions", data=body, method="POST",
                                headers={"Content-Type": "application/json", "Authorization": "Bearer " + cf["deepseek_api_token"]})
    with urllib.request.urlopen(rq, timeout=180) as r: return json.loads(r.read())["choices"][0]["message"]["content"]


def tu_rieng(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", (s or "").lower()) if w not in TU_CHUNG}


def hop_le(x: dict, tt: dict, da_dung: set) -> str:
    ten, at, bio = (x.get("ten") or "").strip(), (x.get("username") or "").strip().lower(), (x.get("bio") or "").strip()
    if not (1 <= len(ten) <= 30): return "tên dài"
    if not re.fullmatch(r"[a-z0-9_.]{2,24}", at) or at.endswith("."): return "@ sai dạng"
    if len(bio) > 80: return "bio dài"
    if at in da_dung: return "@ trùng"
    if TEN_NGUOI & set(re.findall(r"[a-z]+", (ten + " " + at).lower())): return "có tên người"
    rieng = tu_rieng(tt.get("ten_kenh", "")) | tu_rieng(tt.get("kenh", "").lstrip("@"))
    if any(w in (ten + at).lower().replace(" ", "") for w in rieng): return "dính từ của kênh nguồn"
    return ""


def dat_ten(pids: list[int], tt: dict, da_dung: set) -> tuple[list[dict], dict]:
    ds = [{"pid": p, "chu_de": tt[p]["chu_de"] or "general entertainment", "kenh_nguon_KHONG_DUNG_TU": tt[p]["ten_kenh"]} for p in pids]
    prompt = ("You name new TikTok accounts for a US audience. For EACH item create a natural American-English brand-style display name, "
              "a username and a short bio that fit the topic. Rules: display name <= 30 chars; username 6-20 chars of a-z 0-9 _ . (not ending with '.'); "
              "bio <= 70 chars, no hashtags, max 1 emoji. Give a concrete reason to come back: name a recurring format and what "
              "the viewer will learn, solve or discover. No posting promises, follow requests, prizes or vague hype. "
              "NO person names (no Tony, Elle, Sam...); NEVER use any word or brand from "
              "'kenh_nguon_KHONG_DUNG_TU' and never a lightly changed version of it — only generic words of the topic; every name must be a different "
              "style (no repeated patterns like '... Clips' for all). Return JSON {\"ds\":[{\"pid\":..,\"ten\":..,\"username\":..,\"bio\":..}]}.\n"
              + json.dumps(ds, ensure_ascii=False))
    ra = json.loads(_deepseek(prompt)).get("ds") or []
    tot, bo = [], {}
    for x in ra:
        try: p = int(x.get("pid"))
        except (TypeError, ValueError): continue
        if p not in tt: continue
        ly = hop_le(x, tt[p], da_dung)
        if ly: bo[p] = ly; continue
        da_dung.add(x["username"].lower()); tot.append({"pid": p, "ten": x["ten"].strip(), "username": x["username"].strip().lower(), "bio": x["bio"].strip()})
    return tot, bo


def main(a: list[str]) -> int:
    that, goi_ten = "--that" in a, "--ten" in a or "--that" in a
    os.makedirs(OUT, exist_ok=True)
    ps = doc_db()
    k = kiem_lan_truoc(ps)
    print(f"Lần trước ({', '.join(k['tep']) or 'không có tệp 3 ngày'}): đúng {len(k['dung'])}, hỏng {len(k['hong'])}"
          + (" — VIỆC NỀN CÒN CHẠY → dừng, không làm lô mới." if k["dang_chay"] else ""))
    ghi = {"luc": time.strftime("%Y-%m-%d %H:%M"), "dung": len(k["dung"]), "hong": len(k["hong"]), "that": that}
    if k["dang_chay"]:
        ghi["dung_vi"] = "viec_nen_con_chay"; _ghi(ghi); return 0
    bo = _j(os.path.join(OUT, "bo.json"), {}) or {}
    for p, n in k["hong"].items():
        if n >= 2 and str(p) not in bo: bo[str(p)] = f"hỏng {n} lần ({time.strftime('%d/%m')})"
    if that: json.dump(bo, open(os.path.join(OUT, "bo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lam_lai, moi = chon_lo(ps, k["hong"])
    ten_den = ten_het_khoa(ps)   # 14/12: nick da doi @/bio, ten bi khoa 7 ngay → du 7 ngay thi doi ten (khong goi DeepSeek)
    pids = [p for p in lam_lai + moi if p not in {x["pid"] for x in ten_den}][:max(0, TOI_DA - len(ten_den))]
    print(f"Lô hôm nay: làm lại {len(lam_lai)} + mới {len(moi)} = {len(pids)} nick (tối đa {TOI_DA}) + đổi tên hết khoá {len(ten_den)}.")
    ghi.update(lam_lai=len(lam_lai), moi=len(moi), ten_het_khoa=len(ten_den))
    if (not pids and not ten_den) or not goi_ten:
        if pids: print("  id:", ", ".join(map(str, pids[:40])), "\n(Chạy thử — thêm --ten để thử đặt tên, --that để làm thật.)")
        _ghi(ghi); return 0
    tot = []
    if pids:
        da_dung = {(x["u"].get("uniqueId") or "").lower() for x in ps.values()}
        try: tot, loai = dat_ten(pids, thong_tin_kenh(pids), da_dung)
        except Exception as loi:
            print("DeepSeek lỗi:", loi); ghi["loi"] = str(loi)[:200]; _ghi(ghi); return 1
        print(f"Đặt tên được {len(tot)}, loại {len(loai)}" + (": " + "; ".join(f"#{p} {l}" for p, l in list(loai.items())[:8]) if loai else ""))
        for x in tot[:6]: print(f"  #{x['pid']}: {x['ten']} | @{x['username']} | {x['bio']}")
        ghi.update(dat_ten=len(tot), loai=len(loai))
    tot += ten_den
    if not that or not tot:
        _ghi(ghi); return 0
    ddmm = time.strftime("%d%m"); tsv = os.path.join(DA, "data", f"doi_ho_so_{ddmm}.tsv")
    if os.path.exists(tsv): tsv = os.path.join(DA, "data", f"doi_ho_so_{ddmm}_{time.strftime('%H%M')}.tsv")
    with open(tsv, "w", encoding="utf-8") as f:
        f.write("Profile\tTên\t@username\tBio\n")
        for x in tot: f.write(f"{x['pid']}\t{x['ten']}\t{x['username']}\t{x['bio']}\n")
    os.makedirs(os.path.join(DA, "nhat_ky"), exist_ok=True)
    log = os.path.join(DA, "nhat_ky", f"doi_ho_so_{ddmm}.log")
    subprocess.Popen([sys.executable, "-X", "utf8", "-u", os.path.join(SC, "doi_hang_loat.py"), tsv, "--luong", "3"], cwd=DA,
                     stdout=open(log, "a", encoding="utf-8"), stderr=subprocess.STDOUT, creationflags=0x08000000)
    print(f"Đã chạy nền đổi hồ sơ {len(tot)} nick → {os.path.relpath(tsv, DA)} (log {os.path.relpath(log, DA)})")
    ghi.update(tep=os.path.basename(tsv)); _ghi(ghi)
    return 0


def ten_het_khoa(ps: dict) -> list[dict]:
    """data/ho_so_tu_dong/ten_cho.json (doi_ho_so ghi khi ten khoa 7 ngay): du 7 ngay, nick con trong folder lam viec,
    ten tren TikTok van khac ten muon → doi lai (giu @/bio da dung, doi_mot chi doi truong con lech)."""
    d = _j(os.path.join(OUT, "ten_cho.json"), {}) or {}
    moc = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    ra = []
    for p, x in d.items():
        p = int(p)
        if (x.get("tu") or "9") > moc or not ps.get(p) or ps[p]["folder"] != 2:
            continue
        if ((ps[p].get("u") or {}).get("nickName") or "").strip() == x["ten"].strip():
            continue
        ra.append({"pid": p, "ten": x["ten"], "username": x["username"], "bio": x["bio"]})
    return ra[:TOI_DA]


def _ghi(d: dict) -> None:
    with open(os.path.join(OUT, "lan_chay.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(d, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
