"""Doi nguon lich dang tat hoac sap lai cung nguon. Mac dinh chi kiem tra."""
import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import db_app
import doi_kenh_1nick as doi
import soi_studio
from mcp import may
from nap_dung import NHAN
from tool_profile import bao_ve_kenh

GOC = Path(__file__).resolve().parents[1]
DATA = GOC / "data"


def can(dieu_kien, ly_do):
    if not dieu_kien:
        raise ValueError(ly_do)


def doc(p):
    return json.loads(p.read_text(encoding="utf-8"))


def lich(p):
    g = may.json_tool("schedule_get", {"profile": p})["config"]
    return {k: g[k] for k in NHAN}


def cho(c, p):
    return [r[0] for r in c.execute("select video_id from channel_videos where profile_id=? "
            "and auto=0 and status='pending' order by sort_seq,published_at,id", (p,))]


def kiem(c, p, cu, doi_kenh, bo_cu=0):
    from tang_bai import TN_FILES, jl
    from hen_bat_lich import con_hop_le
    can(p not in soi_studio.acc_da_ban(c) | soi_studio.acc_beta(c) and not con_hop_le([p]), "ho so khong hop le")
    can(p not in bao_ve_kenh.danh_sach(), "nick bao ve")
    for f in TN_FILES:
        can(not re.search(r'"pid":\s*'+str(p)+r'\b', json.dumps(jl(str(DATA / f), {}))), "thi nghiem")
    can(not soi_studio.sat_gio_dang(cu["timeSlots"], 15), "sat gio dang")
    can(cu["contentType"] == "short" and cu["videoSource"] == "youtube", "khong phai Shorts")
    can(not doi_kenh or not cu["enabled"], "lich da bat")
    can(p not in may.json_tool("browser_running", {})["running"], "dang mo")
    can(lich(p) == cu, "lich da thay doi")
    if doi_kenh:
        can(not c.execute("select 1 from post_history where profile_id=? limit 1", (p,)).fetchone(), "da dang")
        n = len(cho(c, p))
        can(n == bo_cu if bo_cu else n < 30, "hang cho khong khop duyet")
    so = doc(DATA / "kenh_youtube.json")
    e, = [x for x in so["phan_cong"] if str(x.get("profile_id")) == str(p)]
    can(e["kenh"].casefold() in unquote(cu["youtubeUrl"]).casefold().split("/"), "so khong khop app")


def ds_ngan(url):
    can(re.fullmatch(r"https://www.youtube.com/@[\w.\-]+/shorts/?", url), "url khong hop le")
    r = subprocess.run([doi.m.YT, "--flat-playlist", "--no-warnings", "-q", "--print", "id",
                        "--playlist-end", "100", url], capture_output=True, text=True,
                       encoding="utf8", errors="replace", timeout=150)
    can(not re.search(r"HTTP Error 407|Proxy die", r.stderr), "407")
    ids = list(dict.fromkeys(i for i in r.stdout.splitlines() if re.fullmatch(r"[a-zA-Z0-9_-]{11}", i)))
    can(r.returncode == 0 and len(ids) >= 30, "chi doc duoc "+str(len(ids))+" Shorts")
    return ids


def thu(vid):
    can(re.fullmatch(r"[a-zA-Z0-9_-]{11}", vid), "sai id")
    ok, loi = doi.m.thu_tai("https://www.youtube.com/watch?v="+vid)
    if re.search(r"HTTP Error 407|Proxy die", loi):
        raise ValueError("407")
    return ok


def luu(p, g):
    may.json_tool("schedule_save", {"profile": p, **g})
    sau = lich(p)
    lech = [k for k in NHAN if sau[k] != g[k]]
    can(not lech, "sai cau hinh " + str(lech))


def nap(p, g):
    r = may.json_tool("schedule_import_channel", {"profile": p, "contentType": "short"}, timeout=120)
    job = r.get("jobId") or r.get("id")
    for _ in range(12):
        if not job:
            break
        r = may.json_tool("get_job", {"jobId": job, "wait_seconds": 40}, timeout=70)
        if r.get("status") not in ("running", "queued", "pending"):
            break
    else:
        raise ValueError("con job nap")
    sau = lich(p)
    can(sau["enabled"] == g["enabled"] and sau["youtubeUrl"] == g["youtubeUrl"], "lich da thay doi")
    if sau != g:
        luu(p, g)
    can(not r.get("error") and r.get("status") not in ("failed","error"), "loi nap")


