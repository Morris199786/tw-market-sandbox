import json,zipfile,pathlib,csv,collections,math
P=pathlib.Path(__file__).parent
manifest=json.loads((P/'frozen-manifest.json').read_text())
def read(p):return json.loads(p.read_text())
summary=[]; daily=[]; trades=[]
with zipfile.ZipFile(P/'python-baseline.zip') as z:
 report=json.loads(z.read('audit/reference-comparison.json'))
 assert report['observable_parity'] and len(report['summary'])==9
 for period,expected in manifest['frozen_js_results'].items():
  x=read(P/f'results-rank-{period}.json');r=x['result']
  actual=[r['days'],r['finalEquity'],r['metrics']['mdd'],r['orders']]
  match=actual[0]==expected[0] and abs(actual[1]-expected[1])<.01 and abs(actual[2]-expected[2])<1e-10 and actual[3]==expected[3]
  key='continuous-0' if period=='continuous' else 'annual-'+period
  py=json.loads(z.read('audit/trace-'+key+'.json'))
  a={q['date']:q for q in py['snapshots']};b={q['date']:q for q in x['curve']}
  assert set(a)==set(b),(period,len(a),len(b))
  first=None
  for d in sorted(a):
   l,h=a[d],b[d]; row={'period':period,'date':d}
   for field,jfield in [('equity','equity'),('cash','cash'),('stock_value','marketValue'),('receivables','receivables'),('debt','debt'),('accrued','interest')]:
    row['python_'+field]=l[field];row['js_'+field]=h[jfield];row['delta_'+field]=h[jfield]-l[field]
   lp={q['ticker']:(q['shares'],q['role']) for q in l['positions']}
   hp={q['ticker']:(q['shares'],'tactical' if q.get('tactical') else 'core') for q in h['positions']}
   row['position_difference']=json.dumps({k:[lp.get(k),hp.get(k)] for k in sorted(set(lp)|set(hp)) if k not in lp or k not in hp or abs(lp[k][0]-hp[k][0])>1e-6 or lp[k][1]!=hp[k][1]})
   if first is None and (any(abs(v)>.01 for k,v in row.items() if k.startswith('delta_')) or row['position_difference']!='{}'):first=d
   daily.append(row)
  def group(rows,python):
   out=collections.defaultdict(lambda:[0.,0.])
   for q in rows:
    side=('buy' if q['kind']=='buy' else 'sell') if python else q['side']
    k=(q['date'],q['ticker'],side);out[k][0]+=q['shares'];out[k][1]+=q['gross']
   return out
  l=group(py['journal'],True);h=group(x['orders'],False)
  for d,k,side in sorted(set(l)|set(h)):
   a0,b0=l[d,k,side],h[d,k,side]
   trades.append(dict(period=period,date=d,ticker=k,side=side,python_shares=a0[0],js_shares=b0[0],python_gross=a0[1],js_gross=b0[1],match=abs(a0[0]-b0[0])<1e-6 and abs(a0[1]-b0[1])<.01))
  summary.append(dict(period=period,expected=expected,actual=actual,frozen_js_reproduced=match,first_python_daily_difference=first))
for name,rows in [('dual-engine-daily.csv',daily),('dual-engine-trades.csv',trades)]:
 with (P/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
(P/'dual-engine-summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
assert all(q['frozen_js_reproduced'] for q in summary),'Frozen JS reproduction failed; do not change strategy'
