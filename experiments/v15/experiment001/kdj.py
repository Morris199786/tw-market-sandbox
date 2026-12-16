"""Causal 9-session KDJ, using Final's forward-adjusted OHLC."""
import numpy as np
def kdj_j(adj):
    n,m,_=adj.shape
    out=np.full((n,m),np.nan)
    k=np.full(m,50.);d=k.copy()
    for i in range(8,n):
        w=adj[i-8:i+1]
        h=w[:,:,1];l=w[:,:,2];c=w[:,:,3]
        valid=np.all(np.isfinite(h)&np.isfinite(l)&np.isfinite(c)&(h>=l)&(c>=l)&(c<=h),axis=0)
        hi=np.max(h,axis=0);lo=np.min(l,axis=0)
        rsv=np.full(m,50.)
        np.divide((c[-1]-lo)*100,hi-lo,out=rsv,where=valid&(hi>lo))
        k[valid]=(2*k[valid]+rsv[valid])/3
        d[valid]=(2*d[valid]+k[valid])/3
        out[i,valid]=3*k[valid]-2*d[valid]
    return out
if __name__=='__main__':
    x=np.ones((30,3,4))*100
    x[:,:,1]=110;x[:,:,2]=90;x[:,0,3]=110;x[:,1,3]=90
    j=kdj_j(x)
    assert np.isnan(j[:8]).all()
    assert abs(j[8,0]- (3*(200/3)-2*(500/9)))<1e-10
    assert j[8,0]>50 and j[8,1]<50 and j[8,2]==50
    assert np.array_equal(j[:20],kdj_j(x[:20]),equal_nan=True)
    x[20,0,1]=np.nan
    assert np.isnan(kdj_j(x)[20:29,0]).all()
    print('KDJ_INITIALIZATION_CAUSAL_PREFIX_MISSING_OK')
