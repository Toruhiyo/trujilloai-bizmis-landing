import bpy,sys,math,glob
from mathutils import Vector
files=sys.argv[sys.argv.index('--')+1].split(','); out=__import__('os').path.abspath(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.read_factory_settings(use_empty=True)
col={'hood':(.97,.62,.3,1),'cords':(.95,.95,.95,1),'skin':(.85,.55,.38,1),'hair':(.12,.1,.1,1),'hole':(.35,.2,.1,1)}
for f in files:
    bpy.ops.wm.ply_import(filepath=f); o=bpy.context.object; k=f.split('/')[-1].split('.')[0]; mat=bpy.data.materials.new(k); mat.diffuse_color=next((v for a,v in col.items() if a in k),(1,.6,.3,1)); o.data.materials.clear(); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth=True
s=bpy.context.scene; s.render.engine='BLENDER_WORKBENCH'; s.display.shading.light='MATCAP' if False else 'STUDIO'; s.display.shading.color_type='MATERIAL'; s.display.shading.show_cavity=True; s.display.shading.show_shadows=False
s.render.resolution_x=s.render.resolution_y=560; s.world=bpy.data.worlds.new('w'); s.display.shading.background_type='VIEWPORT'; s.display.shading.background_color=(1,1,1)
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=.72; co=bpy.data.objects.new('c',cam); s.collection.objects.link(co); s.camera=co
t=Vector((0,-.10,-.24))
for n,(yaw,pit) in {'front':(0,6),'q':(38,10),'side':(90,5),'back':(180,10)}.items():
    a=math.radians(yaw); p=math.radians(pit); d=Vector((math.sin(a)*math.cos(p),math.sin(p),math.cos(a)*math.cos(p))); co.location=t+d*3
    z=d; x=Vector((0,1,0)).cross(z).normalized(); y=z.cross(x); from mathutils import Matrix; co.matrix_world=Matrix.Translation(co.location)@Matrix((x,y,z)).transposed().to_4x4()
    s.render.filepath=f'{out}-{n}.png'; bpy.ops.render.render(write_still=True)
