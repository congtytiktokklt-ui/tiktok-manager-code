"""BO CANH NGOAI (24/12, nguoi dung duyet "duyet het") — Cloudflare Worker `canh-hai-may`, 5 phut/lan hoi web chung.

Vi sao: mat dien ca M1 + M2 (15, 19, 20/12) thi khong may nao con de bao. Worker chay o Cloudflare nen van bao duoc.
Web chung di qua duong ham cua CA HAI may → khong tra loi = ca hai may (hoac mang nha) deu mat. 1 may mat thi may kia bao (canh_dang.py).
- 3 lan lien khong tra loi (~15 phut) → 1 tin "Ca 2 may mat lien lac", ke ca dem. Song lai → 1 tin thay tin cu.
- Worker KHONG co dia chi cong khai (workers_dev = false), chi chay theo gio. Khoa gui tin nam o secret KHOA (khong doc nguoc duoc),
  dia chi nhan tin cua dien thoai nam o KV. Them/bo dien thoai → canh_dang.py goi cap_nhat(), doi thi moi day len.
- Chi may co data/canh_ngoai/bat.json (M1, da dang nhap wrangler) moi day len.

    py -X utf8 scripts/canh_ngoai.py                 # xem Worker con chay khong
    py -X utf8 scripts/canh_ngoai.py cai --that      # cai / cap nhat Worker + khoa + danh sach
    py -X utf8 scripts/canh_ngoai.py thu --that      # nho Worker gui 1 tin thu (toi da ~6 phut)
"""
from __future__ import annotations
import base64, hashlib, json, os, shutil, subprocess, sys, tempfile, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
OUT = os.path.join(DA, "data", "canh_ngoai"); BAT = os.path.join(OUT, "bat.json")
TEN = "canh-hai-may"

