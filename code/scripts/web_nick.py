"""TRANG RIENG TUNG NICK (23/12) — /nick?may=M1&id=732. CHI DOC, 0 luot AI.

/app/api/nick?id=<so>   so lieu 1 nick cua MAY NAY (so profile 2 may trung nhau → luon kem ten may)
/app/api/nick?id=<so>&xem=1  view TUC THOI 30 bai gan nhat (25/12) — doc trang cong khai @nick, khong mo profile
/app/api/nick?tim=<chu> tim theo so, @TikTok, ten hoac kenh YouTube (toi da 12)
Chi lay cot can hien: khong doc email, mat khau, cookie, proxy.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import statistics as st
import sys
import threading
import time
from contextlib import closing

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
_TK = "json_extract(case when json_valid(p.tiktok_account) then p.tiktok_account else '{}' end,'$.user.%s')"   # nick chua dang nhap: o nay trong
AT, TEN = _TK % "uniqueId", _TK % "nickName"
COT = (f"p.id, p.name, {AT}, {TEN}, f.name, "
       "s.enabled, s.time_slots, s.youtube_url, s.use_ai_content, p.deleted_at")
BANG = "profiles p left join folders f on f.id=p.folder_id left join profile_schedules s on s.profile_id=p.id"


def _kenh(url) -> str:
    m = re.search(r"youtube\.com/(@[^/?#]+|channel/[^/?#]+)", str(url or ""))
    from urllib.parse import unquote
    return unquote(m.group(1)) if m else ""


def _da_ban(thu_muc) -> bool: return "BÁN" in str(thu_muc or "").upper()


def _json(ten, mac):
    try:
        with open(os.path.join(DA, "data", ten), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


_XEM = {}; _KHOA_XEM = threading.Lock(); XEM_GIU = 300   # giu 5 phut, moi luc chi doc 1 nick → khong don dap TikTok


def xem_ngay(pid: int) -> dict:
    """{luc, xem: {ma video: view}} doc luc nay. Khong doc duoc → {loi}; web giu so lan quet, KHONG hien 0."""
    def con():
        x = _XEM.get(pid)
        return x[1] if x and time.time() - x[0] < XEM_GIU else None
    if con(): return con()
    if not _KHOA_XEM.acquire(timeout=12): return {"loi": "ban"}
    try:
        if con(): return con()
        import do_luot_xem as dl
        r = dl.doc_ytdlp(pid)
        xem = {str(v["awemeId"]): v["play"] for v in r.get("video") or [] if v.get("awemeId") and v.get("play") is not None}
        if not r.get("ok") or not xem: return {"loi": "khong_doc_duoc"}
        d = {"luc": dt.datetime.now().strftime("%H:%M"), "xem": xem}
        _XEM[pid] = (time.time(), d)
        if len(_XEM) > 200: _XEM.pop(next(iter(_XEM)))
        return d
    finally: _KHOA_XEM.release()


def _luc_do() -> str:
    try: return dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(DA, "data", "kho_video", "kho_video.jsonl"))).strftime("%H:%M %d/%m")
    except OSError: return ""


def tim(chu: str) -> list[dict]:
    chu = (chu or "").strip().lstrip("#").strip()[:60]
    if not chu: return []
    import db_app
    like = "%" + re.sub(r"([\\%_])", r"\\\1", chu.lstrip("@")) + "%"
    from urllib.parse import quote
    url = "%" + re.sub(r"([\\%_])", r"\\\1", quote(chu.lstrip("@"))) + "%"   # app luu link kenh co chu la dang %EC%82...
    with closing(db_app.ket_noi()) as c:
        if chu.isdigit(): dk, ts = "p.id=?", (int(chu),)
        else: dk, ts = rf"({AT} like ? escape '\' or {TEN} like ? escape '\' or p.name like ? escape '\' or s.youtube_url like ? escape '\')", (like,) * 3 + (url,)
        ds = c.execute(f"select {COT} from {BANG} where p.deleted_at is null and {dk} order by p.id limit 12", ts).fetchall()
    return [{"id": r[0], "at": r[2] or "", "ten": r[3] or r[1] or "", "bat": bool(r[5]), "kenh": _kenh(r[7]), "da_ban": _da_ban(r[4])} for r in ds]


def _chu_de(bai: list[dict]) -> tuple[str, str]:
    import chu_de_lon as C
    if not bai: return "", ""
    k = bai[-1].get("kenh")
    lon, nho, _ = C.phan_loai([x.get("yt_title") for x in bai if x.get("kenh") == k][-15:])
    if lon != "?": return C.ten_hien(lon), C.ten_hien(nho)
    return C.ten_hien(bai[-1].get("chu_de")), ""


def nhan_xet(d: dict) -> list[str]:
    """Vai cau ngan, chi noi dieu so lieu cho thay."""
    ra = []
    if d["da_ban"]: return ["Nick đã bán."]
    if not d["bat"]: ra.append("Lịch đăng đang tắt.")
    elif d["cho"] == 0: ra.append("Đã hết video chờ đăng.")
    elif d["gio"] and d["cho"] < 3 * len(d["gio"]): ra.append(f"Chỉ còn {d['cho']} video chờ, chưa đủ 3 ngày.")
    if d["loi_lien"] >= 3: ra.append(f"{d['loi_lien']} lượt đăng gần nhất đều lỗi.")
    if d["bai7"] >= 6 and d["fl7"] is not None and d["fl7"] <= 0:
        ra.append("7 ngày qua không tăng follow." + (" Lượt xem thấp, nên xem lại chủ đề hoặc kênh nguồn." if (d["view_tv"] or 0) < 300 else " Có lượt xem nhưng người xem chưa theo dõi."))
    return ra


def so(pid: int) -> dict | None:
    import cum, db_app, web_bang, web_do as w
    with closing(db_app.ket_noi()) as c:
        r = c.execute(f"select {COT} from {BANG} where p.id=?", (pid,)).fetchone()
        if not r: return None
        cho, hong = c.execute("select sum(status='pending'), sum(status='error') from channel_videos where profile_id=?", (pid,)).fetchone()
        ls = c.execute("select posted_at, result, error, title from post_history where profile_id=? order by posted_at desc limit 40", (pid,)).fetchall()
    gio_vn = lambda t: dt.datetime.fromisoformat(str(t).replace("Z", "+00:00")).replace(tzinfo=dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(hours=7)))
    nay = dt.datetime.now(dt.timezone.utc)
    lien = 0
    for x in ls:
        if x[1] == "success": break
        lien += 1
    bai = sorted(w.kho_video().get(pid, []), key=lambda x: x["tao"])
    fl = w.fl_theo_ngay(ca_buff=True); ng = [n for n in sorted(fl) if pid in fl[n]][-30:]
    chuoi = [[n, fl[n][pid]] for n in ng]
    def tang(so_ngay):
        if not chuoi: return None
        moc = (dt.date.fromisoformat(chuoi[-1][0]) - dt.timedelta(days=so_ngay)).isoformat()
        cu = next((v for n, v in chuoi if n == moc), None)
        return None if cu is None else chuoi[-1][1] - cu
    tu7 = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    v48 = [x["view_48h"] for x in bai[-20:] if x.get("view_48h") is not None]
    lon, nho = _chu_de(bai)
    try: gio = json.loads(r[6] or "[]")
    except ValueError: gio = []
    tn = []
    try:
        import so_thi_nghiem
        for t in so_thi_nghiem.doc()[0]:
            if not t["da_chot"] and (pid in t["T"] or pid in t["C"]): tn.append({"ten": t.get("ten") or t.get("ma"), "nhom": "nhóm thử" if pid in t["T"] else "đối chứng"})
    except Exception: pass
    at = r[2] or ""
    d = {"may": cum.may_nay()["ma_may"], "id": pid, "at": at, "ten": r[3] or r[1] or "", "thu_muc": r[4] or "", "da_ban": _da_ban(r[4]), "da_xoa": bool(r[9]),
         "bat": bool(r[5]), "gio": sorted(map(str, gio)), "kenh": _kenh(r[7]), "ai": bool(r[8]), "cho": cho or 0, "hong": hong or 0,
         "bao_ve": str(pid) in map(str, (_json("nick_bao_ve.json", {}).get("nick") or {})), "chu_de": lon, "ngach": nho,
         "fl": chuoi[-1][1] if chuoi else None, "ngay_fl": chuoi[-1][0] if chuoi else None, "fl1": tang(1), "fl7": tang(7), "chuoi": chuoi,
         "tuoi": bai[-1].get("tuoi_nick_luc_dang") if bai else None, "tong_bai": len(bai), "bai7": sum(x["ngay"] >= tu7 for x in bai),
         "view_tv": round(st.median(v48)) if v48 else None, "so_v48": len(v48), "loi_lien": lien,
         "loi24": sum(x[1] == "failed" and (nay - gio_vn(x[0])).total_seconds() < 86400 for x in ls),
         "luc_do": _luc_do(), "bai": [{"ma": str(x["aweme"]), "tao": x["tao"][:16], "xem": x["play"], "v48": x.get("view_48h"), "tim": x["like"], "chu": (x.get("yt_title") or "")[:90],
                  "han_che": bool(x.get("trung")), "rieng": bool(x.get("rieng_tu")), "giay": x.get("giay"),
                  "link": f"https://www.tiktok.com/@{at}/video/{x['aweme']}" if at else ""} for x in reversed(bai[-12:])],
         "loi": [{"luc": gio_vn(x[0]).strftime("%d/%m %H:%M"), "chu": web_bang.an_nhay_cam(str(x[2] or ""))[:160]} for x in ls if x[1] == "failed"][:5],
         "tn": tn}
    d["nhan_xet"] = nhan_xet(d)
    return d


JS = r"""
const f=n=>n==null?'–':Number(n).toLocaleString('vi-VN'),$=s=>document.querySelector(s),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const Q=new URLSearchParams(location.search),dau=n=>n==null?'–':(n>0?'+':'')+f(n),ng=s=>s?s.slice(8,10)+'/'+s.slice(5,7):'';
const lay=(m,q,cho=20000)=>{const ac=new AbortController(),t=setTimeout(()=>ac.abort(),cho);return fetch(m.goc+'/app/api/nick?'+q,{cache:'no-store',signal:ac.signal,redirect:'manual'}).then(r=>{if(!r.ok)throw r.status;return r.json()}).finally(()=>clearTimeout(t))};
function bieuDo(c){if(c.length<2)return '';const W=340,H=110,v=c.map(x=>x[1]),mx=Math.max(...v),mn=Math.min(...v),k=mx-mn||1,
 t0=Date.parse(c[0][0]),t1=Date.parse(c[c.length-1][0])-t0||1,p=c.map(x=>[8+(Date.parse(x[0])-t0)/t1*(W-16),12+(mx-x[1])/k*(H-40)]);
 return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Follow từ ${f(v[0])} đến ${f(v[v.length-1])}" style="width:100%;height:auto"><polyline points="${p.map(x=>x.join(',')).join(' ')}" fill="none" stroke="#0d9279" stroke-width="2.5"/><circle cx="${p[p.length-1][0]}" cy="${p[p.length-1][1]}" r="4" fill="#0d9279"/>
 <text x="8" y="${H-6}" font-size="12" fill="#64748b">${ng(c[0][0])} · ${f(v[0])}</text><text x="${W-8}" y="${H-6}" text-anchor="end" font-size="12" fill="#64748b">${ng(c[c.length-1][0])} · ${f(v[v.length-1])}</text></svg>`}
function veNick(d){
 const yt=d.kenh?`<a href="https://www.youtube.com/${encodeURI(d.kenh)}" target="_blank" rel="noopener">${e(d.kenh)}</a>`:'chưa gắn';
 document.querySelector('.dau h1').textContent=d.may+' · #'+d.id;
 const hoi=`Nick #${d.id} máy ${d.may} (@${d.at}): `;
 $('#kq').innerHTML=`<section class="the"><h2 style="font-size:18px">${e(d.ten)}</h2>
  <div class="nho">${d.at?`<a href="https://www.tiktok.com/@${encodeURIComponent(d.at)}" target="_blank" rel="noopener">@${e(d.at)}</a> · `:''}${e(d.thu_muc)}${d.bao_ve?' · được bảo vệ, không tự đổi kênh':''}</div>
  <div class="luoi" style="margin-top:12px"><div class="o"><div class="s">${f(d.fl)}</div><div class="t">Follow ${ng(d.ngay_fl)}</div></div>
  <div class="o"><div class="s ${d.fl1>0?'len':d.fl1<0?'xuong':''}">${dau(d.fl1)}</div><div class="t">1 ngày</div></div>
  <div class="o"><div class="s ${d.fl7>0?'len':d.fl7<0?'xuong':''}">${dau(d.fl7)}</div><div class="t">7 ngày</div></div></div>
  ${d.nhan_xet.map(x=>`<div class="luuy">${e(x)}</div>`).join('')}${bieuDo(d.chuoi)}</section>
 <section class="the"><h2>Đăng bài</h2>
  <div class="dong"><b>${d.bat?'Lịch đang bật':'Lịch đang tắt'}</b>${d.gio.length?' · '+d.gio.map(e).join(', '):''}<br><small>${f(d.cho)} video chờ${d.hong?' · '+f(d.hong)+' video nguồn hỏng':''} · ${f(d.bai7)} bài trong 7 ngày</small></div>
  <div class="dong"><b>${e(d.chu_de||'Chưa rõ chủ đề')}</b>${d.ngach?' · '+e(d.ngach):''}<br><small>Kênh nguồn ${yt}</small></div>
  <div class="dong"><b>${f(d.view_tv)} lượt xem</b> mỗi bài sau 48 giờ<br><small>Trung vị của ${f(d.so_v48)} bài đủ 48 giờ trong 20 bài gần nhất</small></div>
  ${d.tn.map(x=>`<div class="dong">Đang trong thí nghiệm<br><small>${e(x.ten)} · ${e(x.nhom)}</small></div>`).join('')}
  ${ADMIN?`<a class="nut phu" href="${d.goc}/chat?nhap=${encodeURIComponent(hoi)}">Hỏi Claude về nick này</a>`:''}</section>
 <section class="the"><h2>Bài gần đây</h2><div class="nho" id="luc-xem">Lượt xem đo lúc ${e(d.luc_do)}. Đang đọc số mới…</div>${d.bai.map(x=>`<${x.link?`a href="${e(x.link)}" target="_blank" rel="noopener"`:'div'} class="dong bai"><span class="xem" data-ma="${e(x.ma)}" data-cu="${x.xem??''}">${f(x.xem)}</span><span>${e(x.chu||'Không rõ tiêu đề nguồn')}<br><small>${ng(x.tao)} ${x.tao.slice(11)} · ${f(x.tim)} tim${x.giay?' · '+f(x.giay)+' giây':''}${x.han_che?' · bị hạn chế đề xuất':''}${x.rieng?' · chỉ mình tôi':''}</small></span></${x.link?'a':'div'}>`).join('')||'<div class="nho">Chưa đo được bài nào.</div>'}</section>
 ${d.loi.length?`<details class="the"><summary>Lỗi đăng gần đây (${f(d.loi24)} trong 24 giờ)</summary>${d.loi.map(x=>`<div class="dong"><b>${e(x.luc)}</b><br><small>${e(x.chu)}</small></div>`).join('')}</details>`:''}`}
