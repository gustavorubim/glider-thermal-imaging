"""Parametric open-ended optical bench fixture. All dimensions in millimetres."""
import cadquery as cq, math,json
from pathlib import Path
out=Path('rig');out.mkdir(exist_ok=True)
def box(w,l,h,x=0,y=0,z=0):
    return cq.Workplane('XY').box(w,l,h,centered=(True,True,False)).translate((x,y,z))
def cyl(r,h,x,y,z):
    return cq.Workplane('XY').circle(r).extrude(h).translate((x,y,z))
def slot(x,y,l,w,ang=0):
    return cq.Workplane('XY').slot2D(l,w,ang).extrude(9).translate((x,y,-1))
W,L=120,84
plate=box(W,L,5).edges('|Z').fillet(4)
plate=plate.cut(slot(-17,0,28,7,90))
for y in (-14,14):
    plate=plate.cut(slot(24,y,18,3.5))
# Second set for perpendicular narrow ties or a different breakout
for x in (9,39):plate=plate.cut(slot(x,0,16,3.5,90))
for x in (-29,-5):plate=plate.cut(slot(x,31,10,3))
hood=box(94,L,3,z=54).union(box(3,L,50,-45.5,0,5)).union(box(3,L,50,45.5,0,5))
for x in [-53,53]:
    hood=hood.union(box(14,L,4,x,0,5).edges('|Z').fillet(2))
for x in range(-30,36,10):
    hood=hood.cut(slot(x,12,32,4,90).translate((0,0,53)))
rail=box(14,L,13,z=-13).edges('|Z').fillet(2)
for y in [-31,31]:
    rail=rail.cut(cyl(1.75,18,0,y,-15))
    nut=cq.Workplane('XY').polygon(6,6.9).extrude(5.5).translate((0,y,-14))
    rail=rail.cut(nut)
    for x in [-53,53]:
        tool=cyl(1.75,14,x,y,-1);plate=plate.cut(tool);hood=hood.cut(tool)
# M3 x 20 passes through 4+5+8.5 mm to a nut with a 4.5 mm recess.
parts={'Plate':plate,'Bridge':hood,'RunnerLeft':rail.translate((-53,0,0)),'RunnerRight':rail.translate((53,0,0))}
# Keep-out envelopes only. Optical axis points toward negative Y.
case=box(40,13,40,-17,0,5)
lens=cq.Workplane('XZ').circle(17.5).extrude(44).translate((-17,-6.5,26))
foot=box(25,15,4,-17,0,5)
imu=box(25.4,18,2,24,0,7)
pad=box(25.4,18,2,24,0,5)
proxies={'Camera':case.union(foot),'Lens':lens,'IMU':imu,'Pad':pad}
assembly=cq.Assembly(name='OpticalBench')
chk={}
for k,part in {**parts,**proxies}.items():
    assert part.val().isValid() and len(part.solids().vals())==1,k
    color={'Plate':'darkslategray','Bridge':'lightblue','RunnerLeft':'black','RunnerRight':'black','Camera':'forestgreen','Lens':'black','IMU':'darkviolet','Pad':'gray'}[k]
    assembly.add(part,name=k,color=cq.Color(color))
    if k in parts:
        for fmt in ['step','stl']:cq.exporters.export(part,str(out/f'{k}.{fmt}'),tolerance=.035,angularTolerance=.12)
        chk[k]=round(part.val().Volume()/1000,2)
    else:cq.exporters.export(part,str(out/f'proxy_{k}.stl'))
    for j,other in parts.items():
        if k==j:continue
        vol=part.val().intersect(other.val()).Volume()
        assert vol<1e-5,(k,j,vol)
assembly.save(str(out/'BenchFixture.step'))
(out/'checks.json').write_text(json.dumps(chk,indent=2))
print('volumes cm3',chk)