JS = r"""
const giai=s=>Uint8Array.from(atob((s+'='.repeat((4-s.length%4)%4)).replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const b64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const chu=s=>new TextEncoder().encode(s);
const noi=(...a)=>{const r=new Uint8Array(a.reduce((n,x)=>n+x.length,0));let i=0;for(const x of a){r.set(x,i);i+=x.length}return r};
async function hkdf(muoi,vao,info,dai){const k=await crypto.subtle.importKey('raw',vao,'HKDF',false,['deriveBits']);
 return new Uint8Array(await crypto.subtle.deriveBits({name:'HKDF',hash:'SHA-256',salt:muoi,info},k,dai*8))}
export async function maHoa(than,p256dh,auth){
 const ho=giai(p256dh),P={name:'ECDH',namedCurve:'P-256'},tam=await crypto.subtle.generateKey(P,true,['deriveBits']);
 const toi=new Uint8Array(await crypto.subtle.exportKey('raw',tam.publicKey)),hoK=await crypto.subtle.importKey('raw',ho,P,false,[]);
 const chung=new Uint8Array(await crypto.subtle.deriveBits({name:'ECDH',public:hoK},tam.privateKey,256)),muoi=crypto.getRandomValues(new Uint8Array(16));
 const ikm=await hkdf(giai(auth),chung,noi(chu('WebPush: info\0'),ho,toi),32);
 const k=await crypto.subtle.importKey('raw',await hkdf(muoi,ikm,chu('Content-Encoding: aes128gcm\0'),16),'AES-GCM',false,['encrypt']);
 const c=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv:await hkdf(muoi,ikm,chu('Content-Encoding: nonce\0'),12)},k,noi(than,new Uint8Array([2]))));
 return noi(muoi,new Uint8Array([0,0,16,0,toi.length]),toi,c)}
export async function the(endpoint,jwk,lienHe){
 const k=await crypto.subtle.importKey('jwk',{kty:'EC',crv:'P-256',...jwk},{name:'ECDSA',namedCurve:'P-256'},false,['sign']);
 const t=b64(chu(JSON.stringify({typ:'JWT',alg:'ES256'})))+'.'+b64(chu(JSON.stringify({aud:new URL(endpoint).origin,exp:Math.floor(Date.now()/1000)+43200,sub:lienHe})));
 const ky=await crypto.subtle.sign({name:'ECDSA',hash:'SHA-256'},k,chu(t));
 return `vapid t=${t}.${b64(ky)}, k=${b64(noi(new Uint8Array([4]),giai(jwk.x),giai(jwk.y)))}`}
async function gui(env,t,n){
 const ds=await env.KV.get('thiet_bi','json')||[],jwk=JSON.parse(env.KHOA);let ok=0;
 const than=chu(JSON.stringify({t,n,u:'/app',k:'ca_cum',l:Date.now()}));
 for(const x of ds)try{
  const r=await fetch(x.endpoint,{method:'POST',body:await maHoa(than,x.p256dh,x.auth),headers:{Authorization:await the(x.endpoint,jwk,env.WEB),
   'Content-Encoding':'aes128gcm','Content-Type':'application/octet-stream',TTL:'43200',Urgency:'high'}});
  if(r.ok)ok++;else console.log('gui loi',r.status)}catch(e){console.log('gui loi',e.name)}
 return ok}
async function hoi(env){for(let i=0;i<2;i++){
 try{const r=await fetch(env.WEB+'/manifest.webmanifest?canh='+Date.now(),{signal:AbortSignal.timeout(12000),cf:{cacheTtl:0}});if(r.status<500)return true}catch(e){}
 if(!i)await new Promise(r=>setTimeout(r,env.NGHI||10000))}return false}
const gio=ms=>{const d=new Date(ms+7*36e5),h=x=>String(x).padStart(2,'0');return `${h(d.getUTCHours())}:${h(d.getUTCMinutes())} ngày ${h(d.getUTCDate())}/${h(d.getUTCMonth()+1)}`};
const lau=ms=>{const p=Math.max(1,Math.round(ms/6e4)),g=Math.floor(p/60);return g?`${g} giờ${p%60?` ${p%60} phút`:''}`:`${p} phút`};
export async function canh(env,luc=Date.now()){
 if(await env.KV.get('thu')){await env.KV.delete('thu');
  const n=await gui(env,'🔔 Bộ canh ngoài đã chạy','Đây là tin thử. Khi cả 2 máy cùng mất điện hoặc mất mạng khoảng 15 phút, bạn sẽ được báo từ đây.');
  await env.KV.put('thu_kq',JSON.stringify({luc,ok:n}))}
 const cu=await env.KV.get('tt','json')||{hong:0},s={...cu},song=await hoi(env);
 if(song){
  if(s.bao&&!await gui(env,'🟢 Máy đã kết nối lại',`Mất liên lạc khoảng ${lau(luc-s.tu)}, từ ${gio(s.tu)}.\nMáy tự chạy tiếp, bạn không cần làm gì.`)&&luc-(s.lai||luc)<36e5)s.lai=s.lai||luc;
  else{s.hong=0;delete s.bao;delete s.tu;delete s.lai}
 }else{s.hong=Math.min(3,s.hong+1);s.tu=s.tu||luc;delete s.lai;
  if(s.hong>=3&&!s.bao&&await gui(env,'🔴 Cả 2 máy mất liên lạc',`Không máy nào trả lời từ ${gio(s.tu)}, có thể mất điện hoặc mất mạng. Nick đang ngừng đăng.\n👉 Nhờ người ở gần xem điện và mạng.`))s.bao=1}
 if(JSON.stringify(s)!==JSON.stringify(cu))await env.KV.put('tt',JSON.stringify(s));
 if(luc-(+await env.KV.get('luc')||0)>33e5)await env.KV.put('luc',String(luc))}
export default{async scheduled(e,env,ctx){ctx.waitUntil(canh(env))}};
"""


def wrangler(*lenh, nhap=None, timeout=180):
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    return subprocess.run([npx, "--yes", "wrangler@4", *lenh], cwd=OUT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          input=nhap, timeout=timeout, creationflags=0x08000000)


