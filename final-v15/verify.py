import pathlib, hashlib, json, zipfile, csv, io, math
P=pathlib.Path(__file__).parent
m=json.loads((P/'manifest.json').read_text())
for name,sha in m['source_git_blobs'].items():
 p=P/(name if name.startswith('python/') else 'js/'+name)
 b=p.read_bytes()
 assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==sha,name
for name,v in m['archive'].items():
 p=P/name
 assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==v['sha256'],name
 with zipfile.ZipFile(p) as z:assert z.testzip() is None,name
with zipfile.ZipFile(P/'results/github-actions-artifact-16721270807.zip') as j,zipfile.ZipFile(P/'results/github-actions-artifact-16714229855.zip') as p:
 ref=json.loads(p.read('annual_reset.json'))
 assert json.loads(p.read('audit/reference-comparison.json'))['observable_parity']
 d=list(csv.DictReader(io.StringIO(j.read('dual-engine-daily.csv').decode())))
 t=list(csv.DictReader(io.StringIO(j.read('dual-engine-trades.csv').decode())))
 assert len(d)==3844 and len(t)==2952
 assert all(x['position_difference']=='{}' and all(abs(float(v))<.01 for k,v in x.items() if k.startswith('delta_')) for x in d)
 assert all(x['match']=='True' and abs(float(x['python_shares'])-float(x['js_shares']))<1e-6 and abs(float(x['python_gross'])-float(x['js_gross']))<.01 for x in t)
 rows=[]
 for period in ['2019','2020','2021','2022','2023','2024','2025','2026','continuous']:
  x=json.loads(j.read('results-rank-'+period+'.json'))
  r=x['result'];key='N7:6000000:VC_PERSIST_top10days10_2:'+('continuous:0' if period=='continuous' else 'annual:'+period)
  y=ref[key]
  assert r['days']==y['days'] and abs(r['finalEquity']-y['final_equity'])<.01 and abs(r['metrics']['mdd']-y['dd']/100)<1e-10 and r['skipped']==0
  assert all(q['shares']%1000==0 for q in x['orders'] if q['side']=='buy')
  rows.append(dict(period=period,days=r['days'],js_equity=r['finalEquity'],python_equity=y['final_equity'],return_pct=(r['finalEquity']/6000000-1)*100,mdd_pct=r['metrics']['mdd']*100,python_mdd_pct=y['dd'],orders=r['orders'],skipped=r['skipped']))
 report=dict(status='accepted_research_parity',source_commit=m['accepted_source_commit'],daily_rows=len(d),grouped_trade_rows=len(t),max_abs_account_error=max(abs(float(v)) for x in d for k,v in x.items() if k.startswith('delta_')),max_abs_mdd_fraction_error=max(abs(x['mdd_pct']-x['python_mdd_pct'])/100 for x in rows),periods=rows)
 (P/'acceptance-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
