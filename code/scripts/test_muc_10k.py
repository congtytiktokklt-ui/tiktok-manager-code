"""Thu tren mau nho, khong kich dang bai."""
import datetime as dt
import sqlite3
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import muc_10k as m
import canh_dang
import su_co_dang


class Thu(unittest.TestCase):
    def test_dung_moc_va_thieu_so(self):
        ngay = m.HAN-dt.timedelta(days=10)
        ds = {(ngay-dt.timedelta(days=i)).isoformat():d for i,d in (
              (0,{1:10000,2:9900,3:9800,4:9000,5:-1,6:10000}),
              (1,{1:9999,2:9900}), (3,{2:9870,3:7800}), (7,{2:9830,3:7800}))}
        k,b = m.do(ds,ngay,{1,2,3,4,5})
        self.assertEqual([k[x] for x in ("doc","dat","moi","mau","du","kip")],[4,1,1,2,2,1])
        self.assertEqual(b[2]["can"],10)
        self.assertFalse(b[3]["kip"])
        self.assertIsNone(b[4]["nhip"])
        self.assertIsNone(m.do({m.HAN.isoformat():{1:9000}},m.HAN,{1})[1][1]["can"])

    def test_hang(self):
        ds = [dict(pid=i,loi_id=i,lan=1,proxy=False) for i in range(8)]
        ds[6]["lan"]=2
        ds[7]["proxy"]=True
        x=dict(kip=True,fl=9900,tang=90,nhip=12)
        y=dict(kip=False,fl=1200,tang=200,nhip=1)
        ra=[v["pid"] for v in m.thu_tu(ds,{6:x,5:y,7:x})]
        self.assertEqual(ra[:3],[6,5,0])
        self.assertEqual(ra[-1],7)
        self.assertEqual(sorted(ra),list(range(8)))

    def test_gioi_han(self):
        d=dict(gan=dict(tong=30,tai=10),truoc=dict(tong=30,tai=1),
               ngan=dict(tong=10,ok=8),hoc=dict(mau=20,ok=18),cho="")
        self.assertEqual(su_co_dang.han_muc(d),9)
        d["ngan"]["ok"]=5
        self.assertEqual(su_co_dang.han_muc(d),3)
        d["cho"]="tai"
        self.assertEqual(su_co_dang.han_muc(d),0)

    def test_hong_khong_tao_so_trong(self):
        with tempfile.TemporaryDirectory() as t:
            ngay=dt.date.today()
            (Path(t)/ngay.strftime("%d%m.json")).write_text("{",encoding="utf8")
            with self.assertRaises(ValueError):
                m.doc_ngay(ngay,t)

    def test_bu_do_dang(self):
        c=sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        c.execute("create table post_history(id,profile_id,source,result,error,posted_at)")
        t=dt.datetime.now(dt.timezone.utc)
        tt={"3":dict(ket_qua="cho_xac_nhan",gui=t.isoformat(timespec="milliseconds"),sau=10)}
        def them(i,n,nguon="scheduler"):
            c.execute("insert into post_history values(?,3,?,'success','',?)",
                      (i,nguon,(t+dt.timedelta(minutes=n)).isoformat()))
        them(9,1)
        them(11,1,"manual")
        them(12,50)
        self.assertFalse(m.doi_chieu(c,tt))
        them(13,5)
        self.assertTrue(m.doi_chieu(c,tt))
        self.assertEqual(m.tinh_bu(tt)["ok"],1)
        tt["3"]["ket_qua"]="chua_ro"
        them(14,7)
        self.assertFalse(m.doi_chieu(c,tt))

    def test_canh(self):
        tb,d=Mock(),{}
        def chay(luc,loi,tong=20):
            canh_dang.canh_tai(d,dict(ngan=dict(tong=tong,tai=loi,ok=tong-loi),cho=""),"M1",tb,luc)
        chay(1,6)
        chay(301,6)
        tb.bao.assert_not_called()
        chay(601,5)
        tb.bao.assert_called_once()
        chay(1201,0,0)
        tb.quen.assert_not_called()
        chay(1501,0)
        chay(2101,0)
        tb.quen.assert_called_once()
        self.assertEqual(tb.bao.call_count,2)

    def test_nhom_thu(self):
        import nhom_thu
        with tempfile.TemporaryDirectory() as t, patch.object(nhom_thu,"DATA",Path(t)), patch("so_thi_nghiem.doc") as doc:
            doc.return_value=([dict(da_chot=False,T=[1],C=[2],ngay_so="2099-10-10"),
                               dict(da_chot=True,T=[3],C=[4],ngay_so="2099-10-10")],[])
            self.assertEqual(nhom_thu.tn_dang_chay(),{1,2})

    def test_uu_tien_nhieu_nick(self):
        import lua_chu_de as l
        x=dict(cd="a",mau=20,tv=6,diem=2,deu=1)
        self.assertEqual(l.uu_tien({"a":1},{"manh":[x]})["a"],1.25)
        x["deu"]=3
        self.assertEqual(l.uu_tien({"a":1},{"manh":[x]})["a"],1.5)
        self.assertEqual(l.uu_tien({"a":0},{"manh":[x]})["a"],0)

    def test_ba_bai_va_studio(self):
        ngay=m.HAN-dt.timedelta(days=10)
        bang={p:dict(pid=p,fl=9900,tang=t) for p,t in enumerate([30,29,None,0])}
        bai=[dict(bai_thu=i,ngay=(ngay-dt.timedelta(days=4)).isoformat(),
                  view_48h=1000 if i in (1,5) else 90,st_view=2000,st_follow_moi=0)
             for i in range(1,7)]
        kv={0:bai,1:bai[1:],2:bai[:3],3:bai+[bai[0]]}
        r=m.phan_tich(bang,{0:8,1:9,2:13,3:9},kv,ngay)
        self.assertEqual([r["mau"],r["kip"],r["studio"]],[3,1,3])
        self.assertEqual([x["mau"] for x in r["nhom"]],[1,1])
        self.assertEqual(r["sau"][1],dict(mau=1,dat=1))
        self.assertEqual([v["pid"] for v in r["nhanh"]],[0,1])
        self.assertEqual(len(r["kem"]),3)

    def test_tang_bai_dung_so_chung(self):
        import tang_bai
        with patch.object(tang_bai,"doc_nhom_thu",return_value={12}) as nh:
            self.assertEqual(tang_bai.tn_dang_chay(),{12})
            nh.assert_called_once_with()

    @unittest.skipUnless(shutil.which("node"),"Can node")
    def test_web(self):
        import web_app
        js=web_app.JS_HOM_NAY.split("function tinhHinh")[0]+r"""
const assert=require('node:assert/strict'),DS_MAY=[{ma:'M1'},{ma:'M2'}],f=String,nk=(m,p)=>m+'#'+p;
const k={ngay:'nay',doc:12,bat:14,dat:1,dich:50,han:'2027-01-23',con:2,du:4,kip:2,
  vuong:[],dau:[{pid:3}],goi_y:[{cd:'<img>'}],thu:{},moc:[1,2,3]};
const x={dieu_hanh:{dich:k}};
const a=bang10k([x,x],'nay');
assert.match(a,/2 \/ 50/);assert.match(a,/M2#3/);assert.doesNotMatch(a,/<img>/);
assert.match(bang10k([x,null],'nay'),/Chưa tính tổng/);
assert.doesNotMatch(bang10k([x,null],'nay'),/1 \/ 50/);
assert.match(bang10k([x,x],'mai'),/Chưa có số quét/);
k.phan={mau:1,kip:0,nhanh:[{pid:10,fl:9000,tang:300,he:5}],studio:0,
 nhom:[{mau:0},{mau:0}],sau:[{mau:0},{mau:0}]};
k.dich=4;
assert.match(bang10k([x,x],'nay'),/gấp 5 lần/);
assert.doesNotMatch(bang10k([x,null],'nay'),/gấp 5 lần/);
"""
        r=subprocess.run(["node","-"],input=js,capture_output=True,encoding="utf8",timeout=10)
        self.assertEqual(r.returncode,0,r.stderr)

    def test_khong_gui_lai_khi_mat_phan_hoi(self):
        import dang_bu
        c=sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        c.executescript("""
            create table profiles(id,deleted_at);
            insert into profiles values(1,null);
            create table profile_schedules(profile_id,time_slots,use_ai_content,ai_target_lang,enabled);
            insert into profile_schedules values(1,'["10:00"]',0,'en',1);
            create table post_history(id,profile_id,posted_at,source,result,error);
        """)
        nay=dt.datetime.now(dt.timezone.utc).isoformat()
        c.execute("insert into post_history values(123,1,?,'scheduler','failed','Không thể tải video')",(nay,))
        with patch("tinh_hinh_dang_bai.acc_da_ban",return_value=set()),patch(
             "su_co_dang.doc",return_value={}),patch("su_co_dang.han_muc",return_value=None),patch(
             "dang_bu.phut_toi_khung",return_value=(50,30)):
            self.assertEqual(len(dang_bu.ung_vien(c,{})[0]),1)
            for ket in ("cho_xac_nhan","chua_ro"):
                tt={"1":dict(ket_qua=ket,loi_id=123,bu_luc="00:00")}
                self.assertEqual(dang_bu.ung_vien(c,tt)[0],[])
            c.execute("insert into post_history values(124,1,?,'scheduler','success','')",(nay,))
            self.assertFalse(dang_bu.ung_vien(c,{})[0])

    def test_giu_khoa(self):
        import dang_bu,sys
        with tempfile.TemporaryDirectory() as t,patch.object(dang_bu,"KHOA",str(Path(t)/"k")),patch.object(
                sys,"argv",["dang_bu.py","--that"]),patch.object(dang_bu,"chay") as chay:
            chay.side_effect=lambda *a: dang_bu.main()
            dang_bu.main()
            chay.assert_called_once()


if __name__=="__main__":
    unittest.main()
