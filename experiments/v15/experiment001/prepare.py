import json,zipfile,glob,pathlib,collections,sys,math,os
import numpy as np
import orjson
from scipy.stats import rankdata
from kdj import kdj_j
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else str(pathlib.Path(__file__).parent/'inputs')); out=pathlib.Path(__file__).parent
read=lambda z,n:orjson.loads(z.read(n))
with zipfile.ZipFile(root/'github-actions-artifact-16254129560.zip') as z:pools=read(z,'annual_marketcap_pools.json');heat=read(z,'heatmap_snapshot.json')['tickers']
market={};risk={};idx={};events={};manual={}; unresolved=set(); rechecks={}; restructure=set()
for f in sorted(root.glob('github-actions-artifact-*.zip')):
 with zipfile.ZipFile(f) as z:
  if 'fz14_research_signals.json' not in z.namelist():continue
  risk.update(read(z,'fz14_research_signals.json'));idx.update(read(z,'m7_historical_index.json'))
  for r in read(z,'evidence/event_evidence.json'):
   e=r['event'];events[e['date'],e['ticker']]=r
   if 'reduction' in e['source'] or 'par' in e['source']:restructure.add((e['date'],e['ticker']))
  for r in read(z,'evidence/missing_recheck.json'):rechecks[r['date'],r['ticker']]=r
  for r in read(z,'manual.json'):manual[r['date'],r['ticker']]=r
  for r in read(z,'evidence/unresolved.json'):unresolved.add((r['date'],r['ticker']))
  for n in z.namelist():
   if __import__('re').fullmatch(r'research_market_cache/\d{4}-\d{2}-\d{2}_(twse|tpex)\.json',n):
    d=read(z,n);market.setdefault(d['date'],{}).update(d['stocks'])
def num(x):
 try:return float(str(x).replace(',',''))
 except:return 0.
excluded={k for d,k in restructure if not num(manual.get((d,k),{}).get('ratio'))>0}
patches=0
for (d,k),r in rechecks.items():
 if d not in market or market[d].get(k,{}).get('close'):continue
 for q in r['quotes']:
  c,o,h,l,v=[num(q['raw'].get(f)) for f in ('收盤價','開盤價','最高價','最低價','成交股數')]
  if min(c,o,h,l,v)>0 and l<=min(c,o)<=max(c,o)<=h:
   market[d][k]=dict(close=c,open=o,high=h,low=l,volume=v);patches+=1;break
