"""Thu kiem_soat.gop: ngach tut / tot / nho 1 nick / it nick / doi kenh. Khong doc may. py -X utf8 scripts/test_kiem_soat.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kiem_soat as k
def ky(tut=True):
    r = [[i, 1.0 if i % 2 else 2.0, 1.0, "nen", f"@n{i}"] for i in range(60)] + [[100 + i, 2.0, .5, "nen", f"@m{i}"] for i in range(20)]
    r += [[200 + i, 0.5, 5.0 if tut else .5, "tut", f"@t{i}"] for i in range(10)] + [[300 + i, 8.0, 3.0, "tot", f"@g{i}"] for i in range(10)]
    r += [[400 + i, 90.0 if not i else 3.5, 3.0, "sao", f"@s{i}"] for i in range(8)] + [[500 + i, 9.0, 1.0, "nho", f"@h{i}"] for i in range(5)]
    return r + [[600 + i, .1, None, "moi", f"@k{i}"] for i in range(10)]       # vua doi kenh: khong co so tuan truoc
def may(*tut, ma="M1"): return {"ma": ma, "ky": [[f"2026-12-{25 - i}", ky(t)] for i, t in enumerate(tut)], "view": {}, "beta": [{"pid": 1, "bai": 3, "dai": 0}]}
def loai(g): return {x["ten"]: x["loai"] for x in g["ngach"]}
g = k.gop([may(True, True, False)]); L = loai(g); b = {x["ten"]: x for x in g["ngach"]}
assert (L["tut"], L["tot"], L["nho"], L["moi"]) == ("tut", "manh", "it_so", "yeu"), L
assert b["tut"]["xuong"] == 10 and b["tut"]["len"] == 0 and b["sao"]["mot_nick"] >= 60 and b["moi"]["so"] == 0 and len(b["tut"]["roi"]) == 3, b
assert loai(k.gop([may(True, False, False)]))["tut"] != "tut"      # moi 1 ngay: chua bao tut
g = k.gop([may(True, True, True), None, may(True, True, True, ma="M2")]); assert g["nick"] == 246 and set(g["may"]) == {"M1", "M2"} and g["beta"][1]["may"] == "M2"
assert k.gop([None]) == {"may": {}, "ngach": [], "beta": []}
print("test_kiem_soat: DAT")
