"""Projected-likelihood tests with independent train/validation/test flow seeds."""
import numpy as np,csv
from scipy.special import softmax,logsumexp
from scipy.stats import norm
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import roc_auc_score
from optics import views,locations
from concurrent.futures import ProcessPoolExecutor
pos=np.concatenate([locations(k) for k in range(8)]);train=np.arange(128);test=np.arange(160,256)
def observations(f,a,mono,mode):
    o=np.load(f'cache/{f}-{a}.npz')
    d=o['d'].astype('d');xx,xy,yy=o['info'][mono].astype('d').T
    # Square root information for each 64x64 patch from Blender image derivatives.
    M=np.stack([xx,xy,xy,yy],axis=1).reshape(-1,2,2)
    L=np.linalg.cholesky(M+np.eye(2)*1e-14)
    A=np.einsum('ntbi,bij->ntbj',d,L)*np.sqrt(24)
    if mode=='reference':return A.reshape(len(pos),-1)/np.sqrt(2)
    # Same unknown static texture in each registered view. Demean in time.
    A-=A.mean(axis=1,keepdims=True)
    if mode=='perfect':return A.reshape(len(pos),-1)
    # Whiten residual attitude errors with the known Gaussian prior. Also stress
    # low-order spatial errors (e.g. changing lens and nonplanar-registration bias).
    ray=o['ray'].astype('d');J=o['J'].astype('d')
    B=[]
    for j in np.eye(3):
        R=np.einsum('tbij,tbj->tbi',J,np.cross(j,ray))
        B.append(R*(200e-6 if mode=='unguided' else 5e-6)/np.sqrt(24))
    if mode=='stress':
        y,x=np.meshgrid(np.linspace(-1,1,14),np.linspace(-1,1,20),indexing='ij')
        for poly in [x,y,x*y,x*x-.33,y*y-.33]:
            for v in np.eye(2):
                B.append(np.broadcast_to(poly.reshape(1,-1,1)*v*.001,ray.shape[:2]+(2,)))
    D=np.einsum('qtbi,bij->qtbj',np.array(B),L)*np.sqrt(24)
    D=D.reshape(len(B),5,-1)
    # Low-rank covariance of 5 temporally centered pose/warp errors.
    B=np.einsum('qti,st->sqti',D,np.eye(5)).reshape(-1,5,D.shape[-1])
    B-=B.mean(axis=1,keepdims=True);B=B.reshape(len(B),-1)
    U,S,Vt=np.linalg.svd(B,full_matrices=False)
    A=A.reshape(len(A),-1)
    return A+((A@Vt.T)*(1/np.sqrt(1+S*S)-1))@Vt
def project(A):
    # Project on the subspace spanned by training signals only. Noise there is N(0,I).
    w,v=np.linalg.eigh(A[train]@A[train].T);sel=w>1e-8
    return (A@A[train].T@v[:,sel])/np.sqrt(w[sel])
def perf(y,bg,cal,z,idx):
    cut=np.quantile(cal,.95);det=y>cut
    err=np.linalg.norm(pos[idx]-z,axis=1)
    good=det&(err<=75)
    hit=good.reshape(-1,3,32).mean(axis=(0,2))
    return [np.mean(bg>cut),det.mean(),good.mean(),np.median(err),roc_auc_score(np.r_[np.zeros(len(bg)),np.ones(len(y))],np.r_[bg,y]),*hit]
def trial(job):
    name,systems,mode=job
    A=np.concatenate([observations(f,a,m,mode) for f,a,m in systems],axis=1)
    power=np.linalg.norm(A[test],axis=1)
    data=project(A);T=data[train]
    r=np.random.default_rng(7530)
    idx=np.tile(test,128)
    def rnd(n):return r.standard_normal((n,T.shape[1]))
    Z=np.concatenate([rnd(10000),rnd(len(idx)),rnd(len(idx))+data[idx]])
    def report(scores,loc,method):
        pv=perf(scores[-len(idx):],scores[10000:-len(idx)],scores[:10000],loc[-len(idx):],idx)
        row=[name,mode,method,np.median(power),np.mean(norm.cdf(power-norm.ppf(.95))),*pv]
        print(name,mode,method,np.round(row[3:],4),flush=True);return row
    logits=Z@T.T-.5*(T*T).sum(axis=1)
    rows=[report(logsumexp(logits,axis=1),softmax(logits,axis=1)@pos[train],'templates')]
    if mode=='registered':
        # MLP receives time-sensitive projections, outputs null or 1 of 20 location bins.
        # Validation selects stopping iteration on unseen flow 4. Flow 5-7 remain untouched.
        bearing=np.rad2deg(np.arctan2(pos[:,0],pos[:,1]));rho=np.linalg.norm(pos,axis=1)
        bins=(bearing//10).astype(int)+4*((rho-150)//70).astype(int)+1
        aa,dd=np.meshgrid(np.deg2rad(np.arange(5,40,10)),np.arange(185,500,70))
        centers=np.column_stack([(np.sin(aa)*dd).ravel(),(np.cos(aa)*dd).ravel()])
        assert len(np.unique(bins[train]))==20
        model=MLPClassifier(hidden_layer_sizes=(64,32),alpha=.01,learning_rate_init=.003,random_state=62,batch_size=256)
        val=np.arange(128,160).repeat(50)
        check=np.concatenate([rnd(len(val)),rnd(len(val))+data[val]]).astype('f')
        best=np.inf
        for epoch in range(14):
            ids=r.choice(train,8192)
            sample=np.concatenate([rnd(len(ids)),rnd(len(ids))+data[ids]])
            model.partial_fit(sample.astype('f'),np.r_[np.zeros(len(ids),dtype=int),bins[ids]],classes=np.arange(21))
            prob=model.predict_proba(check)
            truth=np.r_[np.zeros(len(val),dtype=int),bins[val]]
            loss=-np.log(prob[np.arange(len(check)),truth]+1e-15).mean()
            if loss<best:
                best=loss;pred=model.predict_proba(Z.astype('f'));best_epoch=epoch+1
        print('validation',name,best_epoch,best,flush=True)
        rows.append(report(1-pred[:,0],pred[:,1:]@centers/np.maximum(pred[:,1:].sum(1)[:,None],1e-10),'MLP'))
    return rows
if __name__=='__main__':
    sys=[(f'{f}mm-{a}deg-'+('mono' if m else 'color'),[(f,a,m)]) for f,a in views for m in [0,1]]
    sys+=[('dual6-mono',[(6,25,1),(6,10,1)]),('dual6-color',[(6,25,0),(6,10,0)]),('dual12-mono',[(12,25,1),(12,10,1)])]
    jobs=[(n,c,m) for n,c in sys for m in ['reference','perfect','unguided','registered','stress']]
    with ProcessPoolExecutor(4) as ex,open('results/sweep.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('system mode method median_dprime known_detection false_alarm detection detected_and_within75 median_error_m auc flow5 flow6 flow7'.split())
        for rows in ex.map(trial,jobs):w.writerows(rows);f.flush()
