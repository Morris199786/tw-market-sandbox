import json,pathlib,hashlib,zipfile,csv,datetime
P=pathlib.Path('work-experiment001')
periods=['continuous']+[str(y) for y in range(2019,2027)]
def load(label,p):return json.loads((P/f'results-{label}-{p}.json').read_bytes())
def stats(x):
 r=x['result'];o=x['orders'];c=x['curve']
 # Calendar holding days for completed position episodes, not partial sales.
 # Reconcile share changes from daily closing snapshots; same-day close/reopen is excluded by model.
 opened={}; durations=[];previous=set()
 for day in c:
  now={p['ticker'] for p in day['positions']}
  date=datetime.date.fromisoformat(day['date'])
  for k in now-previous:opened[k]=date
  for k in previous-now:durations.append((date-opened.pop(k)).days)
  previous=now
 fees=sum(q['fee'] for q in o);tax=sum(q['tax'] for q in o);interest=sum(q['interest'] for q in o if q['side']=='sell')+c[-1]['interest']
 return dict(days=r['days'],end=r['end'],equity=r['finalEquity'],**r['metrics'],orders=r['orders'],buys=sum(q['side']=='buy' for q in o),sells=sum(q['side']=='sell' for q in o),rank_exits=sum(q['reason']=='rank_exit' for q in o),skipped=r['skipped'],completed_episodes=len(durations),average_holding_calendar_days=sum(durations)/len(durations) if durations else None,open_episodes=len(opened),fees=fees,tax=tax,interest=interest,total_cost=fees+tax+interest)
rows=[]
with zipfile.ZipFile('final-v15/results/github-actions-artifact-16721270807.zip') as z:
 for p in periods:
  a=P/f'results-off-{p}.json';raw=a.read_bytes()
  assert raw==z.read(f'results-rank-{p}.json'),('frozen baseline divergence',p)
  b=load('on',p);base=json.loads(raw)
  assert b['result']['days']==base['result']['days'] and b['result']['end']==base['result']['end'],p
  assert b['result']['skipped']==0,(p,b['result']['skipped'],b['warnings'][-10:])
  sold={(q['date'],q['ticker']) for q in b['orders'] if q['reason']=='rank_exit'}
  assert not any((q['date'],q['ticker']) in sold for q in b['orders'] if q['side']=='buy')
  rows.append(dict(period=p,baseline=stats(base),experiment=stats(b),baseline_sha256=hashlib.sha256(raw).hexdigest(),experiment_sha256=hashlib.sha256((P/f'results-on-{p}.json').read_bytes()).hexdigest()))
assert sum(x['experiment']['rank_exits'] for x in rows)>0
(P/'experiment001-comparison.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
print('EXPERIMENT001_NINE_OFF_BYTE_IDENTICAL_AND_NINE_ON_COMPLETE')
