"""Run headless with Blender 4.3. Sensor renders use only an emission map and sky."""
import bpy, math, os, json
from mathutils import Vector
from math import sin,cos,pi,radians as rad
os.chdir(os.path.dirname(os.path.abspath(__file__)))
C=json.load(open('config.json')); V=C['visible']; R=C['thermal']; H=C['height_m']
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; S.world=bpy.data.worlds.new('Sky'); S.world.color=(.32,.52,.74)
S.render.engine='CYCLES'; S.cycles.samples=2; S.cycles.use_denoising=False; S.cycles.max_bounces=1
S.render.resolution_percentage=100; S.view_settings.view_transform='Standard'
S.render.image_settings.file_format='PNG'; S.render.image_settings.color_depth='16'
S.render.image_settings.color_mode='RGB';S.render.fps=60
def mat(name,c):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);return m
m=mat('Agricultural albedo',(.1,.15,.04));m.use_nodes=True
tree=m.node_tree; tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(os.path.abspath('data/land.jpg'));tex.image.pack()
em=tree.nodes.new('ShaderNodeEmission');tree.links.new(tex.outputs[0],em.inputs[0]);tree.links.new(em.outputs[0],tree.nodes.get('Material Output').inputs[0])
bpy.ops.mesh.primitive_plane_add(size=120000,location=(0,4000,0));land=bpy.context.object;land.name='12 km repeated ground tile';land.data.materials.append(m)
for uv in land.data.uv_layers.active.data:uv.uv=(uv.uv-Vector((.5,.5)))*10+Vector((.5,.5))
bpy.ops.object.empty_add(type='PLAIN_AXES',location=(0,0,H));rig=bpy.context.object;rig.name='Aircraft trajectory | +Y north'
def cam(name,spec):
    bpy.ops.object.camera_add();o=bpy.context.object;o.parent=rig;o.name=name;o.data.clip_end=65000
    o.rotation_euler=(rad(90-spec['down_deg']),0,-rad(spec['yaw_deg']))
    o.data.sensor_fit='HORIZONTAL'
    if spec==V:o.data.sensor_width=V['pitch_um']*.001*V['nx'];o.data.lens=V['lens_mm']
    else:o.data.angle=rad(spec['hfov']);o['vertical_FOV_numeric_degrees']=spec['vfov']
    return o
vis=cam('IMX296 | visible',V);ir=cam('MLX90640 | horizontal FOV guide',R)
S.camera=vis;S.render.resolution_x=V['nx'];S.render.resolution_y=V['ny']
for t in C['frame_times_s']:
    rig.location.y=t*C['speed_mps'];rig.keyframe_insert('location',frame=1+round(60*t))
for i,t in enumerate(C['frame_times_s']):
    S.frame_set(1+round(60*t));S.render.filepath=os.path.abspath('data/base%d.png'%i)
    bpy.ops.render.render(write_still=True)
S.frame_set(1);S.frame_end=1+round(60*max(C['frame_times_s']))
white=mat('Pearl',(.86,.90,.94));black=mat('Glazing',(.025,.085,.15));red=mat('Markings',(.95,.18,.025))
def mesh(name,verts,faces,material,smooth=False):
    d=bpy.data.meshes.new(name);d.from_pydata(verts,[],faces);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.parent=rig;d.materials.append(material)
    if smooth:
        for f in d.polygons:f.use_smooth=True
        mod=o.modifiers.new('Rounded','SUBSURF');mod.levels=2;mod.render_levels=2
    o.hide_render=True
    return o
def loft(name,rings,mat):
    v=[];f=[]
    for k,(y,z,w,h) in enumerate(rings):
        for i in range(24):
            a=2*pi*i/24;v.append((w*cos(a),y,z+h*sin(a)));j=24*k+i;l=24*k+(i+1)%24
            if k:f.append((j-24,j,l,l-24))
    mesh(name,v,f,mat,True)
loft('Fuselage',[(-6.2,.04,0,0),(-5.94,.04,.09,.1),(-3.2,-.02,.11,.12),(-1.5,-.23,.27,.32),(-.45,-.33,.35,.42),(.6,-.32,.34,.33),(1.18,-.31,.24,.20),(1.48,-.28,0,0)],white)
loft('Canopy',[(-1,-.1,0,0),(-.64,-.08,.3,.16),(0,-.07,.32,.32),(.58,-.1,.27,.24),(1.2,-.21,0,0)],black)
def wing(name,sec,material,vertical=False):
    v=[];f=[]
    for k,(x,y,z,ch) in enumerate(sec):
        for i in range(24):
            a=2*pi*i/24; u=(1-cos(a))*.5; thick=.065*ch*sin(a)*(1.2-.5*u)
            v.append((x+thick*vertical,y-u*ch,z+thick*(not vertical)))
            j=k*24+i;l=k*24+(i+1)%24
            if k:f.append((j-24,l-24,l,j))
    mesh(name,v,f,material,True)
for s in [-1,1]:
    wing('Main wing',[(s*x,y,z,w) for x,y,z,w in [(0,-.62,-.17,1.12),(3,-.65,-.09,.99),(6,-.76,.06,.72),(8.3,-.92,.24,.43),(8.9,-1.06,.32,.25),(9,-1.13,.5,.16)]],white)
    wing('Winglet',[(s*8.98,-1.11,.43,.21),(s*9,-1.13,.57,.19),(s*9.03,-1.23,.77,.07)],red)
    wing('Stabilizer',[(0,-5.65,1.2,.63),(s*1,-5.75,1.2,.45),(s*1.38,-5.9,1.2,.25)],white)
wing('Fin',[(0,-5.06,0,1.12),(0,-5.5,.82,.72),(0,-5.72,1.21,.52)],white,True)
# Wire guides are excluded from all sensor renders.
p=C['plume']
for z in range(0,H+251,125):
    x=p['x']+(z-H)*p['tilt_x'];y=p['y']+(z-H)*p['tilt_y']
    bpy.ops.mesh.primitive_circle_add(vertices=48,radius=1.4*p['sigma'],location=(x,y,z))
    b=bpy.context.object;b.hide_render=True;b.name='Truth | initial cross-section %d m'%z;b.color=(.1,1,.55,1)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_location=(0,-1,H)
        a.spaces.active.region_3d.view_distance=17
        a.spaces.active.clip_end=60000
        a.spaces.active.shading.color_type='MATERIAL'
        a.spaces.active.overlay.show_overlays=False
S['Notes']='Viewport glider + initial truth rings excluded from clean sensor passes. Toggle Overlays for guides. See README.'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('ThermalBench.blend'))
