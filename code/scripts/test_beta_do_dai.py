"""Nick beta nao con dang bai duoi 1 phut: phan loai, dong o trang Hom nay, bang o Lam video. Khong mo app.   py -X utf8 scripts/test_beta_do_dai.py"""
import json, os, shutil, sqlite3, subprocess, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_beta as k


def _db():
    c = sqlite3.connect(":memory:")
    c.executescript("create table profiles(id);create table profile_schedules(profile_id,enabled,video_source,youtube_url,folder_path);create table channel_videos(profile_id,status,source,local_path);")
    for p, bat, nguon, kenh, thu in ((1, 1, "local", "@Dai", "C:\\x\\data\\beta_dai\\nick\\1"), (2, 1, "youtube", "@Ngan", ""), (3, 0, "youtube", "@Tat", ""), (4, 1, "local", "@TaiSan", "C:\\x\\data\\tai_san\\nick\\4"), (5, 1, "youtube", "@VonDai", "")):
        c.execute("insert into profiles values(?)", (p,)); c.execute("insert into profile_schedules values(?,?,?,?,?)", (p, bat, nguon, f"https://www.youtube.com/{kenh}/shorts", thu))
    c.execute("insert into profiles values(6)")   # chua co lich
    c.executemany("insert into channel_videos values(?,?,?,?)", [(1, "pending", "local", "C:\\x\\a.mp4"), (1, "pending", "local", "C:\\x\\b.mp4"), (1, "posted", "local", "C:\\x\\c.mp4"), (1, "pending", "youtube", None), (2, "pending", "youtube", None)])
    return c


SO = {"1": {"a": {"luc": 9, "giay": 20}}, "2": {"a": {"luc": 1, "giay": 5}, "b": {"luc": 4, "giay": 90}, "c": {"luc": 3, "giay": 30}, "d": {"luc": 2, "giay": 70}},
      "5": {"a": {"luc": 1, "giay": 5}, "b": {"luc": 4, "giay": 90}, "c": {"luc": 3, "giay": 61}, "d": {"luc": 2, "giay": 70}, "e": {"luc": 9}}}


class PhanLoai(unittest.TestCase):
    def test_kieu(self):
        d = {x["pid"]: x for x in k.do_dai(_db(), {1, 2, 3, 4, 5, 6, 99}, SO, {"1": {"bai": [{"tep": "a.mp4", "giay": 129}, {"tep": "b.mp4", "giay": 80}]}})}
        self.assertEqual({p: x["kieu"] for p, x in d.items()}, {1: "dai", 2: "ngan", 3: "tat", 4: "chua", 5: "dai", 6: "tat"})   # 1 vua doi kenh: bai cu ngan, bai cho da dai
        self.assertEqual((d[1]["cho"], d[1]["cho_giay"], d[1]["kenh"]), (2, 80, "@Dai")); self.assertEqual(d[2]["giay"], [90, 30, 70]); self.assertEqual((d[2]["cho"], d[2]["cho_giay"]), (1, None))
        d = k.do_dai(_db(), {1}, {}, {"1": {"bai": [{"tep": "a.mp4", "giay": 129}]}}); self.assertEqual((d[0]["giay"], d[0]["cho_giay"]), ([], None))   # 1 bai chua ro do dai → khong khoe so

    def test_tom(self):
        dai = [{"pid": 1, "kieu": "dai"}, {"pid": 2, "kieu": "ngan"}]
        with patch.object(k, "dai_nay", return_value=[]): self.assertIsNone(k.tom())
        with patch.object(k, "dai_nay", return_value=dai):
            with patch.object(k, "doc", return_value={}): t = k.tom(); self.assertEqual((t["ngan"], t["dai"], t["do"], t["luc"]), (1, 1, None, None))   # chua soi = None, khong phai 0
            with patch.object(k, "doc", return_value={"luc": "2026-12-29 17:37", "nick": [{"muc": "do"}, {"muc": "xanh"}]}): self.assertEqual(k.tom()["do"], 1)


