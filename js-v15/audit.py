import csv,json,zipfile,pathlib,collections,hashlib,math
P=pathlib.Path(__file__).parent
zpath=P.parent/'github-actions-artifact-16255781803.zip'
if not zpath.exists(): zpath=P/'inputs/github-actions-artifact-16255781803.zip'
z=zipfile.ZipFile(zpath);ref=json.loads(z.read('annual_reset.json'));raw=list(csv.DictReader(z.read('preopen_orders.csv').decode().splitlines()));key=lambda period,y:f'N7:6000000:VC_PERSIST_top10days10_2:{period}:{y}'
def load(s):return json.loads((P/s).read_text())
def writecsv(name,rows):
 with (P/name).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary=[];allcomp=[];monthly=[];reports={}
for period in ['continuous']+list(map(str,range(2019,2027))):
 annual=period!='continuous';r=ref[key('annual' if annual else 'continuous',period if annual else 0)];x=load(f'results-rank-{period}.json');s=x['result'];m=s['metrics'];summary.append(dict(period=period,days=s['days'],reference_ret_pct=r['ret'],sandbox_ret_pct=100*m['totalReturn'],delta_pp=100*m['totalReturn']-r['ret'],reference_mdd_pct=r['dd'],sandbox_mdd_pct=100*m['mdd'],reference_equity=r['final_equity'],sandbox_equity=s['finalEquity'],sandbox_cagr_pct=100*m['cagr'],sandbox_sharpe=m['sharpe'],sandbox_orders=s['orders']))
 rr=collections.defaultdict(lambda:[0,0.]);oo=collections.defaultdict(lambda:[0,0.]);
 for a in raw:
  if a['capital']!='6000000' or a['period']!=('annual' if annual else 'continuous') or (annual and not a['date'].startswith(period)):continue
  n=int(float(a['executed']));
  if n: k=(a['date'],a['ticker']);rr[k][0]+=n;rr[k][1]+=n*float(a['price'])
 for a in x['orders']:
  if a['side']=='buy':k=(a['date'],a['ticker']);oo[k][0]+=a['shares'];oo[k][1]+=a['gross']
 comp=[]
 for d,k in sorted(set(rr)|set(oo)):
  a,b=rr[d,k],oo[d,k];match=a[0]==b[0] and abs(a[1]-b[1])<.01;comp.append(dict(period=period,date=d,ticker=k,reference_shares=a[0],sandbox_shares=b[0],reference_gross=a[1],sandbox_gross=b[1],match=match))
 allcomp.extend(comp); first=next((q for q in comp if not q['match']),None)
 nav=6000000; ours={q['date'][:7]:q['equity'] for q in x['curve']};monthrows=[]
 for q in r['monthly']:
  nav*=1+q['ret']/100;v=ours.get(q['month']);monthrows.append(dict(period=period,month=q['month'],reference_equity=nav,sandbox_equity=v,delta=None if v is None else v-nav))
 monthly.extend(monthrows);reports[period]=dict(first_buy_difference=first,matching_buy_keys=sum(q['match'] for q in comp),total_buy_keys=len(comp),first_month_difference=next((q for q in monthrows if q['delta'] is not None and abs(q['delta'])>.01),None),unresolved_held_events=s['unresolvedHeldEvents'],warnings=x['warnings'])
writecsv('comparison-summary.csv',summary);writecsv('daily-buy-diff.csv',allcomp);writecsv('monthly-equity-diff.csv',monthly)
# export final continuous ledger
x=load('results-rank-continuous.json');
for label in ['curve','orders','events']:
 rows=x[label];fields=list(dict.fromkeys(k for q in rows for k in q));
 with (P/f'{label}.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
# verify local ledger identities across all nine runs
checks=[]
for s in summary:
 x=load(f"results-rank-{s['period']}.json");err=max(abs(q['equity']-(q['cash']+q['marketValue']+q['receivables']-q['debt']-q['interest'])) for q in x['curve']);checks.append(dict(period=s['period'],max_identity_error=err,whole_lot_buys=all(q['shares']%1000==0 for q in x['orders'] if q['side']=='buy'),days=len(x['curve'])))
assert all(q['max_identity_error']<.01 and q['whole_lot_buys'] for q in checks)
assert all(q['match'] for q in allcomp if q['period']=='continuous' and q['date']=='2019-01-02')
(P/'audit-report.json').write_text(json.dumps(dict(status='research-only-parity-failed',source_run=48242778462,source_commit='d2cab4a7bd2b223ec7291c15bdc4664f821a442b',source_input_run=47622395575,used_input_run=48253016717,reference_fields_available=['buy orders','annual metrics','monthly returns','trade cycles (not complete execution ledger)'],missing_reference_fields=['daily ranking','daily full positions and sales','daily cash debt interest and corporate actions','daily equity'],summary=summary,comparisons=reports,ledger_checks=checks),indent=2,ensure_ascii=False));print(json.dumps(reports['continuous'],indent=2));print('checks',checks)
