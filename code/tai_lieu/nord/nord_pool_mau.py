"""MODULE MAU (chua tich hop) - chia tai khoan + server Nord cho dien thoai.

Muc tieu:
- Moi may 1 lease (acc, server). Khong 2 may cung server.
- Khong tai su dung server trong N ngay (nghia dia).
- Moi acc co tran thiet bi + giu cho PC.
- Acc 407 -> cooldown, khong nhan may moi.
- KHONG luu mat khau. Chi luu id/username/server/trang thai.

Dung trong phone_tiktok:
    pool = NordPool(
        duong_dan=CH.THU_MUC_DATA + "/nord_pool.json",
        ds_acc=NP.ds_tai_khoan_nord,
        lay_server=lambda nuoc: ...,          # list [{hostname, load, city}]
        host_pc=lambda: NP.host_dang_dung_pc(),
    )
    cfg = pool.chia(serial, "US")             # {loai, nuoc, server, nord_account_id}
    pool.xac_nhan(serial, ip_info)
    pool.loi(serial, "upstream_407")
"""
from __future__ import annotations

import json
import os
import threading
import time
from contextlib import contextmanager


class HetSlot(RuntimeError):
    """Khong con tai khoan/server hop le."""


class KhongCoServer(RuntimeError):
    """Khong con server trong cho quoc gia nay."""


