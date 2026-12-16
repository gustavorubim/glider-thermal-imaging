"""Illustrative assembly view of the exported CAD in Blender. Sensor envelopes are schematic."""
import bpy,os,pathlib,math
from mathutils import Vector
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.world=bpy.data.worlds.new('sky')
S.world.color=(.42,.48,.56);S.render.engine='CYCLES';S.cycles.samples=16;S.cycles.use_denoising=False;S.render.resolution_percentage=100
S.render.resolution_x=1320;S.render.resolution_y=1050
S.view_settings.view_transform='AgX'
def mat(name,col,metal=0,rough=.4):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=(*col,1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough
    return m
white=mat('shell',(.47,.69,.76));blue=mat('tray',(.035,.15,.22));dark=mat('lens',(.018,.024,.036),.3)
metal=mat('steel',(.3,.34,.43),.8,.22);gold=mat('contacts',(.8,.42,.042),.6);glass=mat('glass',(.016,.053,.11),.45,.12)
pcb=mat('pcb',(.055,.23,.09));purple=mat('imu',(.26,.085,.41))
mats=dict(Plate=blue,Bridge=white,RunnerRight=dark,RunnerLeft=dark,proxy_Camera=pcb,proxy_Lens=dark,proxy_IMU=purple,proxy_Pad=dark)
def obj(m,b=.2):
    o=bpy.context.object;o.data.materials.append(m)
    if b:
        mod=o.modifiers.new('Bevel','BEVEL');mod.width=b;mod.segments=3;mod.limit_method='ANGLE'
    return o
for p in pathlib.Path('rig').glob('*.stl'):
    bpy.ops.wm.stl_import(filepath=str(p.resolve()));o=obj(mats[p.stem],.36);o.name=p.stem
    if p.stem=='Bridge':bridge=o
def cyl(loc,r,h,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=72,radius=r,depth=h,location=loc,rotation=rot);return obj(m,.14)
def cube(loc,dim,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);bpy.context.object.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return obj(m,.14)
for y,r,h,m in [(-51,17,1,dark),(-51.6,13.5,.4,metal),(-52,12,.5,glass),(-52.3,8,.2,glass),(-18,17.7,1,metal),(-23,17.7,1,gold)]:cyl((-17,y,26),r,h,m,(math.pi/2,0,0))
for y in range(-47,-30,2):cyl((-17,y,26),17.8,.9,dark,(math.pi/2,0,0))
for x in [-33,-1]:
    for z in [9,41]:cyl((x,-6.7,z),1.25,.6,metal,(math.pi/2,0,0))
for i in range(9):cyl((14+i*2.5,-7,9.05),.7,.14,gold)
cube((24,0,9.6),(4,4,1.2),dark);cube((34,1,10.3),(5,7,2.6),white)
for x in [16,18,20]:cube((x,1,9.6),(1.1,2.3,1),metal)
cube((0,0,-15),(2000,2000,3),mat('back',(.78,.82,.86)))
for pos,pow,size in [((-100,-140,240),700000,160),((150,30,180),500000,145),((-180,110,130),380000,150)]:
    bpy.ops.object.light_add(type='AREA',location=pos);l=bpy.context.object;l.data.energy=pow;l.data.shape='DISK';l.data.size=size;l.rotation_euler=(Vector((0,0,20))-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();S.camera=bpy.context.object;cam=S.camera;cam.data.type='ORTHO'
for j in (0,1):
    bridge.location.z=39*j
    cam.location=(136,-255,141+69*j);cam.rotation_euler=(Vector((0,0,19+19*j))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=191+j*36
    S.render.filepath=os.path.abspath(f'rig/assembly{j}.png');bpy.ops.render.render(write_still=True)
