"""LUOT AI THEO NGAY (12/12/2026) — doc lich su phien Claude (~/.claude/projects/*/*.jsonl) cua MAY NAY, tinh "can nang" token
moi ngay, tach: TU CHAY (task theo lich) / NGUOI DUNG (phien ban hoi) / CHAT WEB / PHU (subagent). Chi doc, khong ton luot.
Can nang ~ chi phi tuong doi = input + cache_ghi*1.25 + cache_doc*0.1 + output*5 (don vi: trieu).
Ghi data/luot_ai/ngay.json (web /app doc). Chay: py -X utf8 scripts/luot_ai.py [so_ngay=21]
"""
from __future__ import annotations
import collections, datetime as dt, glob, json, os, sys, time
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RA = os.path.join(DA, "data", "luot_ai", "ngay.json")


def tinh(so_ngay: int = 21) -> dict:
    goc = os.path.expanduser(r"~\.claude\projects")
    moc = time.time() - so_ngay * 86400
    ngay = collections.defaultdict(lambda: collections.Counter())
    task = collections.defaultdict(lambda: collections.Counter())   # ngay -> {ten task: can nang}
    tep = glob.glob(os.path.join(goc, "*", "*.jsonl")) + glob.glob(os.path.join(goc, "*", "*", "subagents", "*.jsonl"))
    for p in tep:
        if os.path.getmtime(p) < moc: continue
        loai, ten = ("phu" if "subagents" in p else None), ""
        try:
            for x in open(p, encoding="utf-8", errors="replace"):
                try: d = json.loads(x)
                except ValueError: continue
                if loai is None and d.get("type") == "custom-title" and str(d.get("customTitle", "")).startswith("Web:"):
                    loai = "chat_web"; continue
                if loai is None and d.get("type") == "user":
                    m = (d.get("message") or {}).get("content")
                    if isinstance(m, list): m = " ".join(c.get("text", "") for c in m if isinstance(c, dict))
                    m = m or ""
                    if "<scheduled-task name=" in m:
                        loai = "tu_chay"; ten = m.split('<scheduled-task name="', 1)[1].split('"', 1)[0]
                    else: loai = "nguoi_dung"
                if d.get("type") != "assistant": continue
                u = (d.get("message") or {}).get("usage")
                ts = d.get("timestamp", "")
                if not u or not ts: continue
                t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
                if t.timestamp() < moc: continue
                w = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) * 1.25
                     + u.get("cache_read_input_tokens", 0) * 0.1 + u.get("output_tokens", 0) * 5) / 1e6
                ng = t.date().isoformat()
                ngay[ng][loai or "nguoi_dung"] += w
                if loai == "tu_chay": task[ng][ten] += w
        except OSError: continue
    ds = [{"ngay": n, **{k: round(v, 2) for k, v in c.items()}, "tong": round(sum(c.values()), 2),
           "task": {k: round(v, 2) for k, v in task[n].most_common()}} for n, c in sorted(ngay.items())]
    return {"luc": time.strftime("%Y-%m-%d %H:%M"), "may": (json.load(open(os.path.join(DA, "data", "may.json"), encoding="utf-8-sig")) or {}).get("ma_may"), "ds": ds}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    r = tinh(int(sys.argv[1]) if len(sys.argv) > 1 else 21)
    os.makedirs(os.path.dirname(RA), exist_ok=True)
    json.dump(r, open(RA, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{r['may']} — cân nặng token theo ngày (triệu): tự chạy | người dùng | chat web | phụ | tổng")
    for x in r["ds"]:
        print(f"  {x['ngay']}  {x.get('tu_chay', 0):6.1f} | {x.get('nguoi_dung', 0):6.1f} | {x.get('chat_web', 0):5.1f} | {x.get('phu', 0):5.1f} | {x['tong']:6.1f}  "
              + ", ".join(f"{k} {v}" for k, v in list(x["task"].items())[:4]))
