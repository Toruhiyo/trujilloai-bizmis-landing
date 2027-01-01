"""Close views of the collar in the workbench. blender -b -P zoom.py -- a.ply,b.ply out.png"""
import bpy,sys,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
COL={'now-hood':(.95,.55,.25,1),'new-hood':(.95,.55,.25,1),'new-cords':(.95,.95,.95,1)}
for f in a[0].split(','):
    bpy.ops.wm.ply_import(filepath=f); o=bpy.context.object; n=f.split('/')[-1][:-4]; o.color=COL.get(n,(.75,.5,.38,1) if 'skin' in n else (.1,.1,.1,1))
    for p in o.data.polygons: p.use_smooth=True
sc.render.engine='BLENDER_WORKBENCH'; s=sc.display.shading; s.light='STUDIO'; s.color_type='OBJECT'; s.show_cavity=True; s.show_shadows=True
sc.render.resolution_x=900; sc.render.resolution_y=800; cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=.56
c=Vector((0,-.12,-.2))
for i,(yaw,pitch) in enumerate([(0,8),(38,12),(-38,12),(0,45)]):
    y,p=math.radians(yaw),math.radians(pitch); d=Vector((math.sin(y)*math.cos(p),math.sin(p),math.cos(y)*math.cos(p))); cam.location=c+d*3
    z=d; x=Vector((0,1,0)).cross(z).normalized(); yv=z.cross(x); from mathutils import Matrix
    cam.rotation_euler=Matrix((x,yv,z)).transposed().to_euler(); sc.render.filepath=f'{a[1]}{i}.png'; bpy.ops.render.render(write_still=True)
