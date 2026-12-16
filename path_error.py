"""How stationary is a fixed ground point in radiometric images when the path changes?"""
from thermal import *
def test(angle,yaw):
    p=specs('Lepton',angle,yaw)
    (a,b,c),_,_,_,right,dn,front=directions(p);D=-H/c
    x,y=a*D,b*D+speed
    mask=np.ones_like(a,dtype=bool)
    depth=[]
    for t in np.arange(17)/8.7:
        g=np.stack([x,y-t*speed,-H*np.ones_like(x)],axis=2)
        mask&=(abs(g@right/(g@front))<np.tan(np.deg2rad(57/2)))&(abs(g@dn/(g@front))<np.tan(np.deg2rad(p['vfov']/2)))
        depth.append(np.linalg.norm(g,axis=2))
    depth=np.array(depth)
    k=.00013;F=mix(x,y,D,k)
    # Express apparent radiance at time t in terms of the midpoint apparent radiance.
    L0=band(F);air=band(297.)
    rows=[]
    for khat in [0,.000117,.00013]:
        measured=air+(L0-air)[None,:,:]*np.exp(-(k-khat)*(depth-D))
        bright=np.interp(measured,radiance,temps)
        diff=bright[:,mask]-bright[:,mask].mean(axis=0)
        rows.append([angle,khat*1000,np.sqrt(np.mean(diff**2))*1000,np.percentile(abs(diff),95)*1000])
    return rows
if __name__=='__main__':
    with open('results/path.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('angle k_corrected_km rms_residual_mK p95_abs_mK'.split())
        for a,b in [(45,0),(25,20)]:w.writerows(test(a,b))
