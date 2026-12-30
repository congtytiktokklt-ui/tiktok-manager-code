import sqlite3
import unittest
from unittest.mock import patch

import mo_bai as m


class ThuMoBai(unittest.TestCase):
    def setUp(self):
        ten=["🔥","watch till the end","#shorts","Paper toy folding tips",
             "Build a paper boat","How to draw flowers on paper"]
        self.q=[(i,str(i),t,None,0,i) for i,t in enumerate(ten)]

    def test_xep(self):
        self.assertEqual(m.chon(self.q,3,[],{})["ids"],["5","4","3"])
        self.assertIsNone(m.chon(self.q[::-1],3,[],{}))
        self.assertIsNone(m.chon(self.q[:5],1,[],{}))
        self.assertIsNone(m.chon(self.q+[self.q[1]],1,[],{}))

    def test_loai(self):
        for s in ["Part 04 How to draw flowers","Follow me for more","#tutorial"]:
            q=self.q[:-1]+[(5,"5",s,None,0,5)]
            self.assertIsNone(m.chon(q,1,[],{}))
        self.assertTrue(m.trung_y("Oddly Satisfying Lawn Edge Trim","Satisfying Lawn Edge Trimming"))
        self.assertFalse(m.trung_y("Paper boat","Paper flower"))

    def test_tin_hieu(self):
        ds=[dict(st_view=4000,st_follow_moi=f,yt_title=t) for f,t in
            [(6,"Paper flower"),(1,"Paper boat"),(None,"Paper")]]
        tin=m.tin_hieu(ds)
        self.assertEqual([tin[k] for k in ["paper","flower","boat"]],[0,1,-1])

    def test_tinh_lai(self):
        x=dict(tt="khac_du_kien",url="kenh",bat_dau=4)
        self.assertTrue(m.tinh_lai(x,"kenh",4))
        self.assertFalse(m.tinh_lai(x,"kenh",5))
        self.assertFalse(m.tinh_lai(x,"khac",4))
        self.assertFalse(m.tinh_lai(dict(x,tinh_lai=True),"kenh",4))
        self.assertFalse(m.tinh_lai(dict(x,tt="dang_xep"),"kenh",4))

    def test_do(self):
        c=sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        c.executescript("""
            create table profile_schedules(profile_id,enabled,youtube_url);
            insert into profile_schedules values(7,1,'kenh');
            create table post_history(profile_id,video_id,source,result,posted_at);
            insert into post_history values
              (7,'a','scheduler','success','2026-12-23T10:00:00Z'),
              (7,'b','scheduler','failed','2026-12-23T11:00:00Z'),
              (7,'c','scheduler','success','2026-12-20T05:00:00Z'),
              (7,'d','scheduler','success','2026-12-23T12:00:00Z');
        """)
        so=dict(pid=7,so=3,nhom="kem",url="kenh",tt="da_tra",luc_xep="2026-12-23T08:00:00+00:00",
                luc="2026-12-25T00:00:00+00:00",ids=list("abc"),nen=dict(xem=20000,tang=5))
        kv={7:[dict(yt_id=t,view_48h=1500,st_view=2000,st_follow_moi=3) for t in "abcd"]}
        with patch.object(m,"doc_so",return_value=[so]):
            r=m.theo_doi(c,{7:1},kv)[0]
            self.assertEqual(r["truoc"],.25)
            self.assertEqual((r["dang"],r["dat"],r["fl"],r["xem"]),(1,1,3,2000))
            self.assertIsNone(m.theo_doi(c,{7:1},{})[0]["fl"])
            so["url"]="khac"
            self.assertEqual(m.theo_doi(c,{7:1},kv),[])


if __name__ == "__main__": unittest.main()