def chay(p, ten, kho, k):
    import kho_kenh
    c = db_app.ket_noi()
    cu = lich(p)
    doi_kenh = ten.startswith("@")
    kiem(c, p, cu, doi_kenh, k.bo_cu)
    truoc = cho(c, p)
    g = cu.copy()
    tiep = k.nap_tiep and doi_kenh
    if tiep:
        can(not truoc and cu["youtubeUrl"] == "https://www.youtube.com/"+ten+"/shorts", "nguon hoac hang doi da doi")
    elif doi_kenh:
        can(ten in kho, "khong co trong kho da duyet")
        x = kho[ten]
        g["youtubeUrl"] = "https://www.youtube.com/"+ten+"/shorts"
        can(not truoc or k.bo_cu == len(truoc), "can duyet thay "+str(len(truoc))+" muc cho cu")
    else:
        can(ten in ("newest", "oldest", "popular") and truoc, "sai thu tu")
        g["postOrder"] = ten
    ids = ds_ngan(g["youtubeUrl"])
    dau = ids[-1] if g["postOrder"] == "oldest" else ids[0]
    can(thu(dau), "video mau khong doc duoc")
    print(p, ten, "Shorts", len(ids), "cho cu", len(truoc), "bat", cu["enabled"], "mau", dau, flush=True)
    if not k.that:
        return
    if doi_kenh and not tiep:
        can(ten.lower() not in kho_kenh.kenh_trong_app(), "kenh da duoc su dung")
    kiem(c, p, cu, doi_kenh, k.bo_cu)
    can(truoc == cho(c,p), "hang cho thay doi")
    muc = DATA / "sao_luu_doi_kenh" / f"{dt.datetime.now():%Y%m%d_%H%M%S}_{p}"
    muc.mkdir(parents=True)
    (muc/"lich.json").write_text(json.dumps(dict(lich=cu, cho=truoc), ensure_ascii=False), encoding="utf8")
    if doi_kenh:
        for f in [DATA/"kenh_youtube.json", DATA/"tim_link_2110/link_DA_DUNG.txt"]:
            if f.exists():
                shutil.copy2(f, muc/f.name)
    if tiep:
        tep = DATA / "tim_link_2110/link_DA_DUNG.txt"
        dau_dong = f"{g['youtubeUrl']}\tprofile {p}\t"
        if not any(l.startswith(dau_dong) for l in tep.read_text(encoding="utf8").splitlines()):
            with tep.open("a",encoding="utf8") as f:
                f.write(dau_dong+doi.nick(p)["tiktok"]+f"\tlấy {dt.date.today()} (nguon thieu bai)\n")
    else:
        luu(p, g)
    if doi_kenh and not tiep:
        moi = dict(pid=p, tiktok=doi.nick(p)["tiktok"], handle=ten, kenh=g["youtubeUrl"], channel_id=x["cid"],
                   ten_kenh=x.get("ten"), sub=x.get("sub"), quoc_gia=x.get("quoc_gia",""),
                   chu_de=x["chu_de"])
        doi.ghi_so(moi, {}, "nguon thieu bai hoac loi tai, nguoi dung duyet giu tat")
        if truoc and cho(c,p):
            can(not g["enabled"] and cho(c,p) == truoc and k.bo_cu == len(truoc), "khac duyet")
            can(c.execute("select count(*) from channel_videos where profile_id=?", (p,)).fetchone()[0] == len(truoc),
                "co muc ngoai danh sach")
            may.json_tool("schedule_videos", {"profile":p, "action":"clear"})
            can(not cho(c,p), "con hang doi cu")
    nap(p, g)
    sau = cho(c,p)
    print(p, "cho moi", len(sau), "dau", sau[:2], "so mau trung", len(set(sau)&set(ids)), flush=True)
    can(len(sau) >= 30 and len(set(sau)&set(ids)) >= 30, "chua du 30 Shorts moi")
    can(not doi_kenh or not set(truoc)&set(sau), "con video cu")
    can(doi_kenh or truoc[0] != sau[0], "chua doi bai dau")
    can(thu(sau[0]), "bai dau khong doc duoc")
    can(lich(p) == g, "lech lich sau nap")
    print(p, "OK", "bat", g["enabled"], "gio", g["timeSlots"], "thu tu", g["postOrder"], flush=True)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("may")
    a.add_argument("chon", help="pid=@kenh hoac pid=newest, ...")
    a.add_argument("--that", action="store_true")
    a.add_argument("--nap-tiep", action="store_true")
    a.add_argument("--bo-cu", type=int, default=0)
    k = a.parse_args()
    can(k.may == doc(DATA/"may.json")["ma_may"], "sai may")
    ds = [(int(t.split("=")[0]), t.split("=")[1]) for t in k.chon.split(",")]
    can(not k.bo_cu or len(ds) == 1, "duyet hang cho tung nick")
    can(not k.bo_cu or (k.bo_cu > 0 and ds[0][1].startswith("@") and not k.nap_tiep),
        "chi thay dung so muc cho da duyet khi doi nguon")
    can(len({p for p,t in ds}) == len(ds), "trung nick")
    kenh = [t.casefold() for p,t in ds if t.startswith("@")]
    can(len(set(kenh)) == len(kenh), "trung kenh")
    kho = {x["handle"]: x for x in doi.ung_vien(None)} if kenh and not k.nap_tiep else {}
    loi = 0
    for p,t in ds:
        try:
            chay(p, t, kho, k)
        except ValueError as e:
            print(p, "DUNG", e, flush=True)
            loi += 1
            if "407" in str(e):
                break
        if k.that and len(ds)>1:
            time.sleep(10)
    return int(loi > 0)


if __name__ == "__main__":
    sys.exit(main())
