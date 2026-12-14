import {plan} from '../baseline/engine.mjs';
const compare={'>':(a,b)=>a>b,'>=':(a,b)=>a>=b,'<':(a,b)=>a<b,'<=':(a,b)=>a<=b,'==':(a,b)=>a===b};
export function withRules(signal,config={logic:'AND',rules:[]}){
 const {logic='AND',rules=[]}=config;
 if(!['AND','OR'].includes(logic)||!Array.isArray(rules))throw Error('invalid rules');
 for(const r of rules)if(!/^[a-zA-Z][a-zA-Z0-9_]*$/.test(r.field)||!Object.hasOwn(compare,r.op)||!Number.isFinite(r.value))throw Error('invalid rule');
 const s=structuredClone(signal);
 for(const [ticker,v] of Object.entries(s.stocks)){
  if(!v.eligible||v.vc_eligible!==true||!rules.length)continue;
  const checks=rules.map(r=>{const x=v.features?.[r.field];if(!Number.isFinite(x))throw Error(`missing feature ${ticker}:${r.field}`);return compare[r.op](x,r.value)});
  v.vc_eligible=logic==='AND'?checks.every(Boolean):checks.some(Boolean);
 }
 return s;
}
export const sandboxPlan=(account,signal,config)=>plan(account,withRules(signal,config));