class NordPool:
    def __init__(
        self,
        duong_dan: str,
        ds_acc,
        lay_server,
        host_pc=None,
        *,
        toi_da_thiet_bi_moi_acc: int = 3,
        giu_cho_pc: int = 2,
        load_max: int = 50,
        ngay_khong_dung_lai_server: int = 30,
        nghi_407_giay: int = 900,
        tien_to_acc: str = "PHONE",
    ):
        self.duong_dan = duong_dan
        self._ds_acc = ds_acc
        self._lay_server = lay_server
        self._host_pc = host_pc or (lambda: set())
        self.toi_da = int(toi_da_thiet_bi_moi_acc)
        self.giu_pc = int(giu_cho_pc)
        self.load_max = int(load_max)
        self.ngay_nghia_dia = int(ngay_khong_dung_lai_server)
        self.nghi_407 = int(nghi_407_giay)
        self.tien_to_acc = (tien_to_acc or "").upper()
        self._khoa = threading.RLock()
        self._du_lieu = self._doc()

    # ------------------------------------------------------------ luu tru
    def _mac_dinh(self) -> dict:
        return {
            "phien_ban": 1,
            "cau_hinh": {
                "toi_da_thiet_bi_moi_acc": self.toi_da,
                "giu_cho_pc": self.giu_pc,
                "load_max": self.load_max,
                "ngay_khong_dung_lai_server": self.ngay_nghia_dia,
                "nghi_407_giay": self.nghi_407,
            },
            "tai_khoan": {},
            "thue": {},
            "nghia_dia": {},
        }

    def _doc(self) -> dict:
        if not os.path.exists(self.duong_dan):
            return self._mac_dinh()
        try:
            with open(self.duong_dan, encoding="utf-8") as f:
                d = json.load(f)
            if not isinstance(d, dict):
                raise ValueError
            d.setdefault("cau_hinh", self._mac_dinh()["cau_hinh"])
            d.setdefault("tai_khoan", {})
            d.setdefault("thue", {})
            d.setdefault("nghia_dia", {})
            return d
        except Exception:
            return self._mac_dinh()

    def _ghi(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.duong_dan)), exist_ok=True)
        tam = f"{self.duong_dan}.{os.getpid()}.tmp"
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(self._du_lieu, f, ensure_ascii=False, indent=1)
        os.replace(tam, self.duong_dan)

    @contextmanager
    def _giu(self):
        with self._khoa:
            self._du_lieu = self._doc()
            yield
            self._ghi()

    # ------------------------------------------------------------ tien ich
    def _bay_gio(self) -> float:
        return time.time()

    def _acc_pool(self) -> list[dict]:
        ds = [dict(a) for a in (self._ds_acc() or []) if a.get("id") and a.get("username")]
        if not ds:
            return []
        co_nhan = [a for a in ds if str(a.get("label", "")).upper().startswith(self.tien_to_acc)]
        return co_nhan or ds

    def _acc_map(self) -> dict[int, dict]:
        return {int(a["id"]): a for a in self._acc_pool()}

    def _host_dang_dung(self) -> set[str]:
        host = {x.get("server") for x in self._du_lieu["thue"].values() if x.get("server")}
        host |= {h for h in (self._host_pc() or set()) if h}
        now = self._bay_gio()
        giu = self.ngay_nghia_dia * 86400
        for h, x in list(self._du_lieu["nghia_dia"].items()):
            if now - float(x.get("nha_luc", 0)) < giu:
                host.add(h)
            else:
                del self._du_lieu["nghia_dia"][h]
        return host

    def _tai_acc(self, acc_id: int) -> int:
        return sum(1 for x in self._du_lieu["thue"].values() if int(x.get("acc", 0)) == int(acc_id))

    def _con(self, acc: dict) -> int:
        return self.toi_da - self.giu_pc - self._tai_acc(int(acc["id"]))

    def _chon_acc(self) -> dict:
        ds = []
        now = self._bay_gio()
        for a in self._acc_pool():
            c = self._con(a)
            if c <= 0:
                continue
            tk = self._du_lieu["tai_khoan"].setdefault(str(a["id"]), {})
            if float(tk.get("nghi_den", 0)) > now:
                continue
            ds.append((c, self._tai_acc(int(a["id"])), int(a["id"]), a))
        if not ds:
            raise HetSlot(
                "Het slot Nord: khong con tai khoan du cho (toi da %d thiet bi/acc, giu %d cho PC)"
                % (self.toi_da, self.giu_pc)
            )
        ds.sort(key=lambda x: (-x[0], x[1], x[2]))
        return ds[0][3]

    def _chon_server(self, nuoc: str, dung: set[str], city: str | None = None) -> dict:
        ds = self._lay_server(nuoc) or []
        ds = [s for s in ds if s.get("hostname")]
        if city:
            ds = [s for s in ds if (s.get("city") or "").lower() == city.lower()] or ds
        ds = [s for s in ds if int(s.get("load", 999)) <= self.load_max]
        ds = [s for s in ds if s["hostname"] not in dung]
        if not ds:
            raise KhongCoServer("Het server Nord trong cho %s (load <= %d)" % (nuoc, self.load_max))
        ds.sort(key=lambda s: (int(s.get("load", 999)), s.get("city") or "", s["hostname"]))
        return ds[0]

    # ------------------------------------------------------------ API chinh
    def chia(self, serial: str, nuoc: str, city: str | None = None) -> dict:
        """Cap lease moi hoac tra lease cu neu con hop le."""
        nuoc = (nuoc or "US").upper()
        with self._giu():
            cu = self._du_lieu["thue"].get(serial)
            if cu and cu.get("nuoc") == nuoc and cu.get("server") and not cu.get("loi_lien_tiep"):
                acc = self._acc_map().get(int(cu["acc"]))
                if acc and float(self._du_lieu["tai_khoan"].get(str(acc["id"]), {}).get("nghi_den", 0)) <= self._bay_gio():
                    return self._cfg(cu, acc)

            # Cap lai: server cu vao nghia dia, khong tai su dung
            if cu and cu.get("server"):
                self._du_lieu["nghia_dia"][cu["server"]] = {
                    "nha_luc": self._bay_gio(),
                    "ly_do": "cap_lai",
                }

            acc = self._chon_acc()
            dung = self._host_dang_dung()
            sv = self._chon_server(nuoc, dung, city)
            lease = {
                "ten_may": serial,
                "acc": int(acc["id"]),
                "server": sv["hostname"],
                "nuoc": nuoc,
                "thanh_pho": sv.get("city") or "",
                "luc": self._bay_gio(),
                "xac_nhan_luc": 0,
                "loi_lien_tiep": 0,
            }
            self._du_lieu["thue"][serial] = lease
            self._du_lieu["tai_khoan"].setdefault(str(acc["id"]), {})
            return self._cfg(lease, acc)

    def _cfg(self, lease: dict, acc: dict) -> dict:
        return {
            "loai": "nord",
            "nuoc": lease.get("nuoc", "US"),
            "server": lease["server"],
            "nord_account_id": int(acc["id"]),
            "thanh_pho": lease.get("thanh_pho", ""),
        }

    def xac_nhan(self, serial: str, ip_info: dict | None = None):
        with self._giu():
            x = self._du_lieu["thue"].get(serial)
            if not x:
                return
            x["xac_nhan_luc"] = self._bay_gio()
            x["loi_lien_tiep"] = 0
            x["ip"] = (ip_info or {}).get("ip", "")
            x["nuoc_ip"] = (ip_info or {}).get("nuoc", "")

    def loi(self, serial: str, loi: str = ""):
        """Ghi loi; neu 407/Proxy die -> cooldown acc + danh dau lease loi."""
        with self._giu():
            x = self._du_lieu["thue"].get(serial)
            if not x:
                return
            x["loi_lien_tiep"] = int(x.get("loi_lien_tiep", 0)) + 1
            x["loi_cuoi"] = (loi or "")[:200]
            low = (loi or "").lower()
            if "407" in low or "proxy die" in low or "aborted" in low:
                acc_id = str(x.get("acc"))
                tk = self._du_lieu["tai_khoan"].setdefault(acc_id, {})
                tk["nghi_den"] = self._bay_gio() + self.nghi_407
                tk["loi_cuoi"] = (loi or "")[:200]
                tk["cap_nhat"] = self._bay_gio()

    def nha(self, serial: str, ly_do: str = "go_proxy"):
        with self._giu():
            x = self._du_lieu["thue"].pop(serial, None)
            if x and x.get("server"):
                self._du_lieu["nghia_dia"][x["server"]] = {
                    "nha_luc": self._bay_gio(),
                    "ly_do": ly_do,
                }

    def doi_server(self, serial: str, nuoc: str | None = None, city: str | None = None) -> dict:
        """Giu acc, doi server. Khong dung khi may dang dang nhap TikTok (tuy policy)."""
        with self._giu():
            cu = self._du_lieu["thue"].get(serial)
            if not cu:
                raise HetSlot("May chua co lease Nord")
            acc = self._acc_map().get(int(cu["acc"]))
            if not acc:
                raise HetSlot("Khong tim thay acc Nord cua may")
            nuoc = (nuoc or cu.get("nuoc") or "US").upper()
            self._du_lieu["nghia_dia"][cu["server"]] = {"nha_luc": self._bay_gio(), "ly_do": "doi_server"}
            sv = self._chon_server(nuoc, self._host_dang_dung(), city)
            cu.update({
                "server": sv["hostname"],
                "nuoc": nuoc,
                "thanh_pho": sv.get("city") or "",
                "luc": self._bay_gio(),
                "xac_nhan_luc": 0,
                "loi_lien_tiep": 0,
            })
            return self._cfg(cu, acc)

    def tinh_trang(self) -> dict:
        with self._giu():
            now = self._bay_gio()
            accs = []
            for a in self._acc_pool():
                tk = self._du_lieu["tai_khoan"].get(str(a["id"]), {})
                accs.append({
                    "id": int(a["id"]),
                    "nhan": a.get("label", ""),
                    "dang_dung": self._tai_acc(int(a["id"])),
                    "toi_da": self.toi_da - self.giu_pc,
                    "nghi_con": max(0, int(float(tk.get("nghi_den", 0)) - now)),
                })
            tong_slot = sum(x["toi_da"] for x in accs)
            return {
                "acc": accs,
                "thue": len(self._du_lieu["thue"]),
                "tong_slot": tong_slot,
                "canh_bao": "Het slot Nord" if len(self._du_lieu["thue"]) >= tong_slot else "",
            }


