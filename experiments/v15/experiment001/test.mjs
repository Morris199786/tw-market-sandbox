import assert from 'node:assert/strict';import {plan} from './baseline/engine.mjs';
const stocks=Object.fromEntries(Array.from({length:12},(_,i)=>[String(1000+i),{close:100,signal_close:100,score:100-i,hold_score:100-i,eligible:true,valid:true,near_high:1,relative15:true,vc_eligible:true,buyable:true,sellable:true,features:{kdj_j:75}}]));
const a={mode:'margin',cash:6000000,positions:[{ticker:'1010',shares:1000,entry_adjusted:100,principal:0,interest:0,tactical:false},{ticker:'1011',shares:1000,entry_adjusted:100,principal:0,interest:0,tactical:true},{ticker:'1000',shares:1000,entry_adjusted:100,principal:0,interest:0,tactical:false}]};
stocks['1010'].features.kdj_j=50;stocks['1011'].features.kdj_j=49;stocks['1000'].features.kdj_j=20;
const s={date:'2020-01-01',scores:[55],stocks,margin_model:'VC-P2',holding_rank_version:'R-full-v1'};
const off=plan(a,s);assert(!off.orders.some(q=>q.side==='sell'&&['1010','1011'].includes(q.ticker)));
const on=plan(a,{...s,kdjHoldB:true});for(const k of ['1010','1011'])assert(on.orders.some(q=>q.ticker===k&&q.side==='sell'&&q.shares===1000));assert(!on.orders.some(q=>q.ticker==='1000'&&q.side==='sell'));
stocks['1010'].features.kdj_j=50.01;assert(!plan(a,{...s,kdjHoldB:true}).orders.some(q=>q.ticker==='1010'&&q.side==='sell'));
console.log('KDJ_B_CORE_TACTICAL_STRICT_THRESHOLD_A_UNCHANGED_OK');
