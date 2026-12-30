"""06/12: NGACH TOT/KEM theo chu de (chi doc kho_video). Ghi data/ngach_tot_kem_0612.md/.json (ten theo ngay). Chay moi sang qua buoi_sang."""
import os,sys,datetime as _dt
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8")
_NG=_dt.datetime.now().strftime("%d%m")
import json,statistics as S,collections
import db_app, hieu_qua_kenh as hq
# 22/12: lay thu muc theo TEN, tinh MOI nick dang nuoi (truoc ghi cung pid<348 + folder 2 -> bo sot 816/1130 nick M1, 748/934 nick M2)
_c=db_app.ket_noi(); NUOI={i for i, in _c.execute("select p.id from profiles p join folders f on f.id=p.folder_id where f.name='Acc đang nuôi' and p.deleted_at is null")}; _c.close()
if not NUOI: raise SystemExit("Không thấy nick nào trong thư mục 'Acc đang nuôi' → không ghi đè kết quả cũ")
L=[json.loads(l) for l in open('data/kho_video/kho_video.jsonl',encoding='utf-8')]
d={}
for r in L: d[(r['pid'],r['aweme'])]=r
L=[r for r in d.values() if (r.get('tuoi_video_h') or 0)>=24 and r.get('ngay')>='2026-11-29' and r['pid'] in NUOI]
nick=collections.defaultdict(list)
# 28/12: gom theo (nick, kenh luc dang), nick doi kenh khong tron bai kenh cu vao kenh moi
for r in L:
    if r.get('kenh'): nick[r['pid'],r['kenh']].append(r)
N=[]
for (p,_),rs in nick.items():
    if len(rs)<5: continue
    v=[r['play'] or 0 for r in rs]
    N.append(dict(pid=p,cd=rs[0]['chu_de'],kenh=rs[0]['kenh'],sub=rs[0]['kenh_sub'],n=len(rs),tv=int(S.median(v)),mx=max(v),k1=round(100*sum(x>=1000 for x in v)/len(v)),
      co=hq.pt_trung(rs),dang=collections.Counter(r['nguon_dang'] for r in rs).most_common(1)[0][0],
      giay=int(S.median([r['giay'] or 0 for r in rs]))))
# tot: tv>=600 ; kem: tv<250
by=collections.defaultdict(list)
for x in N: by[x['cd'] or '?'].append(x)
out=['# Ngách tốt / kém theo chủ đề ('+_dt.datetime.now().strftime('%d/%m')+') — mọi nick trong Acc đang nuôi, video ≥24h từ 29/11','',
 'Tốt = view trung vị ≥600; Kém = <250; giữa = trung bình. "cờ" = % video bị cờ shadow (không lên FYP). Nguồn: data/kho_video/kho_video.jsonl.','']
J={}
for cd,xs in sorted(by.items(),key=lambda z:-len(z[1])):
    if len(xs)<5: continue
    t=[x for x in xs if x['tv']>=600]; k=[x for x in xs if x['tv']<250]
    out.append(f"## {cd}: {len(xs)} lượt kênh | tốt {len(t)} | giữa {len(xs)-len(t)-len(k)} | kém {len(k)} | TV chủ đề {int(S.median([x['tv'] for x in xs]))} | cờ TB {round(S.mean(co)) if (co:=[x['co'] for x in xs if x['co'] is not None]) else 'chưa rõ '}%")
    out.append('- TỐT: '+', '.join(f"#{x['pid']} {x['kenh']} (tv {x['tv']}, {x['dang']})" for x in sorted(t,key=lambda x:-x['tv'])[:8]))
    out.append('- KÉM: '+', '.join(f"#{x['pid']} {x['kenh']} (tv {x['tv']}, cờ {x['co']}%, {x['dang']})" for x in sorted(k,key=lambda x:x['tv'])[:10]))
    ds=collections.Counter(x['dang'] for x in t); dk=collections.Counter(x['dang'] for x in k)
    out.append(f"- Dạng nguồn nhóm tốt {dict(ds)} | nhóm kém {dict(dk)}; độ dài TB tốt {int(S.mean([x['giay'] for x in t])) if t else '-'}s / kém {int(S.mean([x['giay'] for x in k])) if k else '-'}s")
    out.append('')
    J[cd]=dict(tot=[x['pid'] for x in t],kem=[x['pid'] for x in k])
open('data/ngach_tot_kem_'+_NG+'.md','w',encoding='utf-8').write('\n'.join(out))
json.dump(J,open('data/ngach_tot_kem_'+_NG+'.json','w'),indent=1)
print('\n'.join(out))