def _bat() -> dict:
    try:
        with open(BAT, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


def _luu(d):
    with open(BAT + ".tam", "w", encoding="utf-8") as f: json.dump(d, f, indent=1)
    os.replace(BAT + ".tam", BAT)


def noi_dung() -> tuple[str, str]:
    """→ (khoa JWK, danh sach dien thoai) dang JSON. '' neu chua co khoa."""
    import thong_bao as tb
    d = tb._doc()
    if not d.get("khoa"): return "", "[]"
    diem = tb._diem(tb._khoa_rieng(d["khoa"]).public_key()); b = lambda x: base64.urlsafe_b64encode(x).rstrip(b"=").decode()
    ds = [{k: x[k] for k in ("endpoint", "p256dh", "auth")} for _, x in sorted(d.get("may", {}).items()) if not x.get("bo") and tb._hop_le(x)]
    return json.dumps({"d": d["khoa"].rstrip("="), "x": b(diem[1:33]), "y": b(diem[33:])}), json.dumps(ds)


def _kv(khoa: str, gia_tri: str) -> bool:
    """Qua tep tam, khong de dia chi nhan tin tren dong lenh."""
    fd, tep = tempfile.mkstemp(dir=OUT)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f: f.write(gia_tri)
        r = wrangler("kv", "key", "put", khoa, "--path", tep, "--binding", "KV", "--remote")
    finally: os.remove(tep)
    if r.returncode: print("bộ canh ngoài: không đẩy được", khoa, (r.stderr or r.stdout)[-300:])
    return r.returncode == 0


def cap_nhat(ep=False) -> bool:
    """canh_dang.py goi 5 phut/lan. Khoa hoac danh sach dien thoai doi thi moi day; hong thi 1 gio sau thu lai."""
    d = _bat()
    if not d.get("kv"): return False
    khoa, ds = noi_dung(); bam = hashlib.sha256((khoa + ds).encode()).hexdigest()[:16]; bam_khoa = hashlib.sha256(khoa.encode()).hexdigest()[:16]
    if not khoa or not ep and (bam == d.get("bam") or time.time() - d.get("hong_luc", 0) < 3600): return False
    ok = _kv("thiet_bi", ds)
    if ok and (ep or bam_khoa != d.get("bam_khoa")):
        r = wrangler("secret", "put", "KHOA", nhap=khoa); ok = r.returncode == 0
        if not ok: print("bộ canh ngoài: không lưu được khóa", (r.stderr or r.stdout)[-300:])
    if ok: d.update(bam=bam, bam_khoa=bam_khoa, luc=time.time()); d.pop("hong_luc", None)
    else: d["hong_luc"] = time.time()
    _luu(d)
    if ok: print("đã cập nhật danh sách nhận tin của bộ canh ngoài:", len(json.loads(ds)), "thiết bị")
    return ok


def cai() -> int:
    import re, link_web
    os.makedirs(OUT, exist_ok=True); d = _bat()
    with open(os.path.join(OUT, "worker.js"), "w", encoding="utf-8") as f: f.write(JS)
    cau = lambda kv: json.dump({"name": TEN, "main": "worker.js", "compatibility_date": "2026-12-01", "workers_dev": False, "preview_urls": False,
                                "triggers": {"crons": ["*/5 * * * *"]}, "vars": {"WEB": link_web.goc_web()}, "observability": {"enabled": True},
                                **({"kv_namespaces": [{"binding": "KV", "id": kv}]} if kv else {})},
                               open(os.path.join(OUT, "wrangler.json"), "w", encoding="utf-8"), indent=1)
    if not d.get("kv"):
        cau(""); r = wrangler("kv", "namespace", "create", TEN); m = re.search(r"\b[0-9a-f]{32}\b", r.stdout)
        if not m: print("Không tạo được kho:", (r.stderr or r.stdout)[-600:]); return 1
        d["kv"] = m.group(0); _luu(d)
    cau(d["kv"])
    r = wrangler("deploy")
    if r.returncode: print("Không cài được:", (r.stderr or r.stdout)[-900:]); return 1
    print((r.stdout or "")[-500:])
    return 0 if cap_nhat(True) else 1


def doc_kv(khoa: str) -> str:
    r = wrangler("kv", "key", "get", khoa, "--binding", "KV", "--remote", "--text")
    return r.stdout.strip() if r.returncode == 0 else ""


def tu_kiem() -> bool | None:
    """1 lan/ngay: Worker ngung ghi "luc" qua 3 gio → tu cai lai. None = chua den luot."""
    d = _bat()
    if not d.get("kv") or time.time() - d.get("kiem", 0) < 86400: return None
    d["kiem"] = time.time(); _luu(d)
    luc = doc_kv("luc")
    if not luc.isdigit(): print("bộ canh ngoài: chưa đọc được trạng thái"); return None   # mat mang/het dang nhap → khong suy ra la hong
    if time.time() - int(luc) / 1000 < 3 * 3600: return True
    print("🔴 bộ canh ngoài ngừng → cài lại, mã", cai()); return False


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lenh = next((x for x in sys.argv[1:] if not x.startswith("-")), "xem"); that = "--that" in sys.argv
    if lenh in ("cai", "thu") and not that: print("THỬ — thêm --that để làm thật"); return 0
    if lenh == "cai": return cai()
    if not _bat().get("kv"): print("Máy này không giữ bộ canh ngoài (M1 giữ)."); return 0
    if lenh == "thu": return 0 if _kv("thu", "1") else 1
    luc = doc_kv("luc"); p = (time.time() - int(luc) / 1000) / 60 if luc.isdigit() else None
    print("Bộ canh ngoài:", "chưa chạy lần nào" if p is None else f"còn chạy (ghi nhận {p:.0f} phút trước, ghi 1 giờ/lần)" if p < 130 else f"🔴 ngừng {p / 60:.0f} giờ")
    print("trạng thái:", doc_kv("tt") or "bình thường", "· tin thử gần nhất:", doc_kv("thu_kq") or "chưa")
    return 0


if __name__ == "__main__": sys.exit(main())
