"""Thermal comparison. Detector NETD is a random component, never absolute accuracy."""
from physics import R,np,H,directions,field,band,P,cv2,temps,radiance
from optics import times,speed,locations
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import map_coordinates
import csv
def specs(name,down=45,yaw=0,small=False):
    lep=name=='Lepton'
    fv=np.rad2deg(2*np.arctan(.75*np.tan(np.deg2rad(57/2))))
    return dict(nx=(40 if small else 160) if lep else 32,ny=(30 if small else 120) if lep else 24,hfov=57 if lep else 55,vfov=fv if lep else 35,down_deg=down,yaw_deg=yaw)
def mix(X,Y,D,k):
    ground=np.load('scenes/ground.npy');n=len(ground)
    T=cv2.remap(ground,np.float32((.5+X/12000)*n-.5),np.float32((.5-(Y-4000)/12000)*n-.5),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    tau=np.exp(-k*D)
    L=tau*(.96*band(T)+.04*band(270.))+(1-tau)*band(297.)
    return np.interp(L,radiance,temps)
def native(name):
    # Direct comparison to the original tilted Gaussian which extends to the ground.
    lep=name=='Lepton';hz=8.7 if lep else 8;net=.05 if lep else .1*np.sqrt(8)
    (a,b,c),*_=directions(specs(name));D=-H/c;k=.00013
    delta=[]
    for i in range(int(2*hz)):
        t=i/hz;T=mix(a*D,b*D+speed*t,D,k)
        slope=(band(297.01)-band(296.99))/(band(T+.01)-band(T-.01))
        d=0
        for f in (np.arange(160)+.5)/160:
            s=f*D
            d=d+field(a*s,b*s+speed*t,H+c*s,t,P,deriv=False)*np.exp(-k*s)*k*D/160
        delta.append(slope*d)
        if not i:np.savez('results/'+name+'.npz',ground_K=T,difference_K=delta[0],sensor_K=T+delta[0]+np.random.default_rng(55).normal(0,net,T.shape))
    return [name,len(delta),net,np.max(delta),np.linalg.norm(delta[0])/net,np.linalg.norm(delta)/net]
def local(job):
    name,down,az=job
    p=specs(name,down,az,True)
    (a,b,c),_,_,_,right,dn,front=directions(p)
    D=-H/c; mid=np.stack([a*D,b*D,c*D],axis=2).reshape(-1,3).astype('f')
    steps=np.arange(4,1100,8,dtype='f')
    rays=[];mask=np.ones(len(mid),bool)
    for t in times:
        g=mid.copy();g[:,1]+=(1-t)*speed
        ray=g/np.linalg.norm(g,axis=1)[:,None]
        rays.append(ray[:,:,None]*steps[None,None,:])
        mask&=(abs(g@right/(g@front))<np.tan(np.deg2rad(p['hfov']/2)))&(abs(g@dn/(g@front))<np.tan(np.deg2rad(p['vfov']/2)))
    # Vertical support restricted to a local slab extending ~450m below the aircraft.
    # No multiple copies of the periodic flow. Three gray extinction assumptions.
    kappas=np.float32([.03,.13,.30])*.001
    w=np.exp(-steps[:,None]*kappas[None,:])*kappas[None,:]*8
    total=[]
    for seed in range(8):
        file=np.load(f'flow/{seed}.npz');T=file['T'];cx,cy=file['center']
        # window to zero at box boundaries
        h=np.clip((39-abs(np.arange(-40,40,dtype='f')))/5,0,1)
        taper=h[:,None,None]*h[None,:,None]*h[None,None,:]
        snapshots=[]
        for i,t in enumerate(times):
            plume=(T[i//2]+T[(i+1)//2])*.5*taper
            row=[]
            for x,y in locations(seed):
                coords=(rays[i]+np.float32([cx-x,cy-y+speed*t,0])[None,:,None]).transpose(1,0,2)/12+40
                b=map_coordinates(plume,coords,order=1,mode='constant')
                row.append((b@w)*mask[:,None])
            snapshots.append(row)
        total.append(np.array(snapshots).transpose(1,0,2,3))
        print(job,seed,flush=True)
    # First-order brightness approximation dB/dT_air divided by dB/dT_scene ~1.
    np.savez('cache/'+name+str(down)+'.npz',K=np.concatenate(total),mask=mask)
if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        jobs=[pool.submit(local,j) for j in [('MLX',45,0),('Lepton',45,0),('Lepton',25,20)]]
        with open('results/native.csv','w',newline='') as f:
            w=csv.writer(f);w.writerow('sensor frames noise_K max_signal_K single_dprime burst_dprime'.split())
            for row in pool.map(native,['MLX','Lepton']):w.writerow(row);f.flush();print(row,flush=True)
        for job in jobs:job.result()