function xemMoi(m,d){const o=$('#luc-xem');lay(m,'id='+d.id+'&xem=1',45000).then(r=>{if(!r.xem)throw 0;
 document.querySelectorAll('.xem[data-ma]').forEach(s=>{const v=r.xem[s.dataset.ma];if(v==null)return;const t=s.dataset.cu===''?0:v-Number(s.dataset.cu);s.innerHTML=f(v)+(t>0?`<br><b class="len" style="font-size:12px">+${f(t)}</b>`:'')});
 o.textContent=`Lượt xem đọc trực tiếp lúc ${r.luc}. Số + là tăng thêm từ lần đo ${d.luc_do}.`}).catch(()=>{o.textContent=`Lượt xem đo lúc ${d.luc_do}. Chưa đọc được số mới, thử mở lại sau.`})}
function mo(may,id){const m=DS_MAY.find(x=>x.ma===may)||DS_MAY[0];$('#kq').innerHTML='<div class="tai">Đang tải…</div>';
 lay(m,'id='+Number(id)).then(d=>d.id?(veNick({...d,goc:m.goc}),d.at&&d.bai.length?xemMoi(m,d):0):$('#kq').innerHTML=`<div class="the">Không có nick #${Number(id)} trên ${e(m.ma)}.</div>`).catch(()=>$('#kq').innerHTML=`<div class="the">Chưa đọc được số từ ${e(m.ma)}. Kiểm tra mạng rồi thử lại.</div>`)}
