# -*- coding: utf-8 -*-
"""GUI VIDEO CHO NGUOI DUNG XEM TREN DIEN THOAI (30/12/2026): moi video tu lam phai duoc xem roi moi dang, ma chat web khong gui duoc tep.
Nen nho (720p) vao data/xem_video/, in link web chi admin mo duoc. Khong dang, khong dung ban goc.

    py -X utf8 scripts/gui_video.py <tep.mp4> "<ten hien tren trang>"
"""
import html, json, os, re, subprocess, sys, uuid
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
KHO = os.path.join(DA, "data", "xem_video"); MA = re.compile(r"[0-9a-f]{12}")


def _tim(ma):
    """(duong dan, ten) | None. Chi nhan ma 12 ky tu, khong nhan duong dan. 01/01: ca video day chuyen cat dung de xem (video_tu_lam.py)."""
    if not MA.fullmatch(ma or ""): return None
    p = os.path.join(KHO, ma + ".mp4")
    if os.path.exists(p):
        try:
            with open(os.path.join(KHO, ma + ".json"), encoding="utf-8") as f: return p, json.load(f)["ten"]
        except (OSError, ValueError, KeyError): return p, "Video"
    import video_tu_lam
    x = video_tu_lam.ban_nhap().get(ma)
    return (x["tep"], f"#{x['nick']}" + (f" · Phần {x['phan']}" if x["phan"] else "")) if x else None


def tep(ma):
    """bytes video | None."""
    try:
        with open(_tim(ma)[0], "rb") as f: return f.read()
    except (OSError, TypeError): return None


def trang(ma):
    """Tai ca tep roi phat tu bo nho: iPhone doi may chu tra tung khuc (Range) ma duong chuyen tiep giua hai may khong co."""
    x = _tim(ma)
    try: t, n = html.escape(x[1]), os.path.getsize(x[0])
    except (OSError, TypeError): return None
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{t}</title>
<style>body{{margin:0;background:#111;color:#fff;font:16px system-ui;text-align:center}}h1{{font-size:17px;margin:12px 16px}}video{{width:100%;max-height:76vh;background:#000}}p{{margin:12px 16px;color:#ccc}}button{{min-height:44px;padding:0 18px;border:0;border-radius:10px;font:600 15px system-ui;margin:0 4px}}</style></head>
<body><h1>{t}</h1><video id="v" controls playsinline></video><p id="t" role="status">Đang tải video…</p><button onclick="history.back()">‹ Quay lại</button><button id="l" hidden onclick="location.reload()">Tải lại</button>
<script>const N={n};(async()=>{{try{{const r=await fetch('?ma={ma}&tep=1');if(!r.ok)throw 0;const d=r.body.getReader(),k=[];let c=0;
for(;;){{const x=await d.read();if(x.done)break;k.push(x.value);c+=x.value.length;t.textContent='Đang tải '+Math.min(100,Math.floor(100*c/N))+'% của '+Math.ceil(N/1e6)+' MB'}}
if(c<N)throw 0;v.src=URL.createObjectURL(new Blob(k,{{type:'video/mp4'}}));t.textContent='Bấm nút phát để xem.'}}catch(x){{t.textContent='Chưa tải được video.';l.hidden=false}}}})()</script></body></html>""".encode()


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
