# Read-only source reference: these routines originally receive dated quotes and use load_json/ROOT for missing volume or candles. Use research runner for historical simulation.
def add_strength(stocks, rows, benchmark_prices, universe):
    """J1 entry ranking; same close window, positive relative returns and global eligible ranks."""
    import math
    from statistics import mean
    def positive(x):
        return isinstance(x, (int, float)) and math.isfinite(x) and x > 0
    def pct_rank(values):
        ordered = sorted(values.items(), key=lambda kv: kv[1])
        result = {}
        i = 0
        while i < len(ordered):
            j = i + 1
            while j < len(ordered) and ordered[j][1] == ordered[i][1]:
                j += 1
            for k in range(i, j):
                result[ordered[k][0]] = (i + 1 + j) / (2 * len(ordered))
            i = j
        return result
    days = [row['date'] for row in rows]
    bm = [benchmark_prices[days[-1]] / benchmark_prices[days[-p-1]] - 1 for p in (5,10,20)]
    momentum, volume = {}, {}
    all_momentum, all_volume = {}, {}
    for ticker, stock in stocks.items():
        stock['strength'] = None
        if ticker not in universe:
            continue
        quotes = [r.get('stocks', {}).get(ticker, {}) for r in rows]
        prices = [q.get('price') for q in quotes]
        vols = [q.get('volume') for q in quotes]
        # Historical snapshots contain exchange share volumes. If a snapshot has
        # no volume, use only the exact same dated daily candle, never a stale day.
        if any(not positive(v) for v in vols[-20:]):
            candle = load_json(ROOT / 'data/daily_k' / (ticker+'.json'), {})
            by_date = {b.get('time'): b.get('volume') for b in candle.get('bars', [])}
            # Use a whole consistent candle series when snapshot volume is incomplete.
            fallback = [by_date.get(d) for d in days]
            if sum(positive(v) for v in fallback[-20:]) > sum(positive(v) for v in vols[-20:]):
                vols = fallback
        if not all(positive(p) for p in prices) or any(abs(b/a-1)>.22 for a,b in zip(prices,prices[1:])):
            continue
        v5=[v for v in vols[-5:] if positive(v)];v20=[v for v in vols[-20:] if positive(v)]
        if len(v5)<4 or len(v20)<18:
            continue
        ret=[prices[-1]/prices[-p-1]-1 for p in (5,10,20)]
        gap=prices[-1]/max(prices)-1
        strong=all(r>max(0,b) for r,b in zip(ret,bm)) and gap>=-.125
        stock['strength']={'eligible':strong,'score':None,'volume_ratio':mean(v5)/mean(v20), 'near_high':1+gap, 'relative15':prices[-1]/prices[-16]-1>max(0,benchmark_prices[days[-1]]/benchmark_prices[days[-16]]-1), 'close':prices[-1]}
        all_momentum[ticker]=sum(r*w for r,w in zip(ret,(.25,.35,.40)))
        all_volume[ticker]=stock['strength']['volume_ratio']
        if strong:
            momentum[ticker]=all_momentum[ticker]
            volume[ticker]=all_volume[ticker]
    mr,vr=pct_rank(momentum),pct_rank(volume)
    for ticker in momentum:
        stocks[ticker]['strength']['score']=100*(.85*mr[ticker]+.15*vr[ticker])
    hm,hv=pct_rank(all_momentum),pct_rank(all_volume)
    for ticker in all_momentum:
        stocks[ticker]['strength']['hold_score']=100*(.85*hm[ticker]+.15*hv[ticker])
    return {'model':'M7','holding_rank_version':'R-full-v1','as_of_date':days[-1], 'eligible':len(momentum),
            'valid':sum(s['strength'] is not None for s in stocks.values()),'universe':len(universe)}

def add_strategy_filters(stocks, history, benchmark, universe, universe_for_day=None):
    """VC-P2 new-entry gates; rank history uses the same global strength universe."""
    import math
    from statistics import mean
    if len(history) < 30:
        return
    rank_counts = {ticker: 0 for ticker in universe}
    for end in range(len(history)-9, len(history)+1):
        window = history[end-21:end]
        prior_universe = universe_for_day(window[-1]['date']) if universe_for_day else universe
        tmp = {ticker: {} for ticker in prior_universe}
        add_strength(tmp, window, benchmark, prior_universe)
        ranked = sorted((k for k in tmp if (tmp[k].get('strength') or {}).get('eligible')),
                        key=lambda k: (-tmp[k]['strength']['score'], k))
        for k in ranked[:10]:
            if k in rank_counts: rank_counts[k] += 1
    days = [r['date'] for r in history[-21:]]
    for ticker in universe:
        stock = stocks.get(ticker, {})
        strength = stock.get('strength')
        if not strength or not strength.get('eligible'):
            continue
        quotes = [r.get('stocks', {}).get(ticker, {}) for r in history[-21:]]
        candle = load_json(ROOT / 'data/daily_k' / (ticker+'.json'), {})
        by_date = {b.get('time'): b for b in candle.get('bars', [])}
        prices = [q.get('price') for q in quotes]
        vols = [q.get('volume') for q in quotes]
        def finite(x):
            return isinstance(x, (int,float)) and math.isfinite(x)
        if not all(finite(x) and x>0 for x in prices):
            continue
        if not all(finite(v) and v>0 for v in vols[-20:]):
            vols = [by_date.get(d, {}).get('volume') for d in days]
        if not all(finite(v) and v>0 for v in vols[-20:]):
            print('VC_P2_MISSING_VOLUME',ticker,flush=True)
            continue
        up = sum(v for a,b,v in zip(prices,prices[1:],vols[1:]) if b>a)
        down = sum(v for a,b,v in zip(prices,prices[1:],vols[1:]) if b<a)
        positions = []
        candle_coverage = 0
        for d,q in zip(days[-3:],quotes[-3:]):
            b = by_date.get(d,{})
            high,low,close = q.get('high',b.get('high')),q.get('low',b.get('low')),q.get('price')
            if all(finite(x) for x in (high,low,close)) and high>=low>0:
                candle_coverage += 1
                if high>low:
                    positions.append(max(0.,min(1.,(close-low)/(high-low))))
        # Do not silently substitute old data when a current candle is absent.
        if candle_coverage < 3:
            print('VC_P2_MISSING_CANDLE',ticker,days[-3:],flush=True)
            continue
        # Backtest uses NaN for zero-range candles and min_periods=2. A
        # missing comparison from a known zero range is False, not a veto.
        vr=up/(up+down) if up+down>0 else None
        clv=mean(positions) if len(positions)>=2 else None
        strength['vc_p2']={'eligible': not (vr is not None and clv is not None and vr<.60 and clv<.60) and rank_counts[ticker]>=2,
                            'up_volume_ratio':vr,'close_location3':clv,'top10_days10':rank_counts[ticker]}


