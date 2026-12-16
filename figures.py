import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np, csv,cv2
def read(p):
    with open('results/'+p+'.csv') as f:return list(csv.DictReader(f))
def get(tab,**kwargs):
    return next(r for r in tab if all(r[k]==v for k,v in kwargs.items()))
ir=read('thermal');vis=read('sweep')
def score(mode):return float(get(ir,sensor='Lepton',down='45',mode=mode,visible='none',extinction_km='0.13')['detected_and_within75'])
bg='#0a1b28';ink='#f5f8fb';muted='#adc3d5';mint='#60e4c4';gold='#ffbf6c';blue='#69b8fa'
def label(x,y,s,size=11,col=ink,b=False,**kw):
    fig.text(x,y,s,size=size,color=col,weight='bold' if b else 'normal',**kw)
def photo(box,img,**kw):
    a=fig.add_axes(box);a.imshow(img,aspect='auto',**kw);a.axis('off')
fig=plt.figure(figsize=(13,7.8),facecolor=bg)
label(.046,.94,'GLIDER OPTICS     /     EXPERIMENT 02                                         THERMAL IMAGING     •     SIMULATED',11,mint,True)
label(.044,.86,'The background determines whether the Lepton works',22,ink,True)
label(.046,.806,'Success means an alarm and a core location within 75 m. The search threshold targets 5% false alarms.',12,muted)
d=np.load('results/Lepton.npz')
for j,(title,img,cmap,unit) in enumerate([('What the camera sees',d['sensor_K']-273.15,'inferno','Apparent ground temperature  /  °C'),('What the air contributes',d['difference_K']*1e3,'magma','Modeled signal alone  /  mK')]):
    x=.048+.274*j;label(x,.723,title,12,ink,True)
    a=fig.add_axes([x,.40,.237,.293]);im=a.imshow(img,cmap=cmap,aspect='auto',interpolation='nearest');a.axis('off')
    bar=fig.colorbar(im,cax=fig.add_axes([x,.367,.237,.012]),orientation='horizontal')
    bar.ax.tick_params(labelsize=9,colors=muted,length=0);bar.outline.set_visible(False);label(x,.294,unit,10,muted)
label(.602,.723,'Lepton 3.5  /  45° down',13,ink,True)
for i,(m,title) in enumerate([('known','Exact background'),('paired','Separate clear-air exposure'),('fixed','Background from moving frames'),('offset','Also remove frame offsets'),('5mK','Also allow 5 mK smooth variation')]):
    y=.654-.082*i;val=score(m);label(.602,y,title,10.8);label(.948,y,f'{val:.1%}',12,mint if i<2 else gold,True,ha='right')
    for p,w,c in [(0,.346,'#243e51'),(0,.346*val,mint if i<2 else gold)]:fig.add_artist(plt.Rectangle((.602+p,y-.027),w,.012,transform=fig.transFigure,color=c))
fig.add_artist(plt.Line2D([.046,.95],[.233,.233],transform=fig.transFigure,color='#325165'))
label(.046,.164,'27×',25,mint,True);label(.15,.163,'gain in ideal burst detectability over the MLX90640',13,ink,True)
label(.046,.103,'Images and gain use the original tilted plume. The bars use 96 held-out positions in three modeled flows with 128 noise draws each.',10.5,muted)
label(.046,.063,'One static background per tracked patch is assumed in the moving case. Smooth variation is a sensitivity test, not a measured sensor error.',10.5,muted)
fig.savefig('results/LeptonStudy.png',dpi=150);plt.close()
fig=plt.figure(figsize=(13,8.4),facecolor='#f6f8fa');navy='#112d40';slate='#426076';teal='#007968'
label(.045,.936,'GLIDER OPTICS    /    BENCH FIXTURE     •     REV A',11,teal,True)
label(.043,.863,'One camera and an IMU on a shared base',24,navy,True)
label(.045,.81,'Open ends for the lens and ribbon cable. The Raspberry Pi stays outside the fixture.',12,slate)
for i in [0,1]:
    data=plt.imread('rig/assembly%d.png'%i)
    photo([.045+i*.463,.36,.445,.42],data)
label(.046,.321,'Assembled     /     120 × 84 × 70 mm',11,navy,True);label(.508,.321,'Lift-off bridge     /     sensor envelopes shown',11,navy,True)
label(.046,.255,'Raspberry Pi 40-pin header',11,teal,True);label(.50,.255,'Adafruit LSM6DSOX',11,teal,True)
for j,(l,r,c) in enumerate([('Pin 1     3.3 V','VIN','#c24c2f'),('Pin 6     Ground','GND','#364958'),('Pin 3     GPIO 2','SDA','#008570'),('Pin 5     GPIO 3','SCL','#197aba')]):
    y=.203-j*.046;label(.046,y,l,11,navy);label(.5,y,r,11,navy,True)
    fig.add_artist(plt.Line2D([.211,.472],[y+.006]*2,transform=fig.transFigure,color=c,lw=2))
label(.69,.255,'Camera interface',11,teal,True)
for j,s in enumerate(['Pi GS camera → CSI ribbon → Pi','Pi 4B     15 to 15 pins','Pi 5        15 to 22 pins','Ground prototype only']):
    label(.69,.203-j*.046,s,11,navy)
fig.savefig('results/BenchFixture.png',dpi=130);plt.close()
