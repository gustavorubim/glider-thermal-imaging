"""Repeat tests on the central +/-7 deg bearing subset with fixed detector and search region."""
from evaluate import *
def run():
    with open('results/center.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('lens_mm mono locations hit_in75 detection fpr median_dprime central_known_detect'.split())
        for lens in (6,12,16):
            for mono in (0,1):
                A=observations(lens,25,mono,'registered')
                data=project(A);T=data[train];rng=np.random.default_rng(6200)
                angle=np.rad2deg(np.arctan2(pos[test,0],pos[test,1]));sub=test[abs(angle-20)<=7];idx=np.tile(sub,256)
                Z=rng.standard_normal((20000+len(idx),T.shape[1]));Z[20000:]+=data[idx]
                z=Z@T.T-.5*np.sum(T**2,axis=1)
                scores=logsumexp(z,axis=1)
                cut=np.quantile(scores[:10000],.95)
                alarm=scores[20000:]>cut;err=np.linalg.norm(softmax(z[20000:],axis=1)@pos[train]-pos[idx],axis=1)
                dp=np.linalg.norm(A[sub],axis=1)
                w.writerow([lens,mono,len(sub),np.mean(alarm&(err<=75)),alarm.mean(),np.mean(scores[10000:20000]>cut),np.median(dp),norm.cdf(dp-norm.ppf(.95)).mean()])
if __name__=='__main__':run()
