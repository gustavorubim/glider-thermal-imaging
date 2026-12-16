"""Compare differential radiometry with and without fixed-background prior."""
from evaluate import *
from thermal import specs
def thermal_obs(name,down,mode,ki=1):
    leap=name=='Lepton'
    # Four-by-four native Lepton samples represented as one angular cell at 1/4 NETD.
    net=.05/4 if leap else .1*np.sqrt(8)
    frames=17 if leap else 16
    sigma=net/np.sqrt(frames/5)
    o=np.load(f'cache/{name}{down}.npz')
    T=o['K'][:,:,:,ki].astype('d');mask=o['mask']
    if mode=='known':return T.reshape(len(T),-1)/sigma
    if mode=='paired':return T.reshape(len(T),-1)/(sigma*np.sqrt(2))
    T-=T.mean(axis=1,keepdims=True)
    if mode=='fixed':return T.reshape(len(T),-1)/sigma
    # Allow unknown frame offset and correlated smooth residuals. Values are sensitivity cases.
    spec=specs(name,down,small=True)
    x,y=np.meshgrid(np.linspace(-1,1,spec['nx']),np.linspace(-1,1,spec['ny']))
    basis=np.array([np.ones_like(x),x,y,x*x,y*y,x*y,x**3,y**3,x*x*y,y*y*x]).reshape(10,-1)*mask
    Q=np.linalg.qr(basis.T)[0]
    # White noise plus orthogonal smooth modes. Each frame has a specified spatial RMS.
    rms={'offset':.0,'1mK':.001,'5mK':.005,'20mK':.020}[mode]
    T-=T@Q[:,:1]@Q[:,:1].T
    Q=Q[:,1:]
    T-=(T@Q@Q.T)*(1-sigma/np.sqrt(sigma**2+rms**2*mask.sum()/Q.shape[1]))
    return T.reshape(len(T),-1)/sigma
def ir_run(spec):
    name,down,mode,ki,add=spec
    A=thermal_obs(name,down,mode,ki)
    if add:
        A=np.concatenate([A,observations(6,25,int(add=='mono'),'registered')],axis=1)
    power=np.linalg.norm(A[test],axis=1)
    data=project(A);T=data[train]
    idx=np.tile(test,128);rng=np.random.default_rng(3202)
    Z=rng.standard_normal((10000+2*len(idx),T.shape[1]));Z[-len(idx):]+=data[idx]
    score=Z@T.T-.5*(T*T).sum(axis=1)
    ll=logsumexp(score,axis=1)
    pred=softmax(score[-len(idx):],axis=1)@pos[train]
    out=perf(ll[-len(idx):],ll[10000:-len(idx)],ll[:10000],pred,idx)
    row=[name,down,mode,[.03,.13,.30][ki],add or 'none',np.median(power),norm.cdf(power-norm.ppf(.95)).mean(),*out]
    print(row[:5],np.round(row[5:12],3),flush=True)
    return row
if __name__=='__main__':
    jobs=[(name,angle,m,1,'') for name,angle in [('MLX',45),('Lepton',45),('Lepton',25)] for m in ('known','paired','fixed','offset','1mK','5mK','20mK')]
    jobs+=[('Lepton',angle,m,k,'') for k in [0,2] for angle in [25,45] for m in ['fixed','5mK']]
    jobs+=[('Lepton',angle,m,1,add) for angle in [25,45] for m in ['fixed','5mK'] for add in ['color','mono']]
    with ProcessPoolExecutor(3) as pool,open('results/thermal.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('sensor down mode extinction_km visible median_dprime known_detection false_alarm detection detected_and_within75 median_error_m auc flow5 flow6 flow7'.split())
        for row in pool.map(ir_run,jobs):w.writerow(row);f.flush()
