"""THE KENH CHO CHON (28/12) — muc Gemini cua trang Nghien cuu, o "Chờ bạn chọn". CHI DOC, 0 luot AI.
Nguoi dung nhac 3 lan "dài trên 1 phút" / "nhớ điều kiện short trên 1 phút" va phai tu mo tung link de xem kenh; the cu khong ghi do dai.
28/12 do that 8 kenh dang cho: 5 kenh KHONG co bai nao tren 1 phut, 1 kenh 7 thang khong ra bai moi.
so_kenh(): luot xem, so video, 2 video mau, mo ta co dau (co san trong da_xem.json). do_dai(): doc 50 Short moi nhat cua kenh dang cho,
2 luot YouTube API/kenh, nho 1 ngay. Khong do duoc → None, web ghi "chưa đo được", KHONG ghi 0. Chi hien, khong loai kenh nao."""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import re
import threading
import time

GIU, THU_LAI = 86400, 1800   # do duoc nho 1 ngay, hong thi 30 phut sau moi thu lai
CHUA_API = 300               # con it luot YouTube thi de cho viec tim kenh
_nho: dict = {}; _dang: dict = {}; _khoa = threading.Lock(); _nhom = cf.ThreadPoolExecutor(4)
_CO_DAU = re.compile("[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", re.I)


def _co_dau(c) -> bool:
    """It nhat 1/4 so chu co dau (Gemini hay viet khong dau ca cau, chi dinh 1 chu co dau)."""
    chu = str(c or "").split(); return bool(chu) and 4 * sum(bool(_CO_DAU.search(x)) for x in chu) >= len(chu)


def _do_1(cid: str) -> None:
    kq = None
    try:
        import gemini_youtube as gy
        if gy.yt_quota_con()["con"] >= CHUA_API:
            vs = gy._yt_api_videos_cua_kenh("UUSH" + cid[2:], 50, True)   # UUSH = danh sach chi co Short cua kenh
            if vs:
                moi = max(v["ngay"] for v in vs)
                kq = {"doc": len(vs), "dai": sum(v["giay"] > 60 for v in vs), "moi": moi}
    except Exception as loi: print(f"khong do duoc kenh {cid}: {type(loi).__name__}")
    finally:
        with _khoa: _nho[cid] = (time.time(), kq); _dang.pop(cid, None)


def do_dai(cids: list[str], cho: float = 0) -> dict:
    """{cid: {doc, dai (so bai tren 60 giay), moi (ngay ra bai gan nhat)} | None}. Web khong doi (cho=0): do o nen, trang tu hoi lai."""
    with _khoa:
        for c in cids:
            x = _nho.get(c)
            if c.startswith("UC") and c not in _dang and (not x or time.time() - x[0] > (GIU if x[1] else THU_LAI)): _dang[c] = _nhom.submit(_do_1, c)
        doi = [_dang[c] for c in cids if c in _dang and not (_nho.get(c) or (0, None))[1]]   # co so cu thi dung so cu, khong bat doi
    if doi and cho: cf.wait(doi, timeout=cho)
    with _khoa: return {c: (_nho.get(c) or (0, None))[1] for c in cids}


def so_kenh(v: dict) -> dict:
    """v = 1 dong da_xem.json. Mo ta: lay cau co dau; Gemini viet khong dau thi bo, dung de nguoi dung doan chu."""
    dg, vs = v.get("cho_chon") or {}, v.get("videos") or []
    ma = [m.group(1) for x in vs if (m := re.search(r"(?:v=|shorts/|youtu\.be/)([\w-]{11})", str(x.get("url") or "")))]
    cau = [v.get("ly_do_vi"), v.get("ly_do"), *(x.get(k) for x in vs for k in ("ly_do", "bang_chung"))]
    xem = dg.get("trung_vi_chung")
    if xem in (None, ""):
        xem = dg.get("trung_vi")
    return {"xem": xem, "video": dg.get("so_video"), "mau": list(dict.fromkeys(ma))[:2],
            "mo_ta": next((str(c)[:220] for c in cau if _co_dau(c)), "")}


def them_do(kenh_xem: list[dict]) -> None:
    """Gan so do dai cho cac kenh DANG CHO chon (khong ton luot cho kenh da chon / da bo)."""
    cho = [x for x in kenh_xem if "so" in x and x.get("dat") and not x.get("quyet")]
    d = do_dai([x["cid"] for x in cho]) if cho else {}
    for x in cho: x["so"].update(do=d.get(x["cid"]), dang=x["cid"] in _dang)


