from evaluate import *
# Positive controls scale refraction itself. Zero input is the chance-localization control.
def check(mode):
    systems=[(6,25,1),(6,10,1)] if mode=='dual' else [(6,25,1)]
    A=np.concatenate([observations(f,a,m,'registered') for f,a,m in systems],axis=1)
    data=project(A);T=data[train];r=np.random.default_rng(2000)
    idx=np.tile(test,128)
    def noise(n):return r.standard_normal(size=(n,T.shape[1]))
    R=noise(10000);N=noise(len(idx));Z=noise(len(idx))
    base=[];best=None
    for mult in (0,1,3,10,30):
        template=T*max(1,mult)
        y=np.concatenate([R,N,Z+data[idx]*mult])
        scores=y@template.T-.5*(template*template).sum(axis=1)
        ll=logsumexp(scores,axis=1)
        loc=softmax(scores[-len(idx):],axis=1)@pos[train]
        cutoff=np.quantile(ll[:10000],.95);alarm=ll[-len(idx):]>cutoff
        err=np.linalg.norm(pos[idx]-loc,axis=1)
        base.append([mode,mult,(ll[10000:-len(idx)]>cutoff).mean(),alarm.mean(),np.mean(alarm&(err<=75)),np.median(err)])
    return base
if __name__=='__main__':
    with open('results/controls.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('mode scale fpr detected success median_m'.split())
        for mode in ('single','dual'):w.writerows(check(mode))
