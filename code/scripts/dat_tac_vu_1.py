"""Tao/cap nhat DUNG 1 task trong tac_vu_cum.json (khong dung cac task khac). THU mac dinh.
    py -X utf8 scripts/dat_tac_vu_1.py "cuu proxy ytb" --that"""
import json, os, sys
import vao_cum as v
t = next(x for x in json.load(open(os.path.join(v.S, "tac_vu_cum.json"), encoding="utf-8"))["ds"] if x["ten"] == sys.argv[1])
if "--that" not in sys.argv: print("THỬ:", t); raise SystemExit
r = v.ps(v.lenh_tao_task(t, v.cum.so_may(v.cum.may_nay()["ma_may"]), *v.tim_py()))
print("OK" if "ok" in r.stdout else "LỖI " + r.stderr.strip()[:300], v.TIEN_TO + t["ten"])
