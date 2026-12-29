"""Thu canh_beta khong dung app. py -X utf8 scripts/test_canh_beta.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_beta as k
D = k.NGAY; N = 100 * D
def b(i, tuoi, play=100, **z): return {"awemeId": str(i), "createTime": N - tuoi * D, "play": play, "like": 1, "isTop": False, "isPrivate": False, "isDelete": False, **z}
cu = {"1": {"luc": N - 2 * D}, "2": {"luc": N - 3 * D}, "9": {"luc": N - 40 * D}, "5": {"luc": N - 2 * D, "mat": "2026-12-28"}}
bai = [b(1, 2), b(3, 1), b(4, 20)]
assert k.mat_bai(cu, bai, N) == ["2"]                                    # 9 cu hon phan doc duoc, 5 da bao roi
assert k.mat_bai(cu, [b(1, 2, isPrivate=True), b(2, 3), b(4, 20)], N) == ["1"]
assert k.mat_bai(cu, [b(1, 2), b(2, 3), b(8, 60, isTop=True), b(4, 20)], N) == []   # bai ghim cu khong lam lech moc
assert k.view_tut([b(i, 2, 100) for i in range(3)] + [b(9, 5, 1000)] * 3 + [b(8, .5, 9)], N) == (100, 1000)
assert k.view_tut([b(1, 2)], N) == (None, None)
T = "Tải"; loi = "❌ Không thể tải video — x"
assert k.loi_dang([("1", "failed", loi, "A #x"), ("2", "success", "", "A")]) == []
assert [a for a, _ in k.loi_dang([("1", "failed", loi, "A"), ("2", "failed", loi, "B")])] == ["loi"]
assert [a for a, _ in k.loi_dang([("1", "failed", "x [code 21]", "A")])] == ["chan"]
assert k.loi_dang([("1", "failed", "x [code 21]", "A"), ("2", "success", "", "B")]) == []
h = ["00ff00ff00ff00ff"] * 8
assert k.giong(h, h) and not k.giong(h, ["ff00ff00ff00ff00"] * 8) and not k.giong([None] * 6 + h[:2], h)
assert k.la_trung({"awemeId": "5", "groupId": "4"}) and not k.la_trung({"awemeId": "5", "groupId": "5"}) and not k.la_trung({"awemeId": "5"})
assert [k.muc_kenh(*x) for x in ((2, 1), (3, 2), (5, 0), (20, 2), (24, 19), (5, 1))] == ["chua", "cao", "thap", "vua", "cao", "vua"]
assert k.ten_kenh("https://www.youtube.com/@A-b.c/shorts") == "@A-b.c" and k.ten_kenh(None) == "" and k.ten_kenh("https://www.youtube.com/channel/UC1") == ""
so = {"1": {"a": {"kenh": "@X", "trung": True, "giay": 70}, "b": {"kenh": "@x", "trung": False, "giay": 20}, "c": {"trung": True, "giay": 9}, "d": {"kenh": "@X", "view": 3}}, "2": {"e": {"kenh": "@Y", "trung": True, "giay": 5}}}
assert k.bang_kenh(so, [1]) == [{"pid": 1, "kenh": "@X", "bai": 2, "trung": 1, "dai": 1, "dai_trung": 1, "muc": "chua"}]
z = [{"pid": 1, "kenh": "@X", "muc": "cao", "trung": 3, "bai": 5}, {"pid": 1, "kenh": "@Z", "muc": "cao", "trung": 3, "bai": 5}]; r = [{"pid": 1, "y": []}]
k.danh_dau_kenh(z, r, {1: "https://www.youtube.com/@x/shorts"}); assert z[0].get("dang") and "dang" not in z[1] and len(r[0]["y"]) == 1
print("test_canh_beta: DAT")
