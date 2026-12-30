import datetime as dt
import unittest
from unittest.mock import patch
import lua_chu_de as l


def dong(p, cd, tang, cuoi):
    return dict(pid=p,cd=cd,ngach="?",tuoi=12,dau=1,bai=8,tang=tang,cuoi=cuoi,giu=False,
                view_tv=200,xem=2000,ro=True)


class Thu(unittest.TestCase):
    def test_web_chay_ngam(self):
        import subprocess,sys
        from pathlib import Path
        ma = """import sys
sys.stdout = None
import lua_chu_de as l
from unittest.mock import patch
class KetNoi:
    def close(self): pass
with patch("db_app.ket_noi",return_value=KetNoi()), patch.object(l,"kiem_lich",return_value=({},set())), patch("pathlib.Path.read_text",return_value='{"nick":{}}'):
    r=l.doc({},{},{},{},"2026-12-22",True)
    assert "loi_doc" not in r
"""
        p=subprocess.run([sys.executable,"-X","utf8","-c",ma],cwd=Path(__file__).parent,
                         capture_output=True,encoding="utf8",timeout=15)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_nhom_va_ngoai_le(self):
        ds = ([dong(p,"hài",0,0) for p in range(20)]
              + [dong(p,"xe/máy móc",7,3) for p in range(20,40)]
              + [dong(p,"ít",2,1) for p in range(40,45)])
        ds[0]["tang"] = 5000
        ds[1]["giu"] = True
        ds[2]["ro"] = False
        bang = l.so_sanh(ds,set())
        self.assertNotIn("ít",bang)
        self.assertTrue(bang["hài"]["yeu"])
        self.assertTrue(bang["xe/máy móc"]["manh"])
        ra,_,_ = l.goi_y(ds,bang)
        self.assertFalse(any(x["pid"] in (0,1) for x in ra))
        self.assertFalse(next(x for x in ra if x["pid"]==2)["uu_tien"])
        self.assertTrue(any(x["uu_tien"] and x["doi"]=="xe/máy móc" for x in ra))
        self.assertNotIn("xe/máy móc",l.so_sanh(ds,{"xe/máy móc"}))

    def test_mot_dot_khong_du(self):
        ds = [dong(i,"a",9,0) for i in range(10)]+[dong(i,"b",0,0) for i in range(10,30)]
        self.assertFalse(l.so_sanh(ds,set())["a"]["manh"])

    def test_thu_tach_khoi_de_xuat_manh(self):
        ds=[dong(i,"A",1 if i<12 else 0,1 if i<12 else 0) for i in range(20)]
        ds+=[dong(i,"B",0,0) for i in range(20,30)]
        ra,manh,_=l.goi_y(ds,l.so_sanh(ds,set()))
        self.assertFalse(manh)
        self.assertTrue(all(x["thu"] and not x["uu_tien"] for x in ra if x["cd"]=="B"))
        self.assertTrue(any(x["doi"]=="A" for x in ra))

    def test_khac_tuoi_khong_keo_nhau_len(self):
        ds = [dong(i,"a",9,0) for i in range(10)]+[dong(i,"b",0,0) for i in range(10,30)]
        for x in ds[:10]:
            x.update(dau=20,cuoi=5)
        self.assertFalse(l.so_sanh(ds,set())["a"]["manh"])

    def test_trong_so(self):
        ts={"hai - fail":2,"xe - may moc":.5,"quan su - chien tranh":0,"khac":1}
        self.assertEqual(l.uu_tien(ts,{}),ts)
        so=dict(manh=[dict(cd=k,mau=22,diem=1.5,tv=6) for k in ["quân sự","xe/máy móc"]],
                yeu=[dict(cd="hài",mau=20)])
        moi=l.uu_tien(ts,so)
        self.assertGreaterEqual(moi["xe - may moc"],1)
        self.assertLess(moi["hai - fail"],1)
        self.assertEqual(moi["quan su - chien tranh"],0)
        self.assertEqual(ts["hai - fail"],2)

    def test_thieu_va_chuyen_kenh(self):
        ds=range(1,10)
        fl={n:{p:1 for p in ds} for n in ("2026-12-15","2026-12-19","2026-12-22")}
        del fl["2026-12-15"][1]
        kv={p:[dict(kenh="@a",chu_de="hai - fail",ngay=f"2026-12-{n}",play=0 if p==7 else 35,
                    yt_title="funny moments") for n in range(15,22)] for p in ds}
        lich=dict.fromkeys(ds,"https://www.youtube.com/@a/shorts")
        lich[2]="https://www.youtube.com/@ab/shorts"
        gan=dict.fromkeys(ds,("@a",dt.datetime(2026,11,22)))
        gan[3]=("@a",dt.datetime(2026,12,21))
        kv[4]=kv[4][:3]
        r=l.lap(fl,kv,gan,dict.fromkeys(ds,12),"2026-12-22",lich,{5},{6},set())
        self.assertEqual((r["tong"],r["du"],r["thieu"],r["loi"],r["giu"]),(9,2,4,2,1))
        self.assertEqual([x["pid"] for x in r["ds"]],[8,9])
        self.assertTrue(all(not x["doi"] for x in r["ds"]))

    def test_chon_kenh_moi(self):
        import gan_kenh_moi as g
        def kenh(k,ten):
            return dict(chu_de=k,cid=ten,ngach_nho=ten)
        ds=[kenh("hai - fail","hai"),kenh("xe - may moc","oto"),kenh("xe - may moc","xe dap")]
        so=dict(lech={"xe/máy móc|xe dap":2}, manh=[dict(cd="xe/máy móc",mau=22,diem=2,tv=6)],
                yeu=[dict(cd="hài",mau=20)])
        with patch.object(g.kho_kenh,"da_duyet",return_value=ds), patch.object(l,"so_moi",return_value=so), \
              patch.object(g.kho_kenh,"doc_danh_gia_cd",return_value=dict(cam=[],trong_so={"xe - may moc":.5,"hai - fail":2})):
            self.assertEqual([x["cid"] for x in g.chon_kenh(4,True)],["xe dap","oto"])
            self.assertEqual([x["cid"] for x in g.chon_kenh(4,True,["xe dap"])],["oto"])
            so["lech"]["xe/máy móc|oto"]=-1
            self.assertEqual([x["cid"] for x in g.chon_kenh(4,True)],["xe dap"])

    def test_tra_ma_dung_may(self):
        import shutil, subprocess, web_chu_de
        if not shutil.which("node"):
            self.skipTest("Can node")
        js=web_chu_de.JS_DAU.split("phHoa=")[0].rstrip().rstrip(",")+"\nlet locRaSoat="+web_chu_de.JS_CD.split("let locRaSoat=")[1].split("document.addEventListener")[0]
        r=subprocess.run(["node","-"],input=js+"""
const DS_MAY=[{ma:'M1'},{ma:'M2'}];
const nk=(may,pid)=>'#'+pid,vn=s=>s;   // ham chung cua web_app
const assert=require('node:assert/strict');
const mot={pid:4,kenh:'<abc>',doi:'xe',tang:0,uu_tien:true};
const ds=[{ra_soat:{ds:[mot,{...mot,pid:41}]}},{ra_soat:{ds:[{...mot,uu_tien:false,thu:true}]}}];
locRaSoat='#4';
const html=raSoatHTML(ds);
assert(!html.includes('#41') && html.includes('#4') && !html.includes('<abc>'));
assert(html.includes('M1') && html.includes('M2') && html.includes('Thử xe'));
assert(raSoatHTML([ds[0],null]).includes('Chưa đủ dữ liệu'));
""",encoding="utf8",capture_output=True,timeout=10)
        self.assertEqual(r.returncode,0,r.stderr)


if __name__ == "__main__": unittest.main()
