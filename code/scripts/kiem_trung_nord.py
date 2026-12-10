"""Doi chieu server Nord trung voi may khac (CHI DOC). Dung sau `trao_doi_may.py`.
    py -X utf8 scripts/kiem_trung_nord.py              # tom tat
    py -X utf8 scripts/kiem_trung_nord.py --chi-tiet   # + liet ke profile dang dung host trung
Khong in user/pass/mat khau. Chi doc DB (mode=ro) + data/server_may_khac.json.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import db_app  # noqa: E402

TEP = os.path.join(os.path.dirname(S), "data", "server_may_khac.json")


def co_at(tk) -> bool:
    if not tk: return False
    try: return bool((json.loads(tk).get("user") or {}).get("uniqueId"))
    except Exception: return False


def main() -> int:
    if not os.path.exists(TEP):
        print("Chua co data/server_may_khac.json — chay: py -X utf8 scripts/trao_doi_may.py"); return 1
    with open(TEP, encoding="utf-8") as f: may_khac = json.load(f)
    c = db_app.ket_noi()
    rows = c.execute("""select p.id, p.name, coalesce(f.name,''), p.proxy_host, p.tiktok_account, p.deleted_at
                        from profiles p left join folders f on f.id = p.folder_id""").fetchall()
    if "--id-chua-dang-nhap" in sys.argv or "--id-da-dang-nhap" in sys.argv or "--id-tat-ca" in sys.argv:
        hs = {str(h).lower() for hosts in may_khac.values() for h in hosts}
        trung = [r for r in rows if (r[3] or "").lower() in hs and not r[5]]
        if "--id-tat-ca" not in sys.argv:
            muon = "--id-da-dang-nhap" in sys.argv
            trung = [r for r in trung if co_at(r[4]) == muon]
        print(",".join(str(r[0]) for r in sorted(trung, key=lambda x: x[0])))
        return 0
    for ma, hosts in sorted(may_khac.items()):
        hs = {str(h).lower() for h in hosts}
        trung = [r for r in rows if (r[3] or "").lower() in hs]
        song = [r for r in trung if not r[5]]
        chet = [r for r in trung if r[5]]
        dang_nhap = [r for r in song if co_at(r[4])]
        print(f"{ma}: {len(hs)} host | may nay dung trung {len(trung)} profile "
              f"(đang sống {len(song)}, đã xoá {len(chet)}; đã đăng nhập {len(dang_nhap)})")
        if song:
            dem = Counter(r[2] or "(không folder)" for r in song)
            print("  Folder:", ", ".join(f"{k} {v}" for k, v in dem.most_common()))
        if "--chi-tiet" in sys.argv and song:
            for pid, ten, fol, host, tk, _ in sorted(song, key=lambda x: x[0])[:50]:
                print(f"  #{pid} {ten} | {fol} | {host.split('.')[0]} | {'đã đăng nhập' if co_at(tk) else 'chưa đăng nhập'}")
            if len(song) > 50: print(f"  ... còn {len(song) - 50} profile")
    return 0


if __name__ == "__main__":
    sys.exit(main())