# ------------------------------------------------------------------ tu kiem
if __name__ == "__main__":
    import tempfile

    ACC = [
        {"id": 1, "label": "PHONE 1", "username": "u1"},
        {"id": 2, "label": "PHONE 2", "username": "u2"},
        {"id": 3, "label": "Acc PC", "username": "upc"},
    ]
    fake_servers = {
        "US": [
            {"hostname": "us1.proxy.nordvpn.com", "load": 10, "city": "Seattle"},
            {"hostname": "us2.proxy.nordvpn.com", "load": 5, "city": "Dallas"},
            {"hostname": "us3.proxy.nordvpn.com", "load": 70, "city": "Dallas"},
            {"hostname": "us4.proxy.nordvpn.com", "load": 20, "city": "Miami"},
            {"hostname": "us5.proxy.nordvpn.com", "load": 30, "city": "Miami"},
            {"hostname": "us6.proxy.nordvpn.com", "load": 15, "city": "Phoenix"},
            {"hostname": "us7.proxy.nordvpn.com", "load": 25, "city": "Phoenix"},
        ]
    }

    with tempfile.TemporaryDirectory() as td:
        pool = NordPool(
            os.path.join(td, "nord_pool.json"),
            ds_acc=lambda: ACC,
            lay_server=lambda nuoc: fake_servers.get(nuoc, []),
            host_pc=lambda: {"us9.proxy.nordvpn.com"},
            toi_da_thiet_bi_moi_acc=2,
            giu_cho_pc=0,
        )
        # 1) Khong duoc lay server load 70
        a = pool.chia("may1", "US")
        b = pool.chia("may2", "US")
        assert a["server"] != b["server"], "trung server"
        assert {a["server"], b["server"]}.isdisjoint({"us3.proxy.nordvpn.com"}), "lay server load > 50"
        # 2) acc PC khong duoc dung khi co acc PHONE
        assert a["nord_account_id"] in (1, 2) and b["nord_account_id"] in (1, 2)
        # 3) 2 acc x 2 slot = 4; may thu 5 phai bao het
        pool.chia("may3", "US")
        pool.chia("may4", "US")
        try:
            pool.chia("may5", "US")
            raise AssertionError("phai bao HetSlot")
        except HetSlot:
            pass
        # 4) 407 -> cooldown acc, may khac khong nhan acc do
        pool.loi("may1", "upstream_407")
        tt = pool.tinh_trang()
        acc1 = next(x for x in tt["acc"] if x["id"] == 1)
        assert acc1["nghi_con"] > 0, "acc 1 phai cooldown"
        # 5) nha may2 -> server vao nghia dia, khong cap lai
        sv2 = pool._du_lieu["thue"]["may2"]["server"]
        pool.nha("may2")
        pool.nha("may3")
        c = pool.chia("may6", "US")
        assert c["server"] != sv2, "server vua nha khong duoc cap lai"
        # 6) doi server giu acc
        truoc = c["nord_account_id"]
        d = pool.doi_server("may6")
        assert d["nord_account_id"] == truoc and d["server"] != c["server"]
        # 7) doc lai file van con trang thai
        pool2 = NordPool(os.path.join(td, "nord_pool.json"), lambda: ACC, lambda n: fake_servers[n])
        assert "may6" in pool2._du_lieu["thue"]
        print("TU KIEM OK: chia deu, tran slot, 407 cooldown, nghia dia, doi server, luu file")
