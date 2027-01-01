"""Thu key_beta: cham diem doi thu, cham bai test. Khong goi mang. py -X utf8 scripts/test_key_beta.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import key_beta as k
N = time.time(); KEY = dict(ma="a", nhom="n", ten="t", q="q", tag="g")
def kenh(dai, ngan=(), fl=5000, ngon="en", tuoi=10):
    return dict(fl=fl, ngon=ngon, luc=N, bai=[[f"d{i}", 90, v, N - tuoi * 86400, "x #a", ["a"]] for i, v in enumerate(dai)] + [[f"n{i}", 20, v, N - tuoi * 86400, "x", []] for i, v in enumerate(ngan)])
def tom(ks, yt=None, nha=()): return k._tom_key(KEY, list(ks), ks, yt, list(nha))

x = tom({f"u{i}": kenh([20000, 30000, 150000]) for i in range(4)})
assert (x["du"], x["khoe"], x["kenh_nho"], x["muc"], x["diem"]) == (4, 4, 4, "test", 100) and x["thieu"] == ["YouTube Mỹ", "số nhà mình"], x
x = tom({f"u{i}": kenh([10, 20, 9_000_000]) for i in range(4)})          # 1 bai no khong lam kenh thanh khoe
assert x["khoe"] == 0 and x["muc"] != "test", x
x = tom({f"u{i}": kenh([20000] * 3) for i in range(3)}); assert x["muc"] == "chua", x      # duoi 4 doi thu: khong cham
x = tom({f"u{i}": kenh([20000] * 3, ngon="vi") for i in range(5)}); assert x["bo_ngon"] == 5 and x["du"] == 0, x
x = tom({f"u{i}": kenh([20000] * 3, tuoi=200) for i in range(5)}); assert x["du"] == 0, x   # bai qua cu
x = tom({f"u{i}": kenh([500] * 3, [900] * 3) for i in range(5)}, {"video": []}, [["p", 3, 100, 200]] * 5); assert x["muc"] == "bo" and x["diem"] == 0 and x["dai_hon"] == 0 and not x["thieu"], x
print("test_key_beta: DAT")
assert k._so_dai(kenh([1] * 4, [1] * 5)) == 4 and k._so_dai(kenh([1] * 4, tuoi=150)) == 0 and k._so_dai(None) == 0
print("so bai dai: DAT")

# 01/01: het han muc Gemini tuan → hoan viet cach lam, KHONG lam ca task soi key bao loi; SystemExit khac van phai noi len
import tempfile, antigravity as ag, gemini_youtube as g, luot_youtube as ly
with tempfile.TemporaryDirectory() as tm:
    k.KHO, k.KQ, k.SOI, k.CACH = tm, *(os.path.join(tm, x) for x in ("kq.json", "soi.json", "cach.json"))
    k.ghi(k.KQ, {"key": [dict(ma=m, ten=m, muc="test", diem=60) for m in ("a", "b")]})
    k.ghi(k.SOI, {m: {"yt": {"video": [dict(id="v", ten="x", view=90000, giay=90, sub=10)]}} for m in ("a", "b")})
    goi = []
    def dung(*a, **b): goi.append(1); sys.exit("het han muc")
    ly.xem = lambda *a, **b: {"da_xem_duoc": True, "tra_loi": "DUNG"}; g.gemini_goi = dung
    ag.han = lambda: .01
    k.viet_cach(); assert len(goi) == 1 and not os.path.exists(k.CACH), goi
    for con in (.9, None):
        ag.han = lambda: con
        try: k.viet_cach()
        except SystemExit: pass
        else: raise AssertionError("nuot mat loi khac")
print("het han muc Gemini: DAT")