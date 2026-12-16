"""Pixel-level pose test of an IMU prior and camera feature alignment, no clean reference."""
import numpy as np,cv2,csv
from scipy.spatial.transform import Rotation
from physics import V,directions,expose,Q,H
cv2.setNumThreads(3)
f=6/.00345;V['down_deg']=25
(a,b,c),u,v,n,r,d,fwd=directions(V)
K=np.array([[f,0,727.5],[0,f,543.5],[0,0,1.]])
E=np.stack([r,d,fwd]);Ki=np.linalg.inv(K)
def hom(t,rot):
    # Midpoint image to another camera over an infinite flat plane.
    return K@Rotation.from_rotvec(rot).as_matrix()@(np.eye(3)+np.outer(E[:,1]*(t-1)*100/3,E[:,2])/H)@Ki
img=cv2.imread('scenes/6-25.png',-1)[:,:,::-1].astype('f')/65535.
rho=np.where(img<=.04045,img/12.92,((img+.055)/1.055)**2.4)
tr=np.exp(-3.912*(-H/c)/30000)[:,:,None];rho=tr*rho+(1-tr)*np.float32([.26,.36,.49])
phot=np.float32(V['rgb_Wm2'])*.7*(3.45e-6)**2*350e-6*np.float32(V['rgb_nm'])*1e-9/(4*2.8**2*6.62607e-34*299792458.)
e=cv2.GaussianBlur(rho,(0,0),.72)*phot*np.float32(V['rgb_QE'])/n[:,:,None]**4
rng=np.random.default_rng(8320)
def image(A):
    rgb=cv2.warpPerspective(e,A,(1456,1088),flags=cv2.INTER_LANCZOS4)
    m=rgb[:,:,1].copy();m[::2,::2]=rgb[::2,::2,0];m[1::2,1::2]=rgb[1::2,1::2,2]
    raw=expose(m,rng)
    return np.uint8(np.clip((cv2.cvtColor(raw,cv2.COLOR_BayerRGGB2GRAY).astype('f')-60)*.72,0,255))
base=image(np.eye(3));mask=np.zeros_like(base);mask[100:-100,100:-100]=255
pts=cv2.goodFeaturesToTrack(base,1000,.008,14,mask=mask)
gx,gy=np.meshgrid(np.linspace(160,1296,18),np.linspace(160,928,14));check=np.stack([gx.ravel(),gy.ravel()],axis=1).reshape(-1,1,2)
def proj(p,M):return cv2.perspectiveTransform(p,M)
rows=[]
for j in range(60):
    t=j/30
    rot=rng.normal(0,.0006,3);actual=hom(t,rot);prior=hom(t,rot+rng.normal(0,5e-6,3))
    target=image(actual)
    res,ok,err=cv2.calcOpticalFlowPyrLK(base,target,pts,proj(pts,prior),flags=cv2.OPTFLOW_USE_INITIAL_FLOW,winSize=(25,25),maxLevel=1,criteria=(3,30,.0005))
    sel=ok.ravel().astype(bool)&(err.ravel()<15)
    fit,inl=cv2.findHomography(pts[sel],res[sel],cv2.RANSAC,.4)
    rms=lambda M:np.sqrt(np.mean(np.sum((proj(check,M)-proj(check,actual))**2,axis=2)))
    rows.append([t,rms(hom(t,np.zeros(3))),rms(prior),rms(fit),int(inl.sum())])
with open('results/motion.csv','w',newline='') as out:
    writer=csv.writer(out);writer.writerow('seconds uncorrected_px imu_px fit_px inliers'.split());writer.writerows(rows)
print('median',np.median(rows,axis=0))
