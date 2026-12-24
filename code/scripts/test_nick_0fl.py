"""24/12: #24 that 619 fl bi 1 lan quet doc ra 0 -> bi de xuat bo va tat lich oan."""
import datetime as dt, os, sqlite3, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nick_0fl as n


class T(unittest.TestCase):
    def chay(self, bao_ve, gan_day):
        c = sqlite3.connect(":memory:"); cu = (dt.date.today() - dt.timedelta(days=30)).isoformat() + "T00:00:00Z"
        c.executescript("create table folders(id, name); create table profiles(id, folder_id, deleted_at);"
                        "create table profile_schedules(profile_id, enabled); create table post_history(profile_id, posted_at, result);")
        c.execute("insert into folders values(1, 'Acc đang nuôi')")
        for p in gan_day:
            c.execute("insert into profiles values(?, 1, null)", (p,)); c.execute("insert into profile_schedules values(?, 1)", (p,))
            c.execute("insert into post_history values(?, ?, 'success')", (p, cu))
        with mock.patch.object(n, "_doc_quet", lambda: ({p: 0 for p in gan_day}, "x")), mock.patch.object(n, "_nick_bao_ve", lambda: bao_ve), \
             mock.patch.object(n, "_fl_gan_day", lambda k: {p: v[-k:] for p, v in gan_day.items()}), \
             mock.patch.object(n, "doc_luat", lambda tao=False: dict(n.LUAT_MAC_DINH)), mock.patch.object(n, "_kenh_da_doi", lambda: ({}, {})), \
             mock.patch.object(n, "_luu_lich_su_khoi_tao", lambda that=False: ({}, 0)), mock.patch.object(n.db_app, "ket_noi", lambda: c):
            return {x["pid"]: x["trang_thai"] for x in n.tinh()}

    def test_chi_bo_nick_0_that(self):
        self.assertEqual(self.chay({24, 5}, {24: [532, 574, 0], 5: [0, 0, 0], 297: [16, 17, 0], 6: [17, 0, 0], 7: [17, 0, 0, 0], 122: [0, 0, 0], 8: []}),
                         {24: "bao_ve", 5: "bao_ve", 297: "nghi_doc_sai", 6: "nghi_doc_sai", 7: "de_xuat_bo", 122: "de_xuat_bo", 8: "de_xuat_bo"})

    def test_khong_doc_duoc_tep_bao_ve_thi_dung(self):
        with mock.patch.object(n, "DA", os.path.join(n.DA, "khong_co")), self.assertRaises(OSError): n._nick_bao_ve()


if __name__ == "__main__": unittest.main()
