import assert from 'node:assert/strict';import {plan} from './baseline/engine.mjs';
const stocks=Object.fromEntries(Array.from({length:12},(_,i)=>[String(1000+i),{close:100,signal_close:100,score:100-i,hold_score:100-i,eligible:true,valid:true,near_high:1,relative15:true,vc_eligible:true,buyable:true,sellable:true}]));
const a={mode:'margin',cash:6000000,positions:[{ticker:'1010',shares:1000,entry_adjusted:100,principal:0,interest:0,tactical:false},{ticker:'1011',shares:1000,entry_adjusted:100,principal:0,interest:0,tactical:true}]};
const s={date:'2020-01-01',scores:[55],stocks,margin_model:'VC-P2',holding_rank_version:'R-full-v1',fullJ1Top10:Object.keys(stocks).slice(0,10)};
assert(!plan(a,s).orders.some(q=>q.reason==='rank_exit'));
const x=plan(a,{...s,rankExitTop10:true});for(const k of ['1010','1011']){assert(x.orders.some(q=>q.ticker===k&&q.side==='sell'&&q.shares===1000&&q.reason==='rank_exit'));assert(!x.orders.some(q=>q.ticker===k&&q.side==='buy'))}
const locked=structuredClone(s);locked.stocks['1010'].sellable=false;assert(!plan(a,{...locked,rankExitTop10:true}).orders.some(q=>q.ticker==='1010'));
const unranked=structuredClone(s);unranked.stocks['1010'].eligible=false;assert(plan(a,{...unranked,rankExitTop10:true}).orders.some(q=>q.ticker==='1010'&&q.reason==='rank_exit'));
console.log('RANK_EXIT_CORE_TACTICAL_UNRANKED_LOCKED_OK');
