"""Tính CHÍNH XÁC sức chứa lịch 0h–23h59 theo luật 16/10 và dựng lịch 1000 profile.

Profile mới đăng theo chu kỳ 8 giờ: mốc b (0..479 phút) → slot b, b+480, b+960.
Khi đó số slot mới ở phút m chỉ phụ thuộc x[m mod 480] = số profile mới có mốc đó.
Luật khung: mọi 3 phút liền nhau (cũ + mới) <= TRAN
  ⇔ x[w]+x[w+1]+x[w+2] <= R[w] = TRAN − max_k(slot cũ trong khung w+480k), vòng tròn 480.
Quy hoạch động trên vòng 480 phút cho ra số profile mới TỐI ĐA (đúng tuyệt đối với chu kỳ 8 giờ).

python xep_1000.py <profiles.db> <nord_thanh_pho_us.json> <nord_us_api.json> <ra.json>
"""
import sys, json, sqlite3, collections

db, city_file, api_file, ra = sys.argv[1:5]
c = sqlite3.connect(db)
city = {s["hostname"]: ct for ct, lst in json.load(open(city_file, encoding="utf-8")).items() for s in lst}
cu = []
for pid, host, ts in c.execute("""select p.id,p.proxy_host,s.time_slots from profile_schedules s
        join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null"""):
    cu.append((pid, host, city.get(host), [int(t[:2]) * 60 + int(t[3:]) for t in json.loads(ts)]))
N_MOI = 1000 - len(cu)
e = [0] * 1440
for *_, ss in cu:
    for m in ss: e[m] += 1
E3 = [e[t] + e[(t + 1) % 1440] + e[(t + 2) % 1440] for t in range(1440)]


def R_cua(tran):
    return [tran - max(E3[w + 480 * k] for k in range(3)) for w in range(480)]


def toi_da(R, V=5):
    """Max Σx, x[w]+x[w+1]+x[w+2] <= R[w] trên vòng 480, 0<=x<=V. DP cố định (x0,x1)."""
    n, best = 480, -1
    for x0 in range(V + 1):
        for x1 in range(V + 1):
            dp = {(x0, x1): x0 + x1}
            for b in range(2, n):
                moi = {}
                for (a1, a2), v in dp.items():
                    for x in range(V + 1):
                        if a1 + a2 + x > R[b - 2]: break
                        k = (a2, x)
                        if moi.get(k, -1) < v + x: moi[k] = v + x
                dp = moi
            for (a1, a2), v in dp.items():  # đóng vòng: khung 478 và 479
                if a1 + a2 + x0 <= R[478] and a2 + x0 + x1 <= R[479]:
                    best = max(best, v)
    return best


print(f"Profile dang chay: {len(cu)}, {sum(e)} slot | can them {N_MOI} profile moi = {3 * N_MOI} slot | tong can {sum(e) + 3 * N_MOI} slot")
print("\n1) TRAN LY THUYET (xep lai tu dau ca ngay): chia 1440 phut thanh 480 khung 3 phut roi nhau")
for tran in (6, 7, 8):
    print(f"   tran {tran}/3 phut: toi da {480 * tran} slot/ngay = {480 * tran // 3} profile x 3 bai")
print("\n2) GIU NGUYEN LICH 221 PROFILE CU, them profile moi chu ky 8 gio (quy hoach dong, so CHINH XAC):")
for tran in (6, 7, 8):
    R = R_cua(tran)
    m = toi_da(R)
    print(f"   tran {tran}/3 phut: them toi da {m} profile moi -> tong {len(cu) + m} profile")

# 3) dựng lịch cụ thể 1000 profile, trần 7: rót đều từng vòng, bước nhảy 7 phút để rải đều
TRAN = 7
R = R_cua(TRAN)
x = [0] * 480
thu_tu = [(i * 7) % 480 for i in range(480)]  # 7 và 480 nguyên tố cùng nhau → đi hết 480 mốc
tong = 0
while tong < N_MOI:
    them = 0
    for b in thu_tu:
        if tong >= N_MOI: break
        if all(x[w % 480] + x[(w + 1) % 480] + x[(w + 2) % 480] + 1 <= R[w % 480] for w in (b - 2, b - 1, b)):
            x[b] += 1; tong += 1; them += 1
    if them == 0: break
print(f"\n3) DUNG LICH 1000 profile (tran {TRAN}): rot duoc {tong}/{N_MOI} profile moi; so profile moi moi moc: {collections.Counter(x)}")

# gán thành phố + server riêng, chung thành phố cách >=5 phút
da_dung = {h for _, h, _, _ in cu}
sv = collections.defaultdict(list)
for s in json.load(open(api_file, encoding="utf-8")):
    h = s["hostname"].replace(".nordvpn.com", ".proxy.nordvpn.com")
    if h not in da_dung: sv[s["locations"][0]["country"]["city"]["name"]].append(h)
chan = collections.defaultdict(set)  # thành phố → các phút đã có slot
for _, h, ct, ss in cu:
    if ct:
        for m in ss: chan[ct].add(m)
moi, loi_tp = [], 0
for b in range(480):
    for _ in range(x[b]):
        ms = [b, b + 480, b + 960]
        ung = [t for t in sv if sv[t] and all(abs((m - s + 720) % 1440 - 720) >= 5 for m in ms for s in chan[t])]
        if not ung: loi_tp += 1; continue
        t = max(ung, key=lambda t: len(sv[t]) - 3 * len(chan[t]) / 3)
        h = sv[t].pop()
        for m in ms: chan[t].add(m)
        moi.append((20000 + len(moi), h, t, ms))
lich = [(p, h, ct, ss) for p, h, ct, ss in cu] + moi
print(f"   gan thanh pho: {len(moi)} profile moi, khong tim duoc thanh pho: {loi_tp}")

# kiểm lại toàn bộ theo luật
cnt = [0] * 1440
for *_, ss in lich:
    for m in ss: cnt[m] += 1
vp_khung = sum(1 for w in range(1440) if cnt[w] + cnt[(w + 1) % 1440] + cnt[(w + 2) % 1440] > TRAN)
kc = lambda a, b: min(abs(a - b) % 1440, 1440 - abs(a - b) % 1440)
sl = [(m, p, h, ct) for p, h, ct, ss in lich for m in ss]
sl.sort()
vp_tp = vp_sv = 0
for i in range(len(sl)):
    for j in range(i + 1, i + 200):
        a, b = sl[i], sl[j % len(sl)]
        if kc(a[0], b[0]) >= 20: break
        if a[1] == b[1]: continue
        if a[2] == b[2]: vp_sv += 1
        elif a[3] and a[3] == b[3] and kc(a[0], b[0]) < 5: vp_tp += 1
print(f"   KIEM LAI: {len(lich)} profile, {sum(cnt)} slot | khung 3 phut >{TRAN}: {vp_khung} | chung TP <5 phut: {vp_tp} | chung server <20 phut: {vp_sv}")
print(f"   moi phut: {collections.Counter(cnt)} (so slot: so phut) | moi gio: min {min(sum(cnt[h*60:(h+1)*60]) for h in range(24))}, max {max(sum(cnt[h*60:(h+1)*60]) for h in range(24))}")
print(f"   ghi chu: {vp_tp} cap chung TP <5 phut nam trong lich CU (neu co) — profile moi deu da tranh")
json.dump([{"profile": p, "host": h, "city": ct, "slots": ss} for p, h, ct, ss in lich], open(ra, "w", encoding="utf-8"), ensure_ascii=False)
