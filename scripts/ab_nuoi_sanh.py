"""So sanh A/B nuoi profile — CHI DOC (DB mode=ro). Khong mo profile, khong ghi app.
Chay: py -X utf8 scripts/ab_nuoi_sanh.py
A = nuoi, B = khong nuoi (data/ab_nuoi.json). Chi tinh tren nick DA login du (cong bang),
vi nick chua login thi chua chay gi -> khong noi len gi ve nuoi.
"""
import json, os, sqlite3, datetime as dt

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = __import__("db_app").DB.replace(chr(92), "/")
TEP = os.path.join(DA, "data", "ab_nuoi.json")

if not os.path.exists(TEP):
    print("Chua co data/ab_nuoi.json -> thi nghiem chua bat dau."); raise SystemExit(0)
cfg = json.load(open(TEP, encoding="utf-8"))
A = [int(x) for x in cfg["nhom"]["A"]]
B = [int(x) for x in cfg["nhom"]["B"]]
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def _in(ids):
    return "(" + ",".join("?" * len(ids)) + ")", list(ids)


def login_du_set(ids):
    """Tap id login du: sec_uid + cookie + uniqueId deu khac rong."""
    if not ids: return set()
    ph, args = _in(ids)
    rows = c.execute(f"select id, sec_uid, cookie, tiktok_account from profiles where id in {ph} and deleted_at is null", args).fetchall()
    out = set()
    for pid, sec, ck, ta in rows:
        if not sec or not str(sec).strip(): continue
        if not ck or str(ck).strip() in ("", "[]"): continue
        try:
            uid = (((json.loads(ta) if ta else {}) or {}).get("user") or {}).get("uniqueId") or ""
        except Exception:
            uid = ""
        if uid and str(uid).strip():
            out.add(pid)
    return out


def con_trong_app(ids):
    if not ids: return set()
    ph, args = _in(ids)
    return {r[0] for r in c.execute(f"select id from profiles where id in {ph} and deleted_at is null", args).fetchall()}


def co_lich(ids):
    if not ids: return set()
    ph, args = _in(ids)
    return {r[0] for r in c.execute(f"select distinct profile_id from profile_schedules where enabled=1 and profile_id in {ph}", args).fetchall()}


def bai_dang(ids, tu_ngay):
    if not ids: return 0, 0, set()
    ph, args = _in(ids)
    rows = c.execute(f"select profile_id, result from post_history where profile_id in {ph} and posted_at >= ?", args + [tu_ngay]).fetchall()
    tong = len(rows); ok = sum(1 for _, r in rows if r == "success")
    co_bai = {pid for pid, _ in rows}
    return tong, ok, co_bai


tu = (dt.date.today() - dt.timedelta(days=14)).isoformat() + "T00:00:00"
ket = {}


def bao(ten, ids):
    con = con_trong_app(ids)
    ld = login_du_set(ids)
    lich = co_lich(ids)
    tong, ok, cobai = bai_dang(ids, tu)
    # chi so tren nick DA login du (cong bang)
    base = len(ld) or 0
    per = (tong / base) if base else 0
    songsot = (len(con) / len(ids) * 100) if ids else 0
    print(f"\n[{ten}] tong phan nhom: {len(ids)}")
    print(f"  con trong app (chua bi xoa): {len(con)}/{len(ids)} ({songsot:.0f}%)")
    print(f"  login du: {len(ld)}")
    print(f"  dang bat lich: {len(lich)}")
    print(f"  co dang bai (14 ngay): {len(cobai)} nick")
    print(f"  bai dang 14 ngay: {tong}, OK {ok}" + (f" ({ok/tong*100:.1f}%)" if tong else ""))
    print(f"  bai/nick (tren {base} nick login du): {per:.1f}")
    ket[ten] = dict(nhom=len(ids), con=len(con), login=len(ld), lich=len(lich),
                    cobai=len(cobai), bai=tong, ok=ok, per=round(per, 1), songsot=round(songsot, 1))


print("=== SO SANH A/B NUOI PROFILE ===")
print("bat dau:", cfg.get("bat_dau_ngay"), "| bat_dau_id:", cfg.get("bat_dau_id"), "| cap nhat:", cfg.get("cap_nhat"))
bao("A = NUOI", A)
bao("B = KHONG NUOI", B)

print("\n=== NHAN XET ===")
a = ket["A = NUOI"]; b = ket["B = KHONG NUOI"]
if a["login"] < 10 or b["login"] < 10:
    print(f"MAU CON NHO (A login {a['login']}, B login {b['login']}; can >=10 moi nhom) -> CHUA ket luan, nen cho them nick/ngay.")
else:
    print(f"Ti le con song (chua bi xoa): A {a['songsot']:.0f}% | B {b['songsot']:.0f}%")
    print(f"Ti le login thanh cong: A {a['login']}/{a['nhom']} | B {b['login']}/{b['nhom']}")
    print(f"Bai/nick (tren nick login du): A {a['per']} | B {b['per']}")
    print(f"% dang thanh cong: A {(a['ok']/a['bai']*100 if a['bai'] else 0):.1f}% | B {(b['ok']/b['bai']*100 if b['bai'] else 0):.1f}%")
    # goi y don gian: so bai/nick lech >20% thi coi la khac biet dang ke
    if a["per"] and b["per"]:
        lech = (a["per"] - b["per"]) / max(a["per"], b["per"]) * 100
        if abs(lech) < 10:
            print(">> KET LUAN SO BO: A va B GAN NHU NHAU -> nuoi khong tao khac biet ro -> co the BO NUOI de tiet kiem.")
        elif lech > 0:
            print(f">> KET LUAN SO BO: nhom NUOI tot hon ~{lech:.0f}% (bai/nick) -> nen GIU nuoi.")
        else:
            print(f">> KET LUAN SO BO: nhom KHONG nuoi lai tot hon ~{-lech:.0f}% -> BO nuoi.")

print("\nJSON:", json.dumps(ket, ensure_ascii=False))
c.close()
