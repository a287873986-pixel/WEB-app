import bpy, math, os, sys
from mathutils import Vector
RX=int(os.environ.get('RX',1080)); RY=int(os.environ.get('RY',1920)); SAMP=int(os.environ.get('SAMP',48))
F0=int(os.environ.get('F0',1)); F1=int(os.environ.get('F1',150)); OUT=os.environ.get('OUT','/tmp/eye_')
DEN=os.environ.get('DEN','1')=='1'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'; s.cycles.samples=SAMP; s.cycles.use_denoising=DEN; s.cycles.device='CPU'
if os.environ.get('GPU')=='1':
    pr=bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX','CUDA'):
        try:
            pr.compute_device_type=t; pr.get_devices()
            if any(d.type==t for d in pr.devices): break
        except Exception as e: print('gpu',t,e)
    for d in pr.devices: d.use=(d.type!='CPU')
    print('GPU devices:',[(d.name,d.type,d.use) for d in pr.devices])
    s.cycles.device='GPU'
s.cycles.max_bounces=8; s.cycles.transparent_max_bounces=8
s.render.resolution_x=RX; s.render.resolution_y=RY; s.render.fps=30
s.view_settings.view_transform='AgX' if 'AgX' in [i.identifier for i in s.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
s.view_settings.look='None'
# world: deep navy gradient-ish
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree
bg=nt.nodes['Background']; bg.inputs[0].default_value=(0.012,0.02,0.06,1); bg.inputs[1].default_value=1.0

def M(name,col,rough=0.3,alpha=1.0,trans=0.0,emit=None,estr=0.0,ior=1.45,sss=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=col; b.inputs['Roughness'].default_value=rough
    b.inputs['Alpha'].default_value=alpha; b.inputs['IOR'].default_value=ior
    b.inputs['Transmission Weight'].default_value=trans
    if sss: b.inputs['Subsurface Weight'].default_value=sss
    if emit: b.inputs['Emission Color'].default_value=emit; b.inputs['Emission Strength'].default_value=estr
    m.blend_method='BLEND' if alpha<1 else 'OPAQUE'
    return m
def smooth(o):
    for p in o.data.polygons: p.use_smooth=True
def cutaway(o, depth=0.0):
    # remove the half facing the camera (y<depth)
    bpy.ops.mesh.primitive_cube_add(size=10, location=(0,-5+depth,0)); c=bpy.context.object
    md=o.modifiers.new('cut','BOOLEAN'); md.object=c; md.operation='DIFFERENCE'; md.solver='EXACT'
    c.hide_render=True; c.hide_viewport=True
    return c

# pivot at cornea side: eye body stretches backwards along +X
bpy.ops.object.empty_add(location=(-1,0,0)); piv=bpy.context.object
def sphere(r,loc=(0,0,0),seg=96,ring=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=loc,segments=seg,ring_count=ring); o=bpy.context.object; smooth(o); return o
# sclera shell (thick): outer minus inner via solidify
scl=sphere(1.0); scl.modifiers.new('sol','SOLIDIFY').thickness=0.06
scl.data.materials.append(M('sclera',(0.93,0.91,0.86,1),0.35,sss=0.15))
cutaway(scl)
# choroid/retina inner layer
ret=sphere(0.935); ret.modifiers.new('sol','SOLIDIFY').thickness=0.025
ret.data.materials.append(M('retina',(0.85,0.28,0.18,1),0.45,emit=(0.9,0.3,0.15,1),estr=0.15))
# only back part of retina: cut front (x<-0.2) too
cutaway(ret)
bpy.ops.mesh.primitive_cube_add(size=4,location=(-2.25,0,0)); cf=bpy.context.object; cf.hide_render=True; cf.hide_viewport=True
md=ret.modifiers.new('front','BOOLEAN'); md.object=cf; md.operation='DIFFERENCE'; md.solver='EXACT'
for o in (scl,ret):
    o.parent=piv; o.matrix_parent_inverse=piv.matrix_world.inverted()
# vitreous faint glow
vit=sphere(0.93); vit.data.materials.append(M('vit',(0.6,0.75,1.0,1),0.1,alpha=0.06)); cutaway(vit,0.0)
vit.parent=piv; vit.matrix_parent_inverse=piv.matrix_world.inverted()
# cornea bulge (glass)
cor=sphere(0.6,loc=(-0.52,0,0)); cor.modifiers.new('sol','SOLIDIFY').thickness=0.03
bpy.ops.mesh.primitive_cube_add(size=4,location=(-0.88+2,0,0)); cc=bpy.context.object; cc.hide_render=True; cc.hide_viewport=True
md=cor.modifiers.new('c','BOOLEAN'); md.object=cc; md.operation='DIFFERENCE'; md.solver='EXACT'
cor.data.materials.append(M('cornea',(0.85,0.95,1.0,1),0.02,trans=1.0,ior=1.2)); cutaway(cor)
# iris ring
bpy.ops.mesh.primitive_torus_add(major_radius=0.5,minor_radius=0.05,location=(-0.83,0,0),rotation=(0,math.radians(90),0)); iris=bpy.context.object; smooth(iris)
iris.scale=(1,1,0.6); iris.data.materials.append(M('iris',(0.12,0.35,0.85,1),0.4)); cutaway(iris)
# crystalline lens
lens=sphere(0.33,loc=(-0.68,0,0)); lens.scale=(0.42,1,1)
lens.data.materials.append(M('lens',(0.95,0.97,1.0,1),0.02,trans=1.0,ior=1.4)); cutaway(lens)

# light rays: emissive tubes converging at F
F=Vector((0.93,0,0)); src_x=-3.4
gold=M('ray',(1,0.85,0.5,1),0.5,emit=(1.0,0.82,0.45,1),estr=5)
def tube(a,b,r=0.008,name='ray'):
    d=b-a; L=d.length
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=L,location=(a+b)/2,vertices=16)
    o=bpy.context.object; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d)
    o.data.materials.append(gold); o.name=name; return o
