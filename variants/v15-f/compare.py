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
# Regression: both target cases, all prior daily equity and position roles, and cross-year regression.
for period,day,ticker,shares in [('2020','2020-06-23','6414',8000),('continuous','2022-02-17','6679',18000)]:
 x=read(P/f'results-rank-{period}.json')
 orders=[q for q in x['orders'] if q['date']==day and q['ticker']==ticker and q['side']=='buy']
 assert sum(q['shares'] for q in orders)==shares and all(not q['tactical'] for q in orders),(period,orders)
 assert all(abs(q['delta_equity'])<.01 and q['position_difference']=='{}' for q in daily if q['period']==period and q['date']<=day),period
x=read(P/'results-rank-continuous.json')
assert not any(q['date']=='2022-01-03' and q['ticker'] in ('2417','6120','1560','3583') for q in x['orders'])
print('ROLE_REGRESSION_OK')


# Isolated dividend regression: match all prior accounting fields and portfolio roles.
for period,shares in [('2022',1000),('continuous',4000)]:
 x=read(P/f'results-rank-{period}.json')
 event=[q for q in x['events'] if q['ticker']=='4768' and q['date']=='2022-08-25']
 assert len(event)==1 and event[0]['cash']==1.7 and abs(event[0]['stock']-.02999997992)<1e-12 and event[0]['pay']=='2022-09-21' and event[0]['stock_pay'] is None,event
 orders=[q for q in x['orders'] if q['date']=='2022-08-26' and q['ticker']=='4770' and q['side']=='buy']
 assert sum(q['shares'] for q in orders)==shares,orders
 for row in daily:
  if row['period']!=period or (period=='continuous' and row['date']>'2022-08-26'):continue
  assert all(abs(v)<.01 for k,v in row.items() if k.startswith('delta_')) and row['position_difference']=='{}',row
print('DIVIDEND_REGRESSION_OK')

# V1.5-C: preserve all earlier checks and require full 2021 daily parity.
x=read(P/'results-rank-2021.json')
orders=[q for q in x['orders'] if q['date']=='2021-01-04' and q['ticker']=='6640' and q['side']=='buy']
assert sum(q['shares'] for q in orders)==39000,orders
for row in daily:
 if row['period']=='2021':
  assert all(abs(v)<.01 for k,v in row.items() if k.startswith('delta_')) and row['position_difference']=='{}',row
assert all(q['match'] for q in trades if q['period']=='2021')
assert all(q['first_python_daily_difference'] is None for q in summary if q['period'] not in ('2023','continuous'))
print('LOT_PRECISION_REGRESSION_OK')

# V1.5-D: verify missing previous quote is not a sell prohibition when the open exists.
for period,sold,bought,next_diff in [('2023',5000,14000,'2023-08-16'),('continuous',24000,68000,'2023-08-16')]:
 x=read(P/f'results-rank-{period}.json')
 for ticker,side,shares in [('6590','sell',sold),('6788','buy',bought)]:
  orders=[q for q in x['orders'] if q['date']=='2023-01-30' and q['ticker']==ticker and q['side']==side]
  assert sum(q['shares'] for q in orders)==shares,(period,ticker,orders)
 for row in daily:
  if row['period']==period and row['date']<next_diff:
   assert all(abs(v)<.01 for k,v in row.items() if k.startswith('delta_')) and row['position_difference']=='{}',row
 assert all(q['match'] for q in trades if q['period']==period and q['date']<next_diff)
 print('NEXT_REMAINING_DIFFERENCE',period,next(q['first_python_daily_difference'] for q in summary if q['period']==period))
print('MISSING_QUOTE_REGRESSION_OK')

# V1.5-E: subscription rights are not free stock dividends.
x=read(P/'results-rank-continuous.json')
orders=[q for q in x['orders'] if q['date']=='2023-07-17' and q['side']=='buy']
assert sum(q['shares'] for q in orders if q['ticker']=='2388')==48000,orders
assert not any(q['ticker']=='3234' for q in orders),orders
assert all(q['match'] for q in trades if q['period']=='continuous' and q['date']<'2023-08-16')
assert all(q['first_python_daily_difference'] is None for q in summary)
print('RIGHTS_FACTOR_REGRESSION_OK')

# V1.5-F: reproduce fractional stock dividend sale without relaxing whole-lot buys.
for period,shares in [('2023',500.0315497),('continuous',2100.13250874)]:
 x=read(P/f'results-rank-{period}.json')
 orders=[q for q in x['orders'] if q['date']=='2023-08-16' and q['ticker']=='6643' and q['side']=='sell']
 assert len(orders)==1 and abs(orders[0]['shares']-shares)<1e-6 and orders[0]['price']==858,orders
for period in manifest['frozen_js_results']:
 x=read(P/f'results-rank-{period}.json')
 assert x['result']['skipped']==0,period
 assert all(q['shares']%1000==0 for q in x['orders'] if q['side']=='buy'),period
assert all(q['match'] for q in trades)
assert all(q['position_difference']=='{}' and all(abs(v)<.01 for k,v in q.items() if k.startswith('delta_')) for q in daily)
print('FRACTIONAL_DIVIDEND_REGRESSION_OK')
print('NINE_PERIOD_DAILY_ACCOUNT_POSITION_TRADE_PARITY_OK')
