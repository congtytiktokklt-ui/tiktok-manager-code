"""23/12: so loi hoi cu ("dat": true, diem 8 viet san lam mau) voi loi hoi khong goi y dap an, tren kenh da biet tot/xau.
    py -X utf8 scripts/thu_prompt_gemini_2312.py [so_moi_nhom]     (chi doc, ghi data/gemini_yt/kiem_dinh/prompt_2312.json)"""
import collections, json, os, random, sys
import gemini_youtube as g
MODEL = "gemini-3.5-flash-lite"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 14
da = json.load(open(g.DA_XEM, encoding="utf-8"))
bo = json.load(open(os.path.join(g.DA, "data", "kho_kenh_duyet.json"), encoding="utf-8"))["bo"]
def vid(x): return (x.get("videos") or [{}])[-1].get("url")
manh = {c: x["gemini4"] for c, x in da.items() if x.get("gemini4")}
xau = [c for c, x in da.items() if vid(x) and ((manh.get(c) or {}).get("dat") is False or "Claude" in str(bo.get(c) or ""))]
tot = [c for c in manh if manh[c].get("dat") and c not in bo and vid(da[c])]
r = random.Random(2312); r.shuffle(xau); r.shuffle(tot)
goc = g.gemini_goi
MOI = [('{"dat": true, "diem_tiem_nang_fl": 8,', '{"dat": <true or false>, "diem_tiem_nang_fl": <0-10>,')]
def chay(url, kieu):
    def goi(parts, **k):
        p = [dict(x) for x in parts]
        if kieu == "moi":
            for a, b in MOI:
                assert a in p[-1]["text"]; p[-1]["text"] = p[-1]["text"].replace(a, b)
            p[-1]["text"] += "\nFirst list what could be a hard-reject reason, then decide. Do not assume the video is fine."
        return goc(p, model=MODEL, **k)
    g.gemini_goi = goi
    try: x = g.xem_video(url, "soat_kenh")
    finally: g.gemini_goi = goc
    return {"loai": g.gemini4_loai(x) if x.get("dat") is not None else None, "diem": x.get("diem_tiem_nang_fl"), "ly_do": str(x.get("ly_do") or x.get("loi"))[:120]}
kq = []
for nhan, ds in (("xau", xau[:n]), ("tot", tot[:n])):
    for c in ds:
        kq.append({"nhom": nhan, "handle": da[c]["handle"], **{k: chay(vid(da[c]), k) for k in ("cu", "moi")}})
        print(nhan, da[c]["handle"], kq[-1]["cu"]["loai"], kq[-1]["moi"]["loai"], kq[-1]["moi"]["diem"], flush=True)
json.dump(kq, open(os.path.join(g.OUT, "kiem_dinh", "prompt_2312.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k in ("cu", "moi"):
    for nhan in ("xau", "tot"):
        print(k, nhan, collections.Counter(str(x[k]["loai"]) for x in kq if x["nhom"] == nhan), collections.Counter(x[k]["diem"] for x in kq if x["nhom"] == nhan))
