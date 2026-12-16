"""Flat 12 km agricultural scene with land-use temperatures. Map rows run north to south."""
import numpy as np, cv2, json
r=np.random.default_rng(json.load(open('config.json'))['seed'])
n=4096
rgb=np.zeros((n,n,3),np.uint8)
T=np.zeros((n,n),np.float32)
def box(x,y,w,h,c,t):
    cv2.rectangle(rgb,(x,y),(x+w,y+h),tuple(map(int,c)),-1)
    cv2.rectangle(T,(x,y),(x+w,y+h),float(t),-1)
def road(x,y,a,b,width):
    for d,c in [(width+3,(116,117,85)),(width,(155,149,133))]:
        cv2.line(rgb,(x,y),(a,b),c,d)
    cv2.line(T,(x,y),(a,b),311,width)
pal=[([76,101,55],303),([108,119,65],305),([135,132,78],307),([70,93,54],303),([161,134,89],311),([47,78,51],301),([106,127,68],305)]
y=0
while y<n:
    h=int(r.integers(48,201));x=0
    while x<n:
        w=int(r.integers(45,185));i=r.integers(len(pal));col,t=pal[i]; c=np.array(col)+r.integers(-9,10)
        box(x,y,w,h,c,t+r.normal(0,1.1))
        if i==5 or r.random()<.1:
            for a,b,rad in zip(r.integers(x,x+w,w*h//22),r.integers(y,y+h,w*h//22),r.integers(1,5,w*h//22)):
                cv2.circle(rgb,(a,b),rad,tuple(map(int,np.array([46,74,46])+r.integers(-15,16))),-1)
        elif r.random()<.75:
            tile=rgb[y:y+h,x:x+w]
            if r.random()<.5: tile[::3]=tile[::3]*.83
            else: tile[:,::3]=tile[:,::3]*.83
        if r.random()<.23:
            for j in range(4):box(x+8+j*7,y+6,4,int(r.integers(5,14)),[182,181,165],315)
        road(x,y,x,y+h,1)
        x+=w
    road(0,y,n,y,int(r.integers(1,4)));y+=h
for i in range(32):
    x,y=r.integers(0,n,2);k=r.integers(15,133)
    for j in range(10):
        a,b=r.integers(-k,k,2)
        for im,c in [(rgb,(44,84,92)),(T,299.)]:cv2.circle(im,(x+a,y+b),int(r.integers(k//2,k)) ,c,-1)
road(1483,4100,3060,0,5)
for i in range(3):
    rgb[:,:,i]=np.clip(rgb[:,:,i]+r.normal(0,6,(n,n)).astype('f'),0,255)
cv2.imwrite('data/land.jpg',rgb[:,:,::-1],[1,96])
np.save('data/ground.npy',cv2.resize(T,(1536,1536),interpolation=cv2.INTER_AREA))
