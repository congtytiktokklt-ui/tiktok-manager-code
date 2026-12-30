import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import dang_bu
import hieu_qua_kenh as hq
import san_kenh_no as san
import soi_chi_so_studio as soi


class HieuQua(unittest.TestCase):
    def test_khong_lan_mau(self):
        ds = {"2026-12-14":{1:4,2:3}, "2026-12-17":{1:5,2:2,3:999},
              "2026-12-20":{1:5,3:1000,4:90}}
        a,b,_ = hq.sau_cai_to(ds, dt.date(2026,12,20), {1,2,3,4})
        self.assertEqual([a[k] for k in ("mau","truoc","tang","thieu","moi","moi_tang","dat")],
                         [1,1,0,1,1,1,1])
        self.assertTrue(b["cho"])
        lo = hq.mau_lo({1:[dict(tuoi_video_h=24,play=5)],2:[dict(tuoi_video_h=25,play=0)]},
                         [1,2],{1:True,2:False})
        self.assertEqual((lo["bai_do"],lo["khong_xem"]),(1,0))

    def test_cung_ten_khac_lan_gan(self):
        gan = {3: ("a", dt.datetime(2026, 12, 10, 12).astimezone())}
        r = dict(kenh="a", tao="2026-12-10T12:10")
        ds = [dict(r, tao="2026-12-10T11:59"), dict(r, kenh="b"), r, dict(r, da_xoa=True)]
        self.assertEqual(hq.loc({3: ds, 4: ds}, gan), {3: [r]})

    def test_cung_nick_va_cung_lan_do(self):
        with tempfile.TemporaryDirectory() as tmp:
            tep = Path(tmp, "s")
            d = dict(pid=1, aweme="1", luc="10:00", follow_moi=0, view_studio=1100)
            ds = [d, dict(d, luc="11:00", follow_moi=None), dict(d, pid=2, follow_moi=30),
                  dict(d, luc="09:00", follow_moi=6), dict(d, luc="12:00", view_studio=0)]
            tep.write_text("\n".join(map(json.dumps, ds))+"\n{", encoding="utf8")
            kv = {p: [dict(aweme=1, st_follow_moi=77)] for p in [1, 2, 3]}
            hq.ghep(kv, hq.studio([tep]))
            self.assertEqual([v[0]["st_follow_moi"] for v in kv.values()], [0, 30, None])
            self.assertEqual(kv[1][0]["st_view"], 1100)

    def test_khong_lay_mot_nick_dai_dien(self):
        kv = {p: [dict(pid=p, st_follow_moi=f, st_view=1000)] * n
              for p, f, n in [(1, 100, 10), (2, 1, 1), (3, 0, 1)]}
        def bang(con):
            return hq.bang(kv, dict.fromkeys(kv, "a"), dict.fromkeys(kv,"b"), con)[0]
        self.assertFalse(bang({1, 2}))
        self.assertEqual(bang(set(kv))[0]["fl_1k_tv"], 1)

    def test_doi_kenh_thieu_moc(self):
        hom = dt.date(2026, 12, 13)
        doi = dict.fromkeys([1, 2, 3], hom - dt.timedelta(days=3))
        gan = dict.fromkeys([1, 2], ("a", dt.datetime(2026,12,10).astimezone()))
        ds = {"2026-12-07": {1:1, 2:3}, "2026-12-10": {1:0, 2:4}, "2026-12-13": {1:10}}
        k, = hq.sau_doi(ds, hom, doi, set(doi), gan)
        self.assertEqual([k[t] for t in ("mau","truoc","tang","nhanh","thieu","khac")], [1,0,1,1,1,1])

    def test_giu_tran_mau(self):
        luc = (dt.datetime.now().astimezone()-dt.timedelta(days=3)).isoformat()
        ds = [dict(pid=p, tao=luc, aweme=str(p), play=200, view_48h=p, rieng_tu=False, da_xoa=False)
              for p in range(30)]
        chon, _ = soi.chon_video(ds, 5, {5}, {6}, uu_tien={4:100, 5:110, 6:120, 7:80})
        self.assertEqual(len(chon), 10)
        self.assertTrue({4, 7, 0, 29} <= {x["pid"] for x in chon})

    def test_tim_kenh_co_chuyen_doi(self):
        r = dict(yt_title="x", st_follow_moi=4, st_view=2000)
        kv = {1:[dict(r, st_follow_moi=0), dict(r, risk=True), dict(r, st_view=20000), r]}
        ds = san.chon_mau(kv, {1:"a"}, {1:"b"}, {("a","b"):1}, {1})
        self.assertEqual(len(ds), 1)
        self.assertEqual(ds[0]["ty_le"], 2)
        ds = san.chia_deu([dict(key=k) for k in "aaaaaabbccc"], 5)
        self.assertEqual("".join(x["key"] for x in ds), "abcab")

    def test_bo_khi_lich_su_doi(self):
        x = dict(pid=3, lan=1, ai=True, lang="en", proxy=False, loi_id=123)
        for ds, ket_qua in [([],False), ([dict(x,loi_id=124)],False), ([x],True)]:
            with patch.object(dang_bu, "ung_vien", return_value=(ds, {})):
                self.assertEqual(dang_bu.con_thieu(Mock(), {}, x, 0), ket_qua)


if __name__ == "__main__": unittest.main()
