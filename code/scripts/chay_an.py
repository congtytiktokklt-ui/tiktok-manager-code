"""CHAY AN 1 lenh cmd cua task Windows (29/12/2026, nguoi dung: cua so den bat len, chiem chuot). 0 luot AI.
Task goi:  pythonw.exe -X utf8 "...\\scripts\\chay_an.py" /c "<lenh cu>"
→ chay dung `cmd.exe /c "<lenh cu>"` khong cua so (lenh con dung chung nen cung an), tra lai dung ma thoat cho task.
Task bi dung / qua gio → tat ca lenh con tat theo (nhu cua so den cu); chay xong binh thuong → viec con de lai chay nen thi giu.
Chuong trinh phai song tiep du task bi dung (Tiktok Manager): mo kem co 0x01000000 (tach khoi job).
Doc dong lenh THO de giu nguyen dau nhay, >> va &&. Dat task: vao_cum.py (task moi), an_cua_so.py (task da co)."""
import ctypes, subprocess
from ctypes import wintypes as w
k = ctypes.windll.kernel32
k.GetCommandLineW.restype = ctypes.c_wchar_p
k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
TAT_THEO, CHO_TACH = 0x2000, 0x800


class Gioi(ctypes.Structure):   # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    _fields_ = [("a", ctypes.c_int64 * 2), ("co", w.DWORD), ("b", ctypes.c_size_t * 2), ("c", w.DWORD), ("d", ctypes.c_size_t),
                ("e", w.DWORD * 2), ("io", ctypes.c_uint64 * 6), ("f", ctypes.c_size_t * 4)]


def duoi(tho: str) -> str:
    return tho.split('chay_an.py"', 1)[1].strip()


def dat_co(job, co) -> bool:
    g = Gioi(); g.co = co
    return bool(k.SetInformationJobObject(job, 9, ctypes.byref(g), ctypes.sizeof(g)))


if __name__ == "__main__":
    job = k.CreateJobObjectW(None, None)
    if job and dat_co(job, TAT_THEO | CHO_TACH): k.AssignProcessToJobObject(job, k.GetCurrentProcess())
    ma = subprocess.call("cmd.exe " + duoi(k.GetCommandLineW()), creationflags=0x08000000)
    if job: dat_co(job, CHO_TACH)   # xong binh thuong: khong tat viec con chay nen
    k.ExitProcess(ctypes.c_uint(ma & 0xFFFFFFFF))
