# -*- coding: utf-8 -*-
"""06/12: HOAN TAC tran 1 phut (tran_1p.py) -> tra cau hinh cat khuc cu tu data/sao_luu/cfg_tran_1p_0612.json.
5 nick vua doi kenh (75,149,167,289,307) khong co ban cu dung -> dat 3p/3p. Ne +-15' gio dang."""
import json, os, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
from mcp import may
import tran_1p as t
SPLIT = ["splitEnabled", "splitMode", "splitPartCount", "splitOverMinutes", "splitPartMinutes", "forceMinDuration", "splitRandomOne"]
sao = json.load(open(os.path.join(DA, "data/sao_luu/cfg_tran_1p_0612.json"), encoding="utf-8"))
moi = {"splitEnabled": True, "splitMode": "minutes", "splitOverMinutes": 3, "splitPartMinutes": 3.0, "splitRandomOne": True}
hang = [int(p) for p in sao] + [75, 149, 167, 289, 307]; hang = list(dict.fromkeys(hang)); xong = 0
while hang:
    pid = hang.pop(0)
    if t.gan_gio(t.slots(pid)):
        if not hang: time.sleep(60)
        hang.append(pid); continue
    cfg = may.json_tool("schedule_get", {"profile": pid})["config"]
    cu = moi if pid in (75, 149, 167, 289, 307) else {k: sao[str(pid)][k] for k in SPLIT if sao[str(pid)].get(k) is not None}
    pl = {k: cfg[k] for k in t.NHAN if k in cfg}; pl.update(cu); pl["profile"] = pid
    may.json_tool("schedule_save", pl); time.sleep(0.2); xong += 1
    if xong % 50 == 0: print("...", xong, flush=True)
print("xong", xong)
