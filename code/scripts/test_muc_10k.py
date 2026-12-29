"""Thu tren mau nho, khong kich dang bai."""
import datetime as dt
import sqlite3
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import muc_10k as m
import su_co_dang


class Thu(unittest.TestCase):
    def test_doi_nhip_khong_tinh_thieu_va_dat_la_tut(self):
        ngay = m.HAN-dt.timedelta(days=10)
        fl = {(ngay-dt.timedelta(days=i)).isoformat():dict(enumerate(v)) for i,v in (
            (0,[9900,9900,9900,10000]),(3,[9870,9870,9899,9800]),(7,[9830,9830,9899,9700]),
            (1,[9890,9890,9890,9990,9890]),(4,[9860,9880,9860,9800,9860]),(8,[9820,9880,9820,9700,9820]))}
        _, b = m.do(fl,ngay,set(range(5)))
        self.assertEqual(m.doi_nhip(fl,ngay,set(range(5)),b),dict(mau=4,giu=1,vao=1,tut=1,dat=1))

    def test_xep_chung_dung_phan_con_thieu(self):
        ngay = m.HAN-dt.timedelta(days=10)
        fl = {(ngay-dt.timedelta(days=i)).isoformat():d for i,d in (
            (0,{1:9900,2:9800,3:9700,4:9999}), (3,{1:9870,2:9741,3:9600}),
            (7,{1:9830,2:9661,3:9600}))}
        _, bang = m.do(fl,ngay,set(fl[ngay.isoformat()]))
        self.assertIsNone(bang[4]["hut12"])
        self.assertEqual(bang[2]["hut12"],40)
        def may(ids,dat):
            return dict(luc=3000, k10=dat,nhip=dict(ngay=ngay.isoformat(),han=m.HAN.isoformat(),doc=20),
                        uu_tien=[dict(bang[i],loi=i==2,thieu=False) for i in ids])
        ds={"M1":may([1,3],22),"M2":may([1,2,3],25)}
        r=m.chia_viec(ds,set(ds),ngay,3000)
        self.assertEqual((r["can"],r["kip"],r["thieu"],r["vuong"]),(3,2,1,1))
        self.assertEqual([(x["may"],x["pid"],x["them"]) for x in r["ds"]],
                         [("M1",1,0),("M2",1,0),("M2",2,1)])
        self.assertEqual(r["can_moi_ngay"],40)
        self.assertIn("hut12",ds["M1"]["uu_tien"][0])
        self.assertIn("cho",m.chia_viec(ds,{"M1","M2","M3"},ngay,3000))
        self.assertIn("cho",m.chia_viec(ds,set(ds),ngay,4900))
        self.assertIn("cho",m.chia_viec(ds,set(ds),m.HAN,3000))
        ds["M1"]["k10"]=25
        self.assertEqual(m.chia_viec(ds,set(ds),ngay,3000)["ds"],[])
        ds["M2"]["nhip"]["ngay"]="2026-12-01"
        self.assertIn("cho",m.chia_viec(ds,set(ds),ngay,3000))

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
