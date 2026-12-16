"""World coordinates x east, y north, z up. Path distance s is in metres."""
import json, numpy as np, cv2
C=json.load(open('config.json')); V=C['visible']; R=C['thermal']; H=C['height_m']; P=C['plume']
F=V['lens_mm']*1000/V['pitch_um']; Q=V['well_e']/(2**V['adc_bits']-1)
cv2.setNumThreads(2)
def directions(spec,stride=1,oversample=1):
    w,h=spec['nx'],spec['ny']
    if spec is V: fx=fy=F
    else:fx,fy=[.5*n/np.tan(np.deg2rad(spec[k]/2)) for n,k in ((w,'hfov'),(h,'vfov'))]
    x,y=np.meshgrid(*[(np.arange(n*oversample//stride,dtype='f')+.5)*stride/oversample-n/2 for n in (w,h)])
    u=x/fx;v=y/fy
    a,b=np.deg2rad([spec['yaw_deg'],spec['down_deg']]);sa,ca,sb,cb=map(float,(np.sin(a),np.cos(a),np.sin(b),np.cos(b)))
    right=np.array([ca,-sa,0],dtype='f');down=np.array([-sa*sb,-ca*sb,-cb],dtype='f');front=np.array([sa*cb,ca*cb,-sb],dtype='f')
    norm=np.sqrt(1+u*u+v*v)
    ray=tuple((z+r*u+d*v)/norm for z,r,d in zip(front,right,down))
    return ray,u,v,norm,right,down,front
def field(x,y,z,t,p,rough=True,deriv=True):
    # A tilted column with a frozen, entrained temperature texture. No wind inversion.
    X=x-p['x']-p['drift_x']*t-p['tilt_x']*(z-H);Y=y-p['y']-p['drift_y']*t-p['tilt_y']*(z-H)
    s=p['sigma'];env=p['peak_K']*np.exp(-.5*(X*X+Y*Y)/s**2)
    mod=1.;gx=gy=gz=0.
    if rough:
        for length,ax,ay,az,amp,phase in [(94,.8,.45,.39,.19,.3),(42,-.32,.73,.6,.12,1.7),(18,.69,-.62,.37,.065,.9),(9,.58,.16,-.8,.029,2.3)]:
            k=2*np.pi/length;arg=k*(ax*X+ay*Y+az*(z-H-t*p['w_peak_mps']))+phase
            mod=mod+amp*np.sin(arg)
            if deriv:
                g=k*amp*np.cos(arg);gx=gx+ax*g;gy=gy+ay*g;gz=gz+az*g
    if not deriv:return env*mod
    gx=env*(gx-X*mod/s**2);gy=env*(gy-Y*mod/s**2)
    return gx,gy,env*gz-p['tilt_x']*gx-p['tilt_y']*gy
def refraction(t,p=P,rough=True):
    # First order geometric optics. The target image coordinate is sampled at (u+du,v+dv).
    ray,u,v,norm,right,down,front=directions(V,p['grid_stride'])
    x,y,z=ray;coef=-2.26e-4*p['p_hPa']*100/(287.05*p['T_K']**2)
    ds=p['step_m']; G=[np.zeros_like(x) for _ in range(3)]
    for s in np.arange(ds/2,p['path_m'],ds):
        s=float(s)
        g=field(x*s,y*s+C['speed_mps']*t,H+z*s,t,p,rough)
        weight=np.maximum(0,1+s*np.minimum(z,0)/H)
        for i in range(3):G[i]+=g[i]*weight
    def project(axis,coord):
        return coef*ds*F*norm*sum((axis[i]-coord*front[i])*G[i] for i in range(3))
    return np.stack([project(right,u),project(down,v)],axis=-1).astype('f')
def flux(i,folder='data/base'):
    srgb=cv2.imread(folder+'%d.png'%i,cv2.IMREAD_UNCHANGED)[:,:,::-1].astype('f')/65535.
    albedo=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)
    ray,_,_,norm,*_=directions(V)
    depth=H/np.maximum(-ray[2],.0001)
    trans=np.exp(-3.912*depth/(1000*V['visibility_km']))
    trans=np.where(ray[2]>=0,1,trans)[:,:,None]
    albedo=albedo*trans+(1-trans)*np.array([.26,.36,.49],dtype='f')
    # Lambertian terrain L=E*rho/pi. Pupil solid angle pi/(4*N^2). QE includes color filter.
    photons=np.array(V['rgb_Wm2'])*V['throughput']*(V['pitch_um']*1e-6)**2*V['exposure_us']*1e-6*np.array(V['rgb_nm'])*1e-9/(4*V['f_number']**2*6.62607015e-34*299792458.)
    e=cv2.GaussianBlur(albedo,(0,0),V['psf_sigma_px'])*np.float32(photons*np.array(V['rgb_QE']))/norm[:,:,None]**4
    dx=cv2.Sobel(e,cv2.CV_32F,1,0,ksize=3,scale=1/8);dy=cv2.Sobel(e,cv2.CV_32F,0,1,ksize=3,scale=1/8)
    def mosaic(a):
        b=a[:,:,1].copy();b[0::2,0::2]=a[::2,::2,0];b[1::2,1::2]=a[1::2,1::2,2];return b
    return mosaic(e),mosaic(dx),mosaic(dy)
def full(d):
    return cv2.resize(d,(V['nx'],V['ny']),interpolation=cv2.INTER_CUBIC)
def expose(mu,r):
    return np.uint16(np.clip(np.rint((r.poisson(np.maximum(mu,0))+r.normal(0,V['read_e'],mu.shape))/Q),0,2**V['adc_bits']-1))
def var(mu):return mu+V['read_e']**2+Q*Q/12
def surface(t,os=4):
    (a,b,c),*_=directions(R,oversample=os);d=-H/c
    return a*d,b*d+t*C['speed_mps'],d
def band(T):
    w=np.linspace(8e-6,14e-6,31);return sum((1e-5/k)**5/np.expm1(0.01438777/(k*T)) for k in w)/len(w)
temps=np.linspace(230,350,12001);radiance=band(temps)
def apparent(t,ground,p=P):
    """Return brightness temperatures K, without and with plume absorption/emission perturbation."""
    os=4;X,Y,D=surface(t,os);size=len(ground)
    T=cv2.remap(ground,np.float32((.5+X/12000)*size-.5),np.float32((.5-(Y-4000)/12000)*size-.5),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    k=R['extinction_per_km']*.001;tau=np.exp(-k*D)
    # emission by an effectively isothermal background path plus differential transfer
    L=tau*(.96*band(T)+.04*band(R['sky_K']))+(1-tau)*band(R['air_K'])
    slope=(band(R['air_K']+.01)-band(R['air_K']-.01))/.02
    delta=np.zeros_like(X)
    for f in (np.arange(200)+.5)/200:
        s=D*f;delta+=field(X*f,(Y-C['speed_mps']*t)*f+C['speed_mps']*t,H*(1-f),t,p,deriv=False)*np.exp(-k*s)*k*D/200
    def brightness(A):
        return np.interp(A.reshape(R['ny'],os,R['nx'],os).mean(axis=(1,3)),radiance,temps)
    return brightness(L),brightness(L+slope*delta)