print('excluded',sorted(excluded),'rechecked',patches,flush=True)
dates=sorted(market);tickers=sorted(set().union(*(set(x['tickers']) for x in pools.values()))-excluded); ti={k:i for i,k in enumerate(tickers)}; N=len(dates); M=len(tickers)
a=np.full((N,M,5),np.nan); factors=np.ones((N,M));actions={};missing_events=0
for i,d in enumerate(dates):
 for k,q in market[d].items():
  if k in ti:
   for j,f in enumerate(['open','high','low','close','volume']):
    v=q.get(f);a[i,ti[k],j]=v if isinstance(v,(float,int)) and v>0 else np.nan
 for k in tickers:
  e=events.get((d,k)); m=manual.get((d,k));
  if not e and not m:continue
  ev=e['event'] if e else {}; factor=ev.get('factor');raw=ev.get('raw',{}); typ=raw.get('權/息'); terms={'type':typ or ev.get('source') or 'manual','ref':ev.get('ref'),'factor':factor,'verified':False}
  if e and typ in ['除權息','權息','除權','權'] and not ('reduction' in ev.get('source','') or 'par' in ev.get('source','')):
   latest=sorted(e.get('secondary_candidates',[]),key=lambda x:x.get('AnnouncementDate',''),reverse=True)
   candidate=latest[0] if latest else {};cash=stock=0.;pay=stock_pay=None
   if candidate.get('CashExDividendTradingDate')==d:
    cash=num(candidate.get('CashEarningsDistribution'))+num(candidate.get('CashStatutorySurplus'));pay=candidate.get('CashDividendPaymentDate')
   if candidate.get('StockExDividendTradingDate')==d:stock=(num(candidate.get('StockEarningsDistribution'))+num(candidate.get('StockStatutorySurplus')))/10
   if '現金股利' in raw:cash=num(raw['現金股利'])
   if '每仟股無償配股' in raw:stock=num(raw['每仟股無償配股'])/1000
   if m:
    if m.get('kind')=='cash':cash=num(m['cash_per_old_share']);pay=m.get('cash_pay')
    if m.get('kind')=='stock':stock=num(m['ratio'])
    stock_pay=m.get('stock_first_tradable')
   pay=pay if pay and pay>=d else None;stock_pay=stock_pay if stock_pay and stock_pay>=d else None
   terms.update(ratio=1,cash=cash,pay=pay,stock=stock,stock_pay=stock_pay,unresolved=bool((cash and not pay) or (stock and not stock_pay) or (not latest and not m)))
   if ev.get('prev') and ev['prev']>0:factor=(ev['prev']-cash)/(ev['prev']*(1+stock));terms['factor']=factor
  elif m:
   terms.update(ratio=float(m.get('ratio') or 1),cash=float(m.get('cash_per_old_share') or 0),pay=m.get('cash_pay'),manual=True)
   if not factor and i and np.isfinite(a[i-1,ti[k],3]):factor=(1-terms['cash']/a[i-1,ti[k],3])/terms['ratio']
  elif typ in ['息','除息'] and ev.get('prev') and ev.get('ref'):
   cash=max(0,ev['prev']-ev['ref']); candidates=[x for x in e.get('secondary_candidates',[]) if x.get('CashExDividendTradingDate')==d];pay=next((x.get('CashDividendPaymentDate') for x in candidates if x.get('CashDividendPaymentDate')),None)
   if os.getenv('EXACT_CASH','1')=='1':
    # Original research: latest secondary candidate, then exact exchange raw cash override.
    latest=sorted(e.get('secondary_candidates',[]),key=lambda x:x.get('AnnouncementDate',''),reverse=True)
    candidate=latest[0] if latest else {}; exact=None
    if candidate.get('CashExDividendTradingDate')==d:
     exact=num(candidate.get('CashEarningsDistribution'))+num(candidate.get('CashStatutorySurplus'));pay=candidate.get('CashDividendPaymentDate')
    if '現金股利' in raw:exact=num(raw['現金股利'])
    if exact is not None and exact>0:
     cash=exact;factor=(ev['prev']-cash)/ev['prev'];terms['factor']=factor;terms['exact_cash']=True
   terms.update(ratio=1,cash=cash,pay=pay)
  else:terms.update(ratio=1,cash=0,pay=None,unresolved=True)
  if isinstance(factor,(int,float)) and factor>0:factors[i,ti[k]]=factor
  else:missing_events+=1
  actions.setdefault(d,{})[k]=terms