@unittest.skipUnless(shutil.which("node"), "Can Node")
class Ve(unittest.TestCase):
    def _node(self, ma):
        r = subprocess.run(["node", "-"], input="const assert=require('node:assert/strict');" + ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])

    def test_hom_nay(self):
        import web_nay as n
        self._node("const ADMIN=false,DS_MAY=[{ma:'M1'},{ma:'M2'}],localStorage={getItem(){return null},setItem(){}},document={addEventListener(){},getElementById:()=>({}),visibilityState:'visible'},dat=()=>{},BAN_DAU={may:{M1:{ma:'M1',luc:1},M2:{ma:'M2',luc:1}}};" + n.JS + """
assert.equal(dongBeta(),'');   // may chua co so / khong co nick beta → khong hien dong
const luc=t=>new Date(Date.now()-t*36e5+7*36e5).toISOString().slice(0,16).replace('T',' ');
D.M1.beta={nick:25,ngan:6,dai:12,tat:7,chua:0,do:3,luc:luc(5)};D.M2.beta={};let h=dongBeta();
assert.ok(h.includes('6 nick dưới 1 phút')&&h.includes('12 nick đăng bài trên 1 phút')&&h.includes('3 nick cần xử lý')&&h.includes('den vang')&&h.includes('muc=lv')&&!h.includes('Số soi cũ'));
D.M1.beta={nick:25,ngan:0,dai:25,tat:0,chua:0,do:0,luc:luc(5)};assert.ok(dongBeta().includes('den xanh')&&!dongBeta().includes('dưới 1 phút'));
D.M1.beta.luc=luc(50);assert.ok(dongBeta().includes('Số soi cũ từ')&&dongBeta().includes('den vang'));
D.M1.beta.luc=null;D.M1.beta.do=null;assert.ok(dongBeta().includes('chưa soi lỗi')&&!/NaN|null|undefined/.test(dongBeta()));""")

    def test_lam_video(self):
        import web_chu_de, web_key
        self._node("let KS=null;const ADMIN=false,DS_MAY=[{ma:'M1'}],f=n=>String(n),e=s=>String(s??'').replace(/</g,'&lt;'),nk=(m,p)=>'#'+p,kyLay=()=>KS;"
                   + next(x for x in web_chu_de.JS_DAU.splitlines() if x.startswith("const hang=")) + web_key.JS_KEY + """
assert.ok(kyBeta().includes('Đang lấy'));KS=[null];assert.ok(kyBeta().includes('Chưa lấy được số'));KS=[{soi:null}];assert.equal(kyBeta(),'');
const nick=[{pid:1,muc:'xanh',y:[],thieu:[],bat:true,tien:0,view:5,truoc:6,bai7:3,dai7:1}],d={luc:'2026-12-29 17:37',may:'M1',nick};
KS=[{soi:d}];assert.ok(kyBeta().includes('Chăm sóc')&&!kyBeta().includes('Độ dài'));   // may kia chua nhan ban moi
d.dai=[{pid:1,kieu:'ngan',kenh:'@<b>',giay:[12,13],cho:4,cho_giay:null},{pid:2,kieu:'dai',kenh:'@D',giay:[],cho:6,cho_giay:72},{pid:3,kieu:'dai',kenh:'',giay:[90],cho:0,cho_giay:null},{pid:4,kieu:'tat',kenh:'@T',giay:[5],cho:9,cho_giay:null}];
let h=kyBeta();assert.ok(h.includes('1 nick còn đăng bài dưới 1 phút')&&h.includes('2 nick đăng bài trên 1 phút')&&h.includes('1 nick tắt lịch')&&h.includes('dài 12, 13 giây')&&h.includes('ngắn nhất 72 giây')&&h.includes('Hết bài chờ')&&!h.includes('@<b>')&&!/undefined|NaN|null/.test(h));
d.dai=d.dai.slice(1);assert.ok(kyBeta().includes('Không còn nick nào đăng bài dưới 1 phút'));""")


if __name__ == "__main__": unittest.main()
