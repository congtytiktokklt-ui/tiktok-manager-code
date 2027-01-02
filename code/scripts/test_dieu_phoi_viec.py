"""Kiem tra chuyen viec, bang chung, nhom thieu mau va lan do sau sua."""
import unittest,datetime as dt,time,sqlite3,tempfile
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import dieu_phoi_viec as d


class BanGiao(unittest.TestCase):
    def setUp(self):
        self.a=SimpleNamespace(buoc='giao',ma='cv',ten='Kiểm số',ai='A',vai='Kỹ thuật',tep='a,b',han=dt.date.today().isoformat(),dat='Đủ mẫu',ban=0,tiep='Đọc số',bang_chung='Sổ hôm nay',phi=None,that=True)
    def test_phien(self):
        a=self.a
        with tempfile.TemporaryDirectory() as p,patch.object(d,'DATA',Path(p)):
            self.assertEqual(d.ghi(a)["ban"],1)
            with self.assertRaises(ValueError): d.ghi(a)
            a.ma='khac';a.tep='B,c'
            with self.assertRaises(ValueError): d.ghi(a)
            a.ma='cv';a.ban=1;a.buoc='chuyen';a.cho_ai='B'
            self.assertEqual(d.ghi(a)['chu'],'B')
            a.ban=2;a.buoc='cho'
            with self.assertRaises(ValueError): d.ghi(a)
            a.ai='B';d.ghi(a);a.ban=3;a.buoc='kiem'
            for a.ai in ['A','B','C']:
                with self.assertRaises(ValueError): d.ghi(a)
            a.bang_chung='Đối chiếu mới';a.phi=1200
            self.assertEqual(len(d.ghi(a)['su_kien']),4)
            self.assertEqual(d.doc(Path(p)/'dieu_phoi/so.json')['cv']['phi'],1200)

    def test_task(self):
        v=dict(khoa='Task|quét',xong=time.time()-120)
        for giay,kq,do in [(-150,"OK",None),(300,"OK",None),(-90,"Đang chạy",None),(-60,"LỖI","loi"),(-50,"OK","ok")]:
            t=dict(ten='quét',lan_cuoi=dt.datetime.fromtimestamp(time.time()+giay).isoformat(),ket_qua=kq)
            x=v.copy();d.kiem_task(x,dict(nhan_vien=[t]))
            self.assertEqual(x.get("do_lai"),do)

    def test_ton(self):
        import mo_rong as m,cum,cau_hinh_ai
        with patch.object(cum,'phu_trach',return_value=True),patch.object(cau_hinh_ai,'kiem',return_value={}),patch.object(m,'cho_phan_bien',return_value=[{}]*21),patch.object(m,'ke_hoach') as tao:
            self.assertFalse(m.giao(False));tao.assert_not_called()

    def test_nang_cap(self):
        import nang_cap as n
        with patch.object(n,'tim',return_value={}),patch.object(n,'khac',side_effect=lambda *a: (['scripts/test_x.py'],[],None)):
            k=dict(ten='Đo',thu_nghiem='Đã thử đúng trường hợp')
            self.assertTrue(n.thieu_bang_chung('nc','.',k))
            self.assertFalse(n.thieu_bang_chung('nc','.',dict(k,do_lai='Sau 24h đối chiếu sổ, còn lỗi thì lùi')))

    def test_dao_chieu(self):
        import so_thi_nghiem as s,web_do as w
        def bai(n,m):
         return [dict(ngay='2026-12-23',tuoi_video_h=72,view_48h=1100 if j<m else 100) for j in range(n)]
        kv={i:bai(3,2) if i<=17 else bai(18,0) for i in range(1,21)}
        kv.update({i:bai(5,2) for i in range(101,121)})
        for n in (20,100):
         t=dict(chinh='pt_1k',T=list(range(1,n+1)),C=list(range(101,101+n)),bat_dau='2026-12-22',ngay_so='2026-12-30',vao={})
         t.update(ma="thu",ten="thu",ten_gon="thu",loai="nhanh",trang_thai="dang_chay",nguon="",buoc_ap="",cach_so="",da_chot=False,chot="")
         c=sqlite3.connect(":memory:")
         c.execute("create table profile_schedules(profile_id int, enabled int)")
         c.executemany("insert into profile_schedules values(?,1)",[(i,) for g in 'TC' for i in t[g]])
         with patch.object(s,'doc',return_value=([t],[])),patch.object(s,'doi_nghien_cuu',return_value={}),patch.object(w,'kho_video',return_value=kv),patch.object(w,'fl_theo_ngay',return_value={}):
          r=s.bang(w,c)['ds'][0]
          self.assertEqual(r['ket_luan'],'thieu_so')
          self.assertAlmostEqual(r['chinh']['gopT'],32.38)
          self.assertTrue(any('hai hướng' in x for x in r['con_thieu']))
          self.assertEqual(any('20/100' in x for x in r['con_thieu']),n==100)
         c.close()

if __name__=='__main__': unittest.main()