# forward adjustment only uses events on or before signal day
cum=np.cumprod(factors,axis=0); adj=a[:,:,:4]/cum[:,:,None]; c=adj[:,:,3]; v=a[:,:,4]; benchmark=np.array([idx[d] for d in dates]); prevtop=collections.deque(maxlen=10); audit=[]
j_values=kdj_j(adj)
# historical year-end signal selects next year's pool; warmup uses 2019 pool (known only at year end; used only for early rank history)
lastday={d[:4]:d for d in dates}; lastday.pop('2026',None)
with (out/os.getenv('SIGNAL_NAME','signals.jsonl')).open('wb') as f:
 for i,d in enumerate(dates):
  if i<20:continue
  if os.getenv("STOP_DATE") and d>os.getenv("STOP_DATE"):break
  y=max(2019,int(d[:4]));y+=int(lastday.get(d[:4])==d and y<2026 and int(d[:4])>=2019); members=set(pools[str(y)]['tickers']); mask=np.array([k in members for k in tickers]); w=c[i-20:i+1]; vv=v[i-19:i+1]; valid=np.all(np.isfinite(w),axis=0)&np.all(np.abs(w[1:]/w[:-1]-1)<=.22,axis=0)&(np.isfinite(vv[-5:]).sum(0)>=4)&(np.isfinite(vv).sum(0)>=18)
  if i>=21:valid &= ~(np.abs(c[i-20]/c[i-21]-1)>.22)
  ret=np.array([c[i]/c[i-p]-1 for p in [5,10,20]]); bm=np.array([benchmark[i]/benchmark[i-p]-1 for p in [5,10,20]]); near=c[i]/np.nanmax(w,axis=0); strong=mask&valid&np.all(ret>np.maximum(0,bm[:,None]),axis=0)&(near>=.875); momentum=np.array([.25,.35,.4])@ret; vr=np.nanmean(vv[-5:],axis=0)/np.nanmean(vv,axis=0)
  def scores(m):
   s=np.full(M,np.nan);n=m.sum();
   if n:
    if os.getenv('RANK_NORMALIZED','1')=='1':s[m]=100*(.85*(rankdata(momentum[m])/n)+.15*(rankdata(vr[m])/n))
    else:s[m]=100*(.85*rankdata(momentum[m])/n+.15*rankdata(vr[m])/n)
   return s
  score=scores(strong); hold=scores(valid&mask); ranked=sorted(np.where(strong)[0],key=lambda j:(-score[j],tickers[j]));prevtop.append(set(ranked[:10])); rel15=c[i]/c[i-15]-1>max(0,benchmark[i]/benchmark[i-15]-1)
  up=np.sum(np.where(w[1:]>w[:-1],vv,0),axis=0);down=np.sum(np.where(w[1:]<w[:-1],vv,0),axis=0);uv=up/(up+down);hi=adj[i-2:i+1,:,1];lo=adj[i-2:i+1,:,2];cl=c[i-2:i+1];loc=np.clip((cl-lo)/(hi-lo),0,1);clv=np.nanmean(loc,axis=0);coverage=np.all(np.isfinite(hi)&np.isfinite(lo)&(hi>=lo),axis=0)&np.all(np.isfinite(vv),axis=0); clv[np.isfinite(loc).sum(0)<2]=np.nan
  ma20=np.nanmean(c[i-19:i+1],axis=0); stocks={}; finite=lambda x:float(x) if np.isfinite(x) else None
  counts=collections.Counter(j for t in prevtop for j in t)
  for j in np.where(np.isfinite(a[i,:,3]))[0]:
   k=tickers[j]; count=counts[j];q={'close':float(a[i,j,3]),'signal_close':float(c[i,j]),'eligible':bool(strong[j]),'valid':bool(valid[j]),'score':finite(score[j]),'hold_score':finite(hold[j]),'near_high':finite(near[j]),'relative15':bool(rel15[j]),'vc_eligible':bool(strong[j] and coverage[j] and count>=2 and not(uv[j]<.6 and clv[j]<.6)),'features':{'up_volume_ratio':finite(uv[j]),'close_location3':finite(clv[j]),'top10_days10':count,'ma20_ratio':finite(c[i,j]/ma20[j]),'kdj_j':finite(j_values[i,j])},'factor':float(cum[i,j])};stocks[k]=q
  execution={k:{'open':finite(a[i,j,0]),'high':finite(a[i,j,1]),'low':finite(a[i,j,2]),'close':finite(a[i,j,3]),'factor':float(cum[i,j])} for j,k in enumerate(tickers) if np.isfinite(a[i,j,3])}
  f.write(orjson.dumps({'date':d,'risk':risk[d]['score'],'stocks':stocks,'execution':execution,'actions':actions.get(d,{})})+b'\n');audit.append({'date':d,'pool':len(members),'valid':int(valid.sum()),'j1':int(strong.sum()),'vc':sum(q['vc_eligible'] for q in stocks.values()),'missing_filter':int((strong&~coverage).sum())})
(out/os.getenv('AUDIT_NAME','ranking-audit.json')).write_text(json.dumps({'dates':len(audit),'events':len(events),'unresolved':len(unresolved),'missing_factor':missing_events,'excluded_restructures':sorted(excluded),'quote_patches':patches,'pool_counts':{y:len(p['tickers']) for y,p in pools.items()},'daily':audit},indent=2));print('prepared',len(audit),'days',M,'tickers')
