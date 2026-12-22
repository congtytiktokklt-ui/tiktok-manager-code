"""Kiem thu bang du lieu gia. Khong mo ho so, khong goi may kia."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
from contextlib import redirect_stdout
import io

import kiem_cum
import so_cum
import kho_kenh
import tim_99_link
import san_kenh_no
import soi_chi_so_studio as studio


class KiemCum(unittest.TestCase):
    def test_lenh_studio(self):
        a = studio.tham_so(["--bung-no", "--that"])
        self.assertEqual((a.so, a.bung_no), (5, 30))
        self.assertEqual(studio.tham_so(["--bung-no", "7", "--that"]).bung_no, 7)
        self.assertEqual(studio.tham_so([]).bung_no, 0)
        self.assertTrue(studio.tham_so(["--thu", "--that"]).thu)
        cfg = kiem_cum.doc(kiem_cum.GOC / "scripts/tac_vu_cum.json")
        lenh = next(x["lenh"] for x in cfg["ds"] if "soi_chi_so_studio.py" in x.get("lenh", ""))
        self.assertEqual(studio.tham_so(lenh.split()[1:]).bung_no, 30)

    def test_dieu_phoi_mo_coi(self):
        import sys, time
        sys.path.insert(0, str(kiem_cum.GOC))
        from tool_profile import dieu_phoi as dp
        cu = time.time() - dp.TUOI_MO_COI - 60
        with patch.object(dp, "_song", return_value=False):
            self.assertTrue(dp.la_mo_coi({"pid": 1, "profile": 514, "viec": "soi_chi_so_studio.py", "luc": cu}))
            self.assertFalse(dp.la_mo_coi({"pid": 1, "profile": 514, "viec": "doc_bio.py", "luc": cu}))
            self.assertFalse(dp.la_mo_coi({"pid": 1, "profile": 514, "viec": "chay.py", "luc": time.time()}))
        with patch.object(dp, "_song", return_value=True):
            self.assertFalse(dp.la_mo_coi({"pid": 1, "profile": 514, "viec": "chay.py", "luc": cu}))
        self.assertFalse(dp.la_mo_coi({}))

    def test_studio_khong_lay_mot_bai_hai_lan(self):
        with tempfile.TemporaryDirectory() as tm, patch.object(studio,"KHO",tm):
            p = Path(tm,"kho_video.jsonl")
            p.write_text(chr(10).join(json.dumps(dict(aweme="a",play=i)) for i in [1,2]))
            self.assertEqual(studio.doc_kho(), [dict(aweme="a",play=2)])

    def test_tac_vu_thieu_va_bi_dung(self):
        mau = [dict(ten="a"), dict(ten="b")]
        x = kiem_cum.so_tac_vu([dict(ten="a",ket_qua="dừng giữa chừng (quá giờ)")],mau)
        self.assertEqual(x["thieu"], ["b"])
        self.assertEqual(x["loi"], ["a"])
        self.assertEqual(kiem_cum.so_tac_vu([],mau)["doc"],0)

    def test_lich_su_tach_may(self):
        ngay = dt.date(2026,12,17)
        ds = [dict(ma=ma,ngay=(ngay-dt.timedelta(days=i)).isoformat(),ty_loi=v)
              for ma,i,v in [("M1",0,20),("M1",2,2),("M1",2,4),("M1",8,90),("M2",1,8)]]
        ra = kiem_cum.xu_huong(ds,ngay)
        self.assertEqual(ra["M1"]["truoc"]["ty_loi"],dict(ngay=1,tb=4))
        self.assertIsNone(ra["M2"])

    def test_thieu_so_dang_khong_tinh_khong_loi(self):
        self.assertIsNone(so_cum.rut({"ok24": 100})["ty_loi"])
        self.assertEqual(so_cum.rut({"ok24": 100, "loi24": 0})["ty_loi"],0)

    def test_so_cu_khong_ghi_de(self):
        with tempfile.TemporaryDirectory() as tm, patch.object(so_cum,"LS",str(Path(tm,"ls"))), patch.object(
                so_cum,"RA",str(Path(tm,"kq"))), patch.object(so_cum.cum,"may_nay",return_value={"ma_may":"M1"}), patch.object(
                so_cum.cum,"tong_quan_ca_cum",return_value=[dict(song=True,ma_may="M2",chi_so={"ngay":"2020-01-01"})]):
            ra = so_cum.chay()
            self.assertIn("chưa coi là mới",ra)
            self.assertNotIn("giống nhau",ra)
            self.assertEqual(so_cum.doc_ls(),[])

    def test_hau_to_khong_bo_sot_tu_thu_21(self):
        goc = [str(i) for i in range(21)]
        xong = {g+" shorts" for g in goc}|{g+" viral shorts" for g in goc[:20]}
        self.assertEqual(tim_99_link.chon_duoi(goc,["shorts"],xong),["viral shorts"])
        with patch.dict(tim_99_link.TEN_CHU_DE, {"20":"thu"}):
            self.assertEqual(tim_99_link.chu_de_cua(dict(key="20 viral shorts")),"thu")

    def test_chay_thu_khong_ghi_de(self):
        import nghien_cuu_yt
        with tempfile.TemporaryDirectory() as tm, patch.object(san_kenh_no,"NC_DIR",tm), patch.object(
                san_kenh_no,"sinh_tu_khoa",return_value=([],[])), patch.object(
                kho_kenh,"kenh_trong_app",return_value=set()), patch.object(
                tim_99_link.t,"bo_tranh",return_value=set()), patch.object(
                tim_99_link.t,"tung_dong",return_value=[]), redirect_stdout(io.StringIO()):
            p=Path(tm,"san_kenh_no_moi_nhat.json")
            p.write_text("goc")
            self.assertFalse(san_kenh_no.chay(False)["that"])
            self.assertEqual(p.read_text(),"goc")
            self.assertEqual(list(Path(tm).iterdir()),[p])

    def test_buoc_loi_khong_bao_ok(self):
        import tim_99_link
        with tempfile.TemporaryDirectory() as tm, patch.object(kho_kenh,"DA",tm), patch.object(
                kho_kenh,"dem",return_value=(160,{})), patch.object(kho_kenh,"kho",return_value=[]), patch.object(
                kho_kenh,"thieu_theo_chu_de",return_value={}), patch.object(
                tim_99_link.t,"tung_dong",return_value=[]), patch.object(
                kho_kenh.subprocess,"run",side_effect=[Mock(stdout=""),Mock(returncode=1)]+[Mock(returncode=0)]*5), redirect_stdout(io.StringIO()):
            self.assertEqual(kho_kenh.tim(150),1)
            k = kiem_cum.doc(Path(tm,"data/gan_kenh/lan_tim.json"))
            self.assertEqual([b["ma"] for b in k["buoc"]],[1,0,0,0,0,0])
            self.assertEqual(k["buoc"][2]["tep"], "tim_99_link.py")


if __name__ == "__main__":
    unittest.main()
