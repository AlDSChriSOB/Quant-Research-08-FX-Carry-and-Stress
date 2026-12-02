from pathlib import Path
from helpers import fred,save
from datetime import date,timedelta
import bisect,statistics as st, math
P=Path(__file__).resolve().parent
FX={'EUR':('DEXUSEU',1,'IRSTCI01EZM156N'),'GBP':('DEXUSUK',1,'IRSTCI01GBM156N'),'JPY':('DEXJPUS',-1,'IRSTCI01JPM156N')}
spot={k:fred(f) for k,(f,_,_) in FX.items()}
fxrate={k:fred(r) for k,(_,_,r) in FX.items()}
us=fred('FEDFUNDS');stress=fred('STLFSI4')
stress_dates=sorted(stress)
calendar={}
for t in sorted(set.intersection(*(set(z) for z in spot.values()))):calendar[t[:7]]=t
def mi(t):return 12*int(t[:4])+int(t[5:7])-1
def prev(t): 
 n=mi(t)-2
 return f'{n//12:04d}-{n%12+1:02d}-01'
samples=[]
for s,e in zip(calendar.values(),list(calendar.values())[1:]):
 assert mi(e)-mi(s)==1
 rates=prev(s)
 if rates not in us or any(rates not in r for r in fxrate.values()):continue
 stress_cut=str(date.fromisoformat(s)-timedelta(days=14))
 i=bisect.bisect_right(stress_dates,stress_cut)-1
 if i<0:continue
 stress_key=stress_dates[i]
 assert rates[:7]<s[:7] and stress_key<=stress_cut<s<e
 spread={k:fxrate[k][rates]-us[rates] for k in FX}
 low,_,high=sorted(FX,key=lambda k:(spread[k],k))
 proxy_for=lambda k: math.log(spot[k][e]/spot[k][s])*FX[k][1]
 spot_pct=100*(proxy_for(high)-proxy_for(low))
 carry=(spread[high]-spread[low])/12
 samples.append((s,e,high,low,stress[stress_key]>0,spot_pct,carry,spot_pct+carry))
assert len(samples)>=70
assert all(c>=0 and math.isfinite(r) for *_,c,r in samples)
rows=[]
for label,pick in [('All months',samples),('Stress index > 0',[x for x in samples if x[4]]),('Stress index ≤ 0',[x for x in samples if not x[4]])]:
 r=[x[-1] for x in pick];assert r
 rows.append([label,len(r),round(st.mean(x[-3] for x in pick),3),round(st.mean(x[-2] for x in pick),3),round(st.mean(r),3),round(st.stdev(r),3),round(sum(v>0 for v in r)/len(r)*100,1)])
save(P,'FX carry and funding stress','Hypothetical rate-spread plus spot-revaluation decomposition of a high-minus-low EUR/GBP/JPY exposure. Stress is a lagged US financial conditions proxy. Rates are monthly means, not traded forwards or financing. Percent values are per month and descriptive.',('Regime','Months','Mean spot contribution %','Mean carry proxy %','Combined proxy %','Proxy s.d. %','Positive months %'),rows,{'first_formation':samples[0][0],'last_end':samples[-1][1],'rate_months_lag':2,'stress_days_lag':14,'rows':rows,'raw_data_shared':False})
print(rows)
