export function metrics(curve,initial){
 if(!curve.length||!(initial>0))throw Error('missing curve');
 let peak=initial,mdd=0,prev=initial;const returns=[],annual={};
 for(const p of curve){if(!Number.isFinite(p.equity)||p.equity<=0)throw Error('invalid equity');peak=Math.max(peak,p.equity);mdd=Math.min(mdd,p.equity/peak-1);returns.push(p.equity/prev-1);const y=p.date.slice(0,4);annual[y]??={start:prev,end:prev};annual[y].end=p.equity;prev=p.equity;}
 const years=(Date.parse(curve.at(-1).date)-Date.parse(curve[0].date))/86400000/365.2425,mean=returns.reduce((a,b)=>a+b,0)/returns.length,sd=Math.sqrt(returns.reduce((a,b)=>a+(b-mean)**2,0)/Math.max(1,returns.length-1));
 const cagr=years>0?(prev/initial)**(1/years)-1:null;
 return {totalReturn:prev/initial-1,cagr,mdd,sharpe:sd>0?mean/sd*Math.sqrt(252):null,calmar:cagr!==null&&mdd<0?cagr/-mdd:null,annualContinuous:Object.fromEntries(Object.entries(annual).map(([y,a])=>[y,a.end/a.start-1]))};
}
