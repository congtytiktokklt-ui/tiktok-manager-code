# -*- coding: utf-8 -*-
"""GUI VIDEO CHO NGUOI DUNG XEM TREN DIEN THOAI (30/12/2026): moi video tu lam phai duoc xem roi moi dang, ma chat web khong gui duoc tep.
Nen nho (720p) vao data/xem_video/, in link web chi admin mo duoc. Khong dang, khong dung ban goc.

    py -X utf8 scripts/gui_video.py <tep.mp4> "<ten hien tren trang>"
"""
import html, json, os, re, subprocess, sys, uuid
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
KHO = os.path.join(DA, "data", "xem_video"); MA = re.compile(r"[0-9a-f]{12}")


def tep(ma):
    """bytes video | None. Chi nhan ma 12 ky tu, khong nhan duong dan."""
    if not MA.fullmatch(ma or ""): return None
    try:
        with open(os.path.join(KHO, ma + ".mp4"), "rb") as f: return f.read()
    except OSError: return None


def trang(ma):
    """Tai ca tep roi phat tu bo nho: iPhone doi may chu tra tung khuc (Range) ma duong chuyen tiep giua hai may khong co."""
    if not MA.fullmatch(ma or "") or not os.path.exists(os.path.join(KHO, ma + ".mp4")): return None
    try:
        with open(os.path.join(KHO, ma + ".json"), encoding="utf-8") as f: ten = json.load(f)["ten"]
    except (OSError, ValueError, KeyError): ten = "Video"
    t = html.escape(ten)
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{t}</title>
<style>body{{margin:0;background:#111;color:#fff;font:16px system-ui;text-align:center}}h1{{font-size:17px;margin:12px 16px}}video{{width:100%;max-height:80vh;background:#000}}p{{margin:12px 16px;color:#ccc}}</style></head>
<body><h1>{t}</h1><video id="v" controls playsinline></video><p id="t">Đang tải video…</p>
<script>fetch('?ma={ma}&tep=1').then(r=>{{if(!r.ok)throw 0;return r.blob()}}).then(b=>{{v.src=URL.createObjectURL(new Blob([b],{{type:'video/mp4'}}));t.textContent='Bấm nút phát để xem.'}}).catch(()=>{{t.textContent='Chưa tải được video. Kéo xuống để tải lại trang.'}})</script></body></html>""".encode()


def gui(nguon, ten):
    import tai_truoc as tt
    from link_web import goc_web, ma_may
    os.makedirs(KHO, exist_ok=True); ma = uuid.uuid4().hex[:12]; dich = os.path.join(KHO, ma + ".mp4")
    subprocess.run([os.path.join(tt.FF, "ffmpeg.exe"), "-v", "error", "-y", "-i", nguon, "-vf", "scale=720:-2", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", dich], check=True, timeout=900, creationflags=0x08000000)
    with open(os.path.join(KHO, ma + ".json"), "w", encoding="utf-8") as f: json.dump({"ten": ten, "goc": os.path.abspath(nguon)}, f, ensure_ascii=False)
    return f"{goc_web()}/may/{ma_may()}/xem-video?ma={ma}"


if __name__ == "__main__":
    sys.path.insert(0, S); sys.stdout.reconfigure(encoding="utf-8")
    print(gui(sys.argv[1], sys.argv[2]))