JS = r"""
const gmNgach=x=>[vn(x.chu_de_lon),vn(x.ngach_nho)].filter(Boolean).join(' › ');
const gmCach=s=>{const n=Math.floor((Date.now()-Date.parse(s))/864e5);return isNaN(n)?null:Math.max(0,n)};
const gmTyLe=x=>{const d=x.so?.do;return d?d.dai/d.doc:-1};
// kenh nhieu bai tren 1 phut len truoc, con lai giu thu tu moi nhat truoc
const gmXepCho=ds=>[...ds].sort((a,b)=>gmTyLe(b)-gmTyLe(a));
// may vua bat dau do → hoi lai sau 6 giay, toi da 4 lan
let GMDO=0,GMDL=0;
function gmDoLai(ds){clearTimeout(GMDO);if(GMDL>3||!ds.some(d=>(d?.kenh_xem||[]).some(x=>x.so?.dang&&!x.so.do)))return;GMDO=setTimeout(()=>{if(MUC!=='gm')return;GMDL++;ve()},6000)}
function gmThe(x){const s=x.so,d=s.do,n=d?gmCach(d.moi):null,t=GMB[x.cid]||{};
 return `<div class="gm-k"><b>${gmLink(x)}</b><div class="nho">${e(gmNgach(x))}</div>
 <div class="gm-xem">${(s.mau||[]).map((m,i)=>`<a href="https://www.youtube.com/shorts/${encodeURIComponent(m)}" target="_blank" rel="noopener" aria-label="Xem video mẫu ${i+1} của ${e(x.handle||'kênh này')}"><img loading="lazy" alt="" referrerpolicy="no-referrer" src="https://i.ytimg.com/vi/${encodeURIComponent(m)}/hqdefault.jpg" onerror="this.remove()"><i>▶</i></a>`).join('')}
 <div class="gm-so">${s.xem!=null?`<div><b>${f(s.xem)}</b> lượt xem mỗi bài</div>`:''}${d?`<div${d.dai?' class="len"':''}><b>${f(d.dai)}/${f(d.doc)}</b> bài trên 1 phút</div>`:`<div class="nho">${s.dang?'Đang đo độ dài bài…':'Chưa đo được độ dài bài'}</div>`}${n!=null?`<div${n>30?' class="xuong"':''}>Bài mới nhất <b>${n?f(n)+' ngày trước':'hôm nay'}</b></div>`:''}${s.video?`<div><b>${f(s.video)}</b> video</div>`:''}</div></div>
 ${s.mo_ta?`<div class="nho">${e(s.mo_ta)}</div>`:''}${x.co_watermark?'<div class="nho">⚠ Video dính logo</div>':''}${x.de_gay?`<div class="nho">⚠ Ngách dễ gãy: ${e(x.de_gay)}</div>`:''}${x.nghi_tiktok?`<div class="nho">⚠ TikTok: ${e(x.nghi_tiktok)}</div>`:''}${x.luu_y?`<div class="nho">⚠ Lưu ý: ${e(x.luu_y)}</div>`:''}
 ${ADMIN?`<div class="gm-nut"><button class="nut" onclick="duyetGm('${x.goc}','${e(x.cid)}','ok')">✅ Dùng</button><button class="nut phu" onclick="duyetGm('${x.goc}','${e(x.cid)}','bo')">✖ Bỏ</button></div>`:''}
 ${t.tb?`<div class="nho" role="status">${e(t.tb)}</div>`:''}</div>`}
"""
CSS = """
.gm-xem{display:flex;gap:8px;margin:8px 0}.gm-xem a{position:relative;flex:none;width:66px;height:117px;border-radius:8px;overflow:hidden;background:#cbd5e1}.gm-xem img{width:100%;height:100%;object-fit:cover;display:block}
.gm-xem i{position:absolute;right:4px;bottom:4px;padding:0 6px;border-radius:6px;background:#000a;color:#fff;font:12px/20px system-ui}.gm-so{flex:1;min-width:0;display:flex;flex-direction:column;justify-content:center;gap:5px;font-size:14px;line-height:1.35;padding-left:4px}.gm-k .gm-nut{margin-top:8px}
"""