afters=[]
for h in (-0.42,-0.21,0.21,0.42):
    A=Vector((src_x,0,h)); B=Vector((-0.7,0,h*0.92))
    tube(A,B); tube(B,F)
    # beyond-focus segment (diverging), grows as eye elongates
    dirv=(F-B).normalized(); E=F+dirv*0.4
    bpy.ops.object.empty_add(location=F); pe=bpy.context.object
    t=tube(F,E); t.parent=pe; t.matrix_parent_inverse=pe.matrix_world.inverted()
    afters.append(pe)
# focus glow
fg=sphere(0.035,loc=F,seg=32,ring=16); fg.data.materials.append(M('fg',(1,1,1,1),0.2,emit=(1,0.9,0.6,1),estr=40))

# lights
bpy.ops.object.light_add(type='AREA',location=(0.5,-4,3)); L=bpy.context.object; L.data.energy=900; L.data.size=4; L.rotation_euler=(math.radians(50),0,0)
bpy.ops.object.light_add(type='AREA',location=(3,2,1)); L2=bpy.context.object; L2.data.energy=400; L2.data.size=2; L2.data.color=(0.4,0.6,1.0)
L2.rotation_euler=(math.radians(80),0,math.radians(120))
bpy.ops.object.light_add(type='POINT',location=(-1.5,-2,-1.5)); bpy.context.object.data.energy=120; bpy.context.object.data.color=(1,0.8,0.6)

# camera
bpy.ops.object.camera_add(); cam=bpy.context.object; s.camera=cam; cam.data.lens=58
bpy.ops.object.empty_add(location=(0.22,0,0)); tgt=bpy.context.object
tc=cam.constraints.new('TRACK_TO'); tc.target=tgt; tc.track_axis='TRACK_NEGATIVE_Z'; tc.up_axis='UP_Y'
def campos(f,ang,dist,z):
    cam.location=(0.22+dist*math.sin(math.radians(ang)), -dist*math.cos(math.radians(ang)), z); cam.keyframe_insert('location',frame=f)
campos(1,-28,9.0,1.8); campos(150,8,8.6,0.6)

# elongation: frames 40-120
s.frame_start=F0; s.frame_end=F1
def key(o,attr,f,val):
    setattr(o,attr,val); o.keyframe_insert(attr,frame=f)
piv.scale=(1,1,1); piv.keyframe_insert('scale',frame=40)
piv.scale=(1.2,1.03,1.03); piv.keyframe_insert('scale',frame=120)
for pe in afters:
    pe.scale=(0.001,0.001,0.001); pe.keyframe_insert('scale',frame=40)
    pe.scale=(1,1,1); pe.keyframe_insert('scale',frame=120)
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation='BEZIER'; kp.easing='AUTO'
s.render.filepath=OUT
s.render.image_settings.file_format='PNG'
if os.environ.get('STILL'):
    s.frame_set(int(os.environ['STILL'])); s.render.filepath=OUT+os.environ['STILL']+'.png'; bpy.ops.render.render(write_still=True)
else:
    bpy.ops.render.render(animation=True)
