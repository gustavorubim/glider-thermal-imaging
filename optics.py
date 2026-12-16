"""Ray-integrated refractive displacements on a grid tracking fixed terrain features."""
from physics import V,H,directions,np,cv2
from scipy.ndimage import map_coordinates
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
views=[(6,25),(12,25),(16,25),(6,10),(12,10)]
times=np.arange(5)*.5; speed=100/3; pitch=.00345
# center positions, independent per flow. Split by flow rather than photon-noise draw.
def locations(seed):
    r=np.random.default_rng(1417+seed)
    a=r.uniform(0,40,32);rho=r.uniform(150,500,32)
    return np.column_stack([rho*np.sin(np.deg2rad(a)),rho*np.cos(np.deg2rad(a))])
def blocks(A):
    return A[96:992,88:1368].reshape(14,64,20,64).sum(axis=(1,3)).ravel()
def inputs(f,angle):
    V.update(lens_mm=f,down_deg=angle)
    (a,b,c),u,v,n,right,down,front=directions(V)
    D=H/np.maximum(-c,.0001);tr=np.exp(-3.912*D/30000)
    color=cv2.imread(f'scenes/{f}-{angle}.png',-1)[:,:,::-1].astype('f')/65535
    color=np.where(color<.04045,color/12.92,((color+.055)/1.055)**2.4)
    rho=tr[:,:,None]*color+(1-tr[:,:,None])*np.float32([.26,.36,.49])
    ph=np.float32(V['rgb_Wm2'])*.7*(3.45e-6)**2*350e-6*np.float32(V['rgb_nm'])*1e-9/(4*2.8**2*6.62607e-34*299792458.)
    e=cv2.GaussianBlur(rho,(0,0),.72)*ph/n[:,:,None]**4
    def pixel(A):
        m=A[:,:,1].copy();m[::2,::2]=A[::2,::2,0];m[1::2,1::2]=A[1::2,1::2,2];return m
    info=[]
    for mono in [False,True]:
        if mono:
            # Assumed broad QE; flatten exposure for near-saturation guard.
            M=(e*np.float32([.55,.6429,.50])).sum(axis=2)
            gain=min(1.,9500/np.percentile(M,99.5));M*=gain
            mu=M;gx,gy=[cv2.Sobel(M,-1,i,j,ksize=3,scale=.125) for i,j in [(1,0),(0,1)]]
            read,well=4.81,10636
        else:
            M=e*np.float32(V['rgb_QE']);gain=1;mu=pixel(M)
            gx,gy=[pixel(cv2.Sobel(M,-1,i,j,ksize=3,scale=.125)) for i,j in [(1,0),(0,1)]]
            read,well=4.93,10300
        weight=((mu<well*.95)&(c<-.03))/(mu+read**2+(well/1023)**2/12)
        info.append(np.stack([blocks(z*weight) for z in (gx*gx,gx*gy,gy*gy)],axis=1))
        print(f,angle,'mono' if mono else 'color',350*gain,np.median(mu),np.mean(mu>well),flush=True)
    def sample(Z):return Z[128:992:64,120:1368:64].ravel()
    ground=np.stack([sample(k*D) for k in (a,b,c)],axis=1)
    mask=sample(c)<-.03
    geom=[]
    for t in times:
        g=ground.copy();g[:,1]+=(1-t)*speed
        depth=g@front
        direction=g/np.linalg.norm(g,axis=1)[:,None]
        x,y=g@right/depth,g@down/depth
        # 2D vector mapping from angular bend to center-pose pixel displacement
        R=np.stack([right-x[:,None]*front,down-y[:,None]*front],axis=1)
        R*=((f/pitch)*np.linalg.norm(g,axis=1)/depth)[:,None,None]
        # Back to mid-pose: d(u0,v0)/d(u,v) by ground homography.
        u0=sample(u);v0=sample(v);q=H/(H+(t-1)*speed*front[1]*(-direction[:,2])*np.linalg.norm(g,axis=1)/depth)
        zcol=np.array([right[2],down[2]])
        J=q[:,None,None]*(np.eye(2)+((t-1)*speed/H)*np.stack([right[1]-u0*front[1],down[1]-v0*front[1]],axis=1)[:,:,None]*zcol)
        mask&=(abs(x)*f/pitch<722)&(abs(y)*f/pitch<538)
        geom.append((direction,np.float32(J@R)))
    return geom,np.array(info)*mask[None,:,None]
def bend(args):
    f,angle=args
    geom,info=inputs(f,angle)
    s=np.arange(4,1100,8,dtype='f')
    shifts=[]
    for seed in range(8):
        data=np.load(f'flow/{seed}.npz');Ts=data['T'];center=data['center'];out=[]
        for i,t in enumerate(times):
            ray,R=geom[i]
            temp=(Ts[i//2]+Ts[(i+1)//2])*.5
            # Taper the sides of the local box. No repeated plume farther downrange.
            z=np.arange(-40,40,dtype='f')
            h=np.clip((39-abs(z))/7,0,1);temp=temp*h[:,None,None]*h[None,:,None]
            grad=np.gradient(temp,12.)
            rays=ray[:,:,None]*s[None,None,:]
            w=np.maximum(0,1+rays[:,2]/H)
            positions=[]
            for px,py in locations(seed):
                local=np.float32([center[0]-px,center[1]-py+t*speed,0])
                coords=(rays+local[None,:,None]).transpose(1,0,2)/12+40
                # Periodic vertical direction. Lateral edges tapered and zero padded.
                coords[2]%=80
                g=np.stack([(map_coordinates(A,coords,order=1,mode='constant')*w).sum(axis=1) for A in grad],axis=1)
                positions.append(-8.15e-7*8*np.einsum('bjk,bk->bj',R,g))
            out.append(positions)
        shifts.append(np.array(out).transpose(1,0,2,3))
        print(f,angle,'flow',seed,flush=True)
    np.savez(f'cache/{f}-{angle}.npz',d=np.concatenate(shifts),info=info,ray=np.stack([k[0] for k in geom]),J=np.stack([k[1] for k in geom]))
if __name__=='__main__':
    Path('cache').mkdir(exist_ok=True)
    with ProcessPoolExecutor(5) as ex:list(ex.map(bend,views))
