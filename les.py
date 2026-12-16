"""Coarse dry Boussinesq large-eddy experiment. Periodic box in local (east,north,up)."""
import numpy as np
from scipy import fft,ndimage
from concurrent.futures import ProcessPoolExecutor
import os,csv
N=80; dx=12.;dt=1.;L=N*dx
def run(seed):
    rng=np.random.default_rng(330+seed)
    X,Y,Z=[a.astype('f')*dx for a in np.ogrid[-40:40,-40:40,-40:40]]
    s=[50,66,48,72,56,62,52,68][seed];tilt=[-.38,-.53,-.26,-.68,-.6,-.37,-.49,-.3][seed]
    shift=np.sin(Z*2*np.pi/L)*L/(2*np.pi)
    q=((X-.10*(-1)**seed*shift)**2+(Y-tilt*shift)**2)/(2*s*s)
    def noise(width):
        a=ndimage.gaussian_filter(rng.standard_normal((N,)*3,dtype='f'),width,mode='wrap')
        return a/a.std()
    temp=.12*np.exp(-q)*(1+.19*noise(1.8)+.1*noise(.85))
    w=2.05*(np.exp(-q)-np.exp(-q/9)/9)*9/8
    U=np.stack([.23*noise(2),.23*noise(2)-1.2,w+.18*noise(2),temp]).astype('f')
    freq=fft.fftfreq(N,d=dx).astype('f')*np.float32(2*np.pi)
    K=np.meshgrid(freq,freq,abs(freq[:N//2+1]),indexing='ij')
    k2=sum(a*a for a in K);inv=1/np.where(k2==0,1,k2)
    filt=np.exp(-20*(np.sqrt(k2)*dx/np.pi)**14)
    def project(U,step):
        a=fft.rfftn(U,axes=(1,2,3))
        dot=sum(a[i]*K[i] for i in range(3))*inv
        for i in range(3):a[i]-=dot*K[i]
        # Constant subgrid eddy viscosity/diffusivity. Spectral cutoff damps grid noise.
        a[:3]*=np.exp(-step*1.6*k2)*filt
        a[3]*=np.exp(-step*2.2*k2)*filt
        return fft.irfftn(a,axes=(1,2,3))
    def rhs(A):
        out=np.zeros_like(A)
        for j in range(3):out-=A[j]*(np.roll(A,-1,j+1)-np.roll(A,1,j+1))/(2*dx)
        out[2]+=9.81/295*(A[3]-A[3].mean())
        return out
    U=project(U,0);logs=[];fields=[]
    for i in range(35):
        d=sum((np.roll(U[j],-1,j)-np.roll(U[j],1,j))/(2*dx) for j in range(3))
        logs.append([seed,i,U[3].max(),U[2].max(),np.std(d),np.max(np.sum(abs(U[:3]),axis=0))*dt/dx])
        if i>=32:
            # Recenter at weighted core of flight-height velocity. Keep displacement over the burst.
            if i==32:
                weights=np.maximum(U[2,:,:,40]-.75,0)**2;cx=(X[:,:,0]*weights).sum()/weights.sum();cy=(Y[:,:,0]*weights).sum()/weights.sum()
            fields.append(U.copy())
        if i==34:break
        mid=project(U+rhs(U)*(.5*dt),dt*.5)
        U=project(U+dt*rhs(mid),dt)
    assert np.isfinite(U).all() and max(r[-1] for r in logs)<.9
    U=np.array(fields);np.savez(f'flow/{seed}.npz',T=U[:,3],w=U[:,2],center=[cx,cy],spacing=dx)
    print(logs[-1],cx,cy,flush=True);return logs
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool,open('results/flow.csv','w',newline='') as f:
        out=csv.writer(f);out.writerow('seed t peak_K peak_w divergence_rms max_CFL'.split())
        for rows in pool.map(run,range(8)):out.writerows(rows)
