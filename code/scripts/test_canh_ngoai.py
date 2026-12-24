"""24/12: Worker canh ca 2 may — chay JS bang node, gia lap mang + KV, giai ma nguoc tin. Khong gui that."""
import json, os, shutil, subprocess, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_ngoai as cn

THU = r"""
import {canh} from './w.mjs';import crypto2 from 'node:crypto';import assert from 'node:assert';
const u=b=>Buffer.from(b).toString('base64url');
const cap=()=>{const e=crypto2.createECDH('prime256v1');e.generateKeys();return e};
const dt=cap(),auth=crypto2.randomBytes(16),vk=cap(),vp=vk.getPublicKey();
const jwk={d:u(vk.getPrivateKey().length<32?Buffer.concat([Buffer.alloc(32-vk.getPrivateKey().length),vk.getPrivateKey()]):vk.getPrivateKey()),x:u(vp.subarray(1,33)),y:u(vp.subarray(33))};
const h=(s,i,info,n)=>Buffer.from(crypto2.hkdfSync('sha256',i,s,info,n));
function mo(b){b=Buffer.from(b);const s=b.subarray(0,16),as=b.subarray(21,86),c=b.subarray(86),ik=h(auth,dt.computeSecret(as),Buffer.concat([Buffer.from('WebPush: info\0'),dt.getPublicKey(),as]),32);
 const d=crypto2.createDecipheriv('aes-128-gcm',h(s,ik,'Content-Encoding: aes128gcm\0',16),h(s,ik,'Content-Encoding: nonce\0',12));d.setAuthTag(c.subarray(-16));
 const r=Buffer.concat([d.update(c.subarray(0,-16)),d.final()]);assert.equal(r.at(-1),2);return JSON.parse(r.subarray(0,-1))}
const kho=new Map([['thiet_bi',JSON.stringify([{endpoint:'https://web.push.apple.com/x',p256dh:u(dt.getPublicKey()),auth:u(auth)}])]]);let ghi=0;
const env={WEB:'https://web',KHOA:JSON.stringify(jwk),NGHI:1,KV:{get:async(k,t)=>{const v=kho.get(k)??null;return t==='json'&&v?JSON.parse(v):v},put:async(k,v)=>{ghi++;kho.set(k,v)},delete:async k=>kho.delete(k)}};
let web=200,nhan=true;const tin=[];
globalThis.fetch=async(url,o)=>{if(url.startsWith('https://web/')){if(web==='dut')throw new TypeError('x');return new Response(null,{status:web})}
 const [,t,k]=o.headers.Authorization.match(/^vapid t=(.+), k=(.+)$/),[a,b,c]=t.split('.');
 assert(crypto2.verify('sha256',Buffer.from(a+'.'+b),{key:crypto2.createPublicKey({key:{kty:'EC',crv:'P-256',x:jwk.x,y:jwk.y},format:'jwk'}),dsaEncoding:'ieee-p1363'},Buffer.from(c,'base64url')));
 assert.equal(k,u(vp));assert.equal(JSON.parse(Buffer.from(b,'base64url')).aud,'https://web.push.apple.com');
 if(!nhan)return new Response(null,{status:500});tin.push(mo(o.body));return new Response(null,{status:201})};
let l=Date.UTC(2026,11,24,19,10);const buoc=async()=>{await canh(env,l);l+=3e5};
await buoc();const g0=ghi;for(let i=0;i<5;i++)await buoc();assert.equal(ghi,g0);assert.equal(tin.length,0);
web=530;await buoc();await buoc();web=200;await buoc();assert.equal(tin.length,0);           // chap chon 10 phut → im
web=530;await buoc();web='dut';await buoc();nhan=false;await buoc();assert.equal(tin.length,0);nhan=true;await buoc();await buoc();await buoc();  // gui hong → lan sau thu lai, chi 1 tin
assert.equal(tin.length,1);assert.match(tin[0].t,/Cả 2 máy/);assert.match(tin[0].n,/từ 02:55 ngày 25\/12/);assert.equal(tin[0].k,'ca_cum');
web=403;await buoc();await buoc();assert.equal(tin.length,2);assert.match(tin[1].n,/khoảng 30 phút/);assert.deepEqual(JSON.parse(kho.get('tt')),{hong:0});
kho.set('thu','1');await buoc();await buoc();assert.equal(tin.length,3);assert.equal(JSON.parse(kho.get('thu_kq')).ok,1);
console.log('DAT');
"""


class T(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "may nay khong co node")
    def test_worker(self):
        with tempfile.TemporaryDirectory() as t:
            for ten, s in (("w.mjs", cn.JS), ("t.mjs", THU)):
                with open(os.path.join(t, ten), "w", encoding="utf-8") as f: f.write(s)
            r = subprocess.run(["node", "t.mjs"], cwd=t, capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertIn("DAT", r.stdout, r.stderr[-1500:])

    def test_day_khi_doi(self):
        """Chi day khi danh sach doi; day hong thi 1 gio sau moi thu lai; may khong giu bo canh thi khong lam gi."""
        day, ok = [], [True]
        with tempfile.TemporaryDirectory() as t, mock.patch.object(cn, "BAT", os.path.join(t, "b.json")), \
                mock.patch.object(cn, "_kv", lambda k, v: (day.append(k), ok[0])[1]), mock.patch.object(cn, "doc_kv", lambda k: str(int(time.time() * 1000))), \
                mock.patch.object(cn, "wrangler", lambda *a, **k: (day.append(a[0]), mock.Mock(returncode=0))[1]), mock.patch.object(cn, "noi_dung", lambda: ("k", self.ds)):
            self.ds = "[]"; self.assertFalse(cn.cap_nhat()); self.assertIsNone(cn.tu_kiem()); self.assertEqual(day, [])
            cn._luu({"kv": "x"}); self.assertTrue(cn.cap_nhat()); self.assertFalse(cn.cap_nhat()); self.assertEqual(day, ["thiet_bi", "secret"])
            self.ds = "[1]"; ok[0] = False; self.assertFalse(cn.cap_nhat()); ok[0] = True; self.assertFalse(cn.cap_nhat()); self.assertEqual(len(day), 3)
            cn._luu({**cn._bat(), "hong_luc": 0}); self.assertTrue(cn.cap_nhat()); self.assertEqual(day[3:], ["thiet_bi"])
            self.assertTrue(cn.tu_kiem()); self.assertIsNone(cn.tu_kiem())

    def test_khong_lo_khoa(self):
        khoa, ds = cn.noi_dung()
        if khoa: self.assertNotIn(json.loads(khoa)["d"], ds)
        self.assertNotIn("web.push", cn.JS)


if __name__ == "__main__": unittest.main()
