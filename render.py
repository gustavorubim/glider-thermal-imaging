import bpy,os,math
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S=bpy.context.scene;S.frame_set(61);S.render.image_settings.compression=1
for f,a in [(6,25),(12,25),(16,25),(6,10),(12,10)]:
    S.camera.data.lens=f;S.camera.rotation_euler.x=math.radians(90-a)
    S.render.filepath=os.path.abspath(f'scenes/{f}-{a}.png');bpy.ops.render.render(write_still=True)