async function timNick(ev){ev&&ev.preventDefault();const q=$('#tim').value.trim();if(!q)return;$('#kq').innerHTML='<div class="tai">Đang tìm…</div>';
 const kq=await Promise.all(DS_MAY.map(m=>lay(m,'tim='+encodeURIComponent(q)).then(d=>d.ds.map(x=>({...x,may:m.ma}))).catch(()=>null)));
 const ds=kq.filter(Boolean).flat(),mat=DS_MAY.filter((m,i)=>!kq[i]).map(m=>m.ma);
 history.replaceState(null,'','/nick?tim='+encodeURIComponent(q));
 $('#kq').innerHTML=(mat.length?`<div class="the">Chưa hỏi được ${mat.map(e).join(', ')}.</div>`:'')+(ds.length?`<div class="the">${ds.map(x=>`<a class="dong" href="/nick?may=${x.may}&id=${x.id}"><b>${x.may} · #${x.id}</b> ${e(x.ten)}<br><small>${x.at?'@'+e(x.at)+' · ':''}${x.da_ban?'đã bán':x.bat?'lịch bật':'lịch tắt'}${x.kenh?' · '+e(x.kenh):''}</small></a>`).join('')}</div>`:'<div class="the">Không tìm thấy nick nào.</div>')}
if(Q.get('id'))mo(Q.get('may'),Q.get('id'));else if(Q.get('tim')){$('#tim').value=Q.get('tim');timNick()}
"""
CSS = """
.timnick{display:flex;gap:8px;margin:0 0 12px}.timnick input{flex:1;min-width:0;font-size:16px;padding:10px 12px;border:1px solid #cbd5e1;border-radius:10px}.timnick .nut{margin:0}
main>*{max-width:860px;margin-inline:auto}.luuy{color:#995006;font-size:14px;font-weight:600;margin-top:10px}#kq .nho a,#kq small a{color:#125d55}
.ra-soat{display:block;color:inherit;text-decoration:none}.ra-soat small{display:block;color:#64748b;font-size:13px}.bai{display:flex;gap:12px}.bai .xem{flex:none;width:74px;text-align:right;font-weight:700;font-variant-numeric:tabular-nums}.bai span+span{min-width:0;overflow-wrap:anywhere}
"""


def trang(admin: bool, qua_internet: bool, tim_nick: bool = True) -> bytes:
    import web_app
    than = ('<form class="timnick" onsubmit="timNick(event)"><input id="tim" placeholder="Số nick, @TikTok hoặc kênh" aria-label="Tìm nick" enterkeyhint="search" autocapitalize="off">'
            '<button class="nut">Tìm</button></form><div id="kq"></div>')
    if not tim_nick:   # 25/12: tab Nick = danh sach theo nhom, co san so nhu trang Hom nay
        import web_loc_nick as lo, web_nay as n
        than = than.replace(' onsubmit="timNick(event)"', ' action="/nick"').replace('<input id="tim"', '<input name="tim"').replace('<div id="kq"></div>', '<div id="ds"></div><a class="the ra-soat" href="/nick?muc=ra-soat"><b>Rà soát nick follow thấp</b><small>Gợi ý nick nào nên đổi chủ đề</small></a>')
        return web_app.khung("Nick", than, "nick", admin, qua_internet, js=n.nhung("nick") + n.JS_NICK + lo.JS + n.JS_CHAY, css_them=CSS + n.CSS + lo.CSS)
    return web_app.khung("Nick", than, "nick", admin, qua_internet, js=JS, css_them=CSS)
