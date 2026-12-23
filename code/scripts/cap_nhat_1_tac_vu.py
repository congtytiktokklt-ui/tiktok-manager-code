"""Cap nhat DUNG 1 task Windows theo tac_vu_cum.json (vao_cum --tac-vu lam lai tat ca).
    py -X utf8 scripts/cap_nhat_1_tac_vu.py "cuu proxy ytb" [--that]"""
import json, os, sys
import cum, vao_cum as v
sys.stdout.reconfigure(encoding="utf-8")
t = next(x for x in json.load(open(os.path.join(v.S, "tac_vu_cum.json"), encoding="utf-8"))["ds"] if x["ten"] == sys.argv[1])
print(v.TIEN_TO + t["ten"], "|", t["lenh"], "|", t.get("gio"), t.get("moi_phut") or "")
if "--that" in sys.argv:
    r = v.ps(v.lenh_tao_task(t, cum.so_may(cum.may_nay()["ma_may"]), *v.tim_py())); print("OK" if "ok" in r.stdout else "LOI " + r.stderr[:300])
