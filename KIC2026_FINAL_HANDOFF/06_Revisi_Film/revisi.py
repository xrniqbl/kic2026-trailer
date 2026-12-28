"""KIC • Blender 5.3 • Jalankan dari berkas asli, simpan versi baru."""
import bpy, math, sys, re
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q
from math import sin, cos, pi, radians as rad
base = Path(__file__).resolve().parent
O=bpy.data.objects
def ease(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)
def socket(n,k,v):
    n.inputs[k].default_value=v
def product(tree,sock,mult,label):
    if not sock.is_linked:
        sock.default_value*=mult
        return
    src=sock.links[0].from_socket
    n=tree.nodes.new("ShaderNodeMath")
    n.label=label
    n.location=sock.node.location+V((-225,-490))
    n.operation='MULTIPLY'
    tree.links.new(src,n.inputs[0])
    if isinstance(mult,(float,int)): socket(n,1,mult)
    else: tree.links.new(mult,n.inputs[1])
    tree.links.new(n.outputs[0],sock)
    return n
def surface(m):
    return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def textures(night):
    for m in bpy.data.materials:
        t=m.node_tree
        if not t: continue
        p=surface(m)
        if not p: continue
        if m.name.startswith('bulu garuda'):
            # Vary the gloss with the existing shaft and barb texture in feather UVs.
            bump=p.inputs['Normal'].links[0].from_node
            socket(bump,'Strength',.32)
            r=t.nodes.new('ShaderNodeMapRange')
            r.label='Kilau serat / batang'
            r.location=p.location+V((-260,310))
            t.links.new(bump.inputs['Height'].links[0].from_socket,r.inputs[0])
            socket(r,'To Min',.51)
            socket(r,'To Max',.295)
            t.links.new(r.outputs[0],p.inputs['Roughness'])
            socket(p,'Metallic',.055)
            socket(p,'Sheen Weight',.115)
            product(t,p.inputs['Emission Strength'],.57 if night else .42,'Batas pijar bulu')
            ramp=p.inputs['Base Color'].links[0].from_node.color_ramp
            ramp.elements[0].color=(.003,.006,.015,1)
            ramp.elements[1].color=(.071,.033,.015,1)
            ramp.elements.new(.68).color=(.37,.153,.035,1)
            ramp.elements[3].color=(.86,.495,.15,1)
        if m.name.startswith('paruh garuda'):
            socket(p,'Roughness',.395)
            socket(p,'Coat Weight',.105)
            product(t,p.inputs['Emission Strength'],.28,'Keratin')
        if m.name.startswith('mata garuda'):
            socket(p,'Coat Weight',.57)
            socket(p,'Coat Roughness',.042)
        if m.name.startswith(('KIC_CurtainWall','Kaca biru','Kaca hijau','Kaca grafit')):
            socket(p,'Coat Weight',.23 if night else .16)
            socket(p,'Coat Roughness',.16)
            if night: product(t,p.inputs['Emission Strength'],.78,'Jendela malam')
        if m.name.startswith('Senayan | Huruf'): socket(p,'Emission Strength',1.58)
def grade(s,night):
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_depth='16'
    s.render.resolution_x=1920
    s.render.resolution_y=1080
    s.render.resolution_percentage=100
    s.render.filepath='//frames/'+s.name[:2]+'-'
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.samples=192 if night else 128
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.012
    s.cycles.adaptive_min_samples=24
    s.cycles.transparent_max_bounces=max(24,s.cycles.transparent_max_bounces)
    s.view_settings.exposure=-.10 if night else -.22
    s.render.use_motion_blur=s.frame_end>1
    s.render.motion_blur_shutter=.285 if night else .36
    nt=s.compositing_node_group
    gl=next(n for n in nt.nodes if n.type=='GLARE')
    socket(gl,'Threshold',1.85 if night else 1.62)
    socket(gl,'Strength',.18 if night else .205)
    socket(gl,'Size',.19)
    if night:
        cb=nt.nodes['Color Balance']
        socket(nt.nodes['Lens Distortion'],'Dispersion',.00035)
        nt.nodes['Math.001'].inputs[1].default_value=.145
    else:
        cb=nt.nodes.new('CompositorNodeColorBalance')
        cb.location=gl.location+V((230,0))
        out=next(n for n in nt.nodes if n.type=='GROUP_OUTPUT')
        out.location=cb.location+V((300,0))
        nt.links.new(gl.outputs['Image'],cb.inputs['Image'])
        nt.links.new(cb.outputs['Image'],out.inputs['Image'])
    cb.label='Indigo / amber' if night else 'Senja / emas'
    for name,vals in zip(['Lift','Gamma','Gain'],
          [(.979,.995,1.015),(1.015,1.012,.983),(1.064,1.027,.966)] if night else
          [(.972,1.002,1.022),(.986,1.008,1.012),(1.065,1.008,.943)]):
        next(i for i in cb.inputs if i.name==name and i.type=='RGBA').default_value=(*vals,1)
def air():
    # Density and emission fade to zero at every side of the volume domain.
    t=bpy.data.materials['Kolosal | Awan badai'].node_tree
    p=next(n for n in t.nodes if n.type in ('PRINCIPLED_VOLUME','VOLUME_PRINCIPLED'))
    tex=t.nodes.new('ShaderNodeTexCoord')
    tex.location=(-970,-650)
    d=t.nodes.new('ShaderNodeVectorMath')
    d.operation='DISTANCE'
    d.location=(-730,-655)
    t.links.new(tex.outputs['Generated'],d.inputs[0])
    socket(d,1,(.5,.5,.5))
    fade=t.nodes.new('ShaderNodeMapRange')
    fade.location=(-500,-640)
    fade.interpolation_type='SMOOTHERSTEP'
    t.links.new(d.outputs['Value'],fade.inputs[0])
    for k,z in [('From Min',.28),('From Max',.498),('To Min',1.),('To Max',0.)]: socket(fade,k,z)
    n=product(t,p.inputs['Density'],fade.outputs[0],'Batas lembut awan')
    t.links.new(n.outputs[0],p.inputs['Emission Strength'])
    e=product(t,p.inputs['Emission Strength'],.255,'Cahaya awan')
    e.location.y-=205
    for name,fac in [('KIC_Hero_Golden_Rim',.82),('KIC_Hero_Soft_Key',.54),('KIC_Hero_Stadium_Bounce',.52),('KIC_Stadium_Right_Fill',1.23),('Tepi hangat Senayan',.86)]:
        O[name].data.energy*=fac
    O['Pita emas'].hide_render=True
    O['Pita emas'].hide_viewport=True
    t=bpy.data.materials['Kolosal | Bara'].node_tree
    product(t,next(n for n in t.nodes if n.type=='EMISSION').inputs['Strength'],.68,'Bara halus')

def architecture(s):
    # Build actual projecting fins and cornices from the existing plan edges.
    col=bpy.data.collections.new('Film | Arsitektur')
    s.collection.children.link(col)
    mats=[]
    for name,rgb,emit in [('Titanium',(.16,.18,.22),0),('Tembaga',(.24,.13,.065),0),('Sisipan amber',(1,.46,.145),1.65),('Lampu biru',(.31,.62,1),.95),('Perak',(.33,.38,.42),0)]:
        m=bpy.data.materials.new('Film | '+name)
        m.use_nodes=True
        p=surface(m)
        socket(p,'Base Color',(*rgb,1))
        socket(p,'Metallic',.63)
        socket(p,'Roughness',.31)
        socket(p,'Emission Color',(*rgb,1))
        socket(p,'Emission Strength',emit)
        mats.append(m)
    verts,faces,indices=[],[],[]
    def beam(a,b,w,h,idx):
        u=(b-a).normalized()
        x=V((-u.y,u.x,0)).normalized() if abs(u.z)<.98 else V((1,0,0))
        y=u.cross(x)
        start=len(verts)
        for end in (a,b):
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                verts.append(end+x*(w*.5*i)+y*(h*.5*j))
        for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            faces.append(tuple(start+k for k in f))
            indices.append(idx)
    def finish(name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        for m in mats: mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',indices)
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        col.objects.link(ob)
        print('Detail',name,len(verts)//8)
        verts.clear()
        faces.clear()
        indices.clear()
    towers=list(bpy.data.collections['SCBD_Buildings'].objects)
    fl=max(.72,min(2.2,sorted(o.dimensions.z for o in towers)[int(len(towers)*.9)]/68))
    count=0
    for i,o in enumerate(towers):
        pos=o.matrix_world.translation
        dist=min((pos.xy-V((x,y))).length for x,y in [(0,0),(75,55),(150,120)])
        if dist>215 or o.dimensions.z<19: continue
        count+=1
        floor=fl*next((f for k,f in [('WarmBronze',1.05),('DarkCharcoal',.96),('SteelFins',1.02)] if k in o.active_material.name),1)
        zmax=max((o.matrix_world@v.co).z for v in o.data.vertices)
        metal=1 if i%5==1 else 0
        glow=2 if i%3 else 3
        for face in o.data.polygons:
            if face.normal.z<.9:continue
            ps=[o.matrix_world@o.data.vertices[j].co for j in face.vertices]
            if abs(ps[0].z-zmax)>.05:continue
            for a,b in zip(ps,ps[1:]+ps[:1]):
                L=(a-b).length
                if L<.5:continue
                n=(b-a).normalized().cross(V((0,0,1)))
                def line(z,w,h,idx,ext=.04):
                    off=n*ext+V((0,0,z-zmax))
                    beam(a+off,b+off,w,h,idx)
                line(zmax-.25,.22,.34,metal)
                if i%4!=0:line(zmax-.49,.12,.068,glow,.086)
                for j in range(6+i%5,int((zmax-1)/floor),7+i%6):
                    line(j*floor,.20,.18,metal)
                    if i%4==0: line(j*floor-.14,.14,.054,glow,.077)
                if L<1.4:continue
                for k in range(max(1,round(L/(2.35 if i%3==1 else 4.7)))):
                    pt=a.lerp(b,k/max(1,round(L/(2.35 if i%3==1 else 4.7))))+n*.055
                    beam(pt-V((0,0,zmax-1)),pt,.155,.155,metal if k else 4)
                    if k==0 and i%7==1:
                        tip=pt+n*.085
                        beam(tip-V((0,0,zmax*.44)),tip,.068,.068,glow)
    print('Menara',count)
    finish('SCBD | Sirip, sabuk dan lis cahaya')
    # Stadium: follow perimeter contour along the actual eaves, including rounded corners.
    o=O['Senayan talang']
    points=[o.matrix_world@v.co for v in o.data.vertices]
    z=min(p.z for p in points)
    pts=sorted(set((round(p.x,4),round(p.y,4)) for p in points))
    def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def hull(seq):
        stack=[]
        for p in seq:
            while len(stack)>1 and turn(stack[-2],stack[-1],p)<=0:stack.pop()
            stack.append(p)
        return stack[:-1]
    contour=[V((*p,z)) for p in hull(pts)+hull(pts[::-1])]
    for a,b in zip(contour,contour[1:]+contour[:1]):
        n=(b-a).normalized().cross(V((0,0,1)))
        for h,ext,w,d,mat in [(.14,.05,.105,.071,4),(.045,.082,.084,.034,2),(-3.84,.04,.10,.079,1),(-3.91,.05,.082,.028,2)]:
            off=n*ext+V((0,0,h))
            beam(a+off,b+off,w,d,mat)
    finish('Senayan | Bingkai anodisasi dan lampu lis')

def smooth(seq,i,w):
    value=seq[i]*0
    for j in range(-w,w+1):
        value+=seq[min(max(i+j,0),len(seq)-1)]*(w+1-abs(j))
    return value/((w+1)**2)
def animate(s,night):
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    # Secondary lift is driven by measured shoulder elevation, delayed by two frames.
    F=range(1,s.frame_end+1)
    up=[]
    for f in F:
        s.frame_set(f)
        up.append((rig.pose.bones['atasR'].rotation_quaternion @ V((1,0,0))).z)
    for i,f in enumerate(F):
        fac=(1-ease(372,410,f)) if night else (1-ease(179,212,f))
        phase=smooth(up,max(0,i-2),1)-smooth(up,i,12)
        bank=sin(f*.076)*.018 + .048*sin(f*.039)
        if night:
            rig.delta_rotation_euler=(fac*phase*.028,fac*bank,fac*.014*sin(f*.051))
            rig.delta_location=(0,0,-fac*.155*phase)
            rig.keyframe_insert('delta_rotation_euler',frame=f,group='Film | Koreksi belok')
        else:
            rig.delta_location=(0,0,-fac*.099*phase)
        rig.keyframe_insert('delta_location',frame=f,group='Film | Angkat')
    # Retain the original head and wing motion. Delay the distal primary fan
    # fractionally on recovery, fading out before touchdown.
    act=rig.animation_data
    curves=act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves
    for c in curves:
        m=re.search(r'\["([ps])(\d+)([RL])u"\].(rotation_quaternion|location)',c.data_path)
        if not m: continue
        lag=(.32 if m[1]=='p' else .12)+int(m[2])*.014+(.055 if m[3]=='L' else 0)
        for k in c.keyframe_points:
            f=k.co.x
            k.co.x+=lag*ease(1,14,f)*(1-ease(s.frame_end-145,s.frame_end-98,f))
        c.update()
    bpy.context.view_layer.update()
    # Rebuild camera orientations as continuous quaternions. Smooth positions
    # within each take only, extending handles across the cuts for the shutter.
    shots=[('Shot Awan',1,82,27.0,1.45),('Shot Kota',83,346,26.2,1.6),('Shot Stadion',347,503,29.4,2.45)] if night else [('Kamera rig',1,324,36.,2.8)]
    for name,start,end,lens,ap in shots:
        cam=O[name]
        fr=range(max(1,start-3),min(s.frame_end,end+3)+1)
        path=[]; targets=[]; heads=[]; rolls=[]
        for f in fr:
            s.frame_set(f)
            center=rig.matrix_world.translation
            head=rig.matrix_world@rig.pose.bones['kepala'].head
            heads.append(head)
            pos=cam.matrix_world.translation
            right=cam.matrix_world.to_quaternion()@V((1,0,0))
            aim=center.lerp(head,.235)
            roll=0.
            if name=='Shot Kota':
                roll=rad(1.55)*sin((f-88)*.031)
                aim+=right*(.7*ease(218,261,f))
                pos.z+=1.15*ease(218,267,f)
            elif name=='Shot Awan':
                roll=rad(-2.5)*sin(pi*f/82)
                aim.z-=.48
            elif name=='Shot Stadion':
                t=ease(350,449,f)
                pos+=V((-5.85*t,-.9*t,2.36*t))
                aim.z-=.55+1.09*t
                aim.x-=.87*t
            else:
                t=(f-1)/323
                pos=center+V((2.3*sin(t*5.35-1),-14.6+1.6*t,1.25-.96*t))
                aim=center.lerp(head,.135)+V((0,0,.14))
                roll=rad(1.45)*sin(7*t)*(1-ease(.45,.74,t))
            path.append(pos.copy())
            targets.append(aim.copy())
            rolls.append(roll)
        cam.animation_data_clear()
        cam.constraints.clear()
        cam.rotation_mode='QUATERNION'
        cam.data.lens=lens
        dof=cam.data.dof
        dof.use_dof=True
        dof.focus_object=None
        dof.aperture_fstop=ap
        dof.aperture_blades=9
        last=None
        for i,f in enumerate(fr):
            p=smooth(path,i,3 if night else 6)
            target=smooth(targets,i,2 if night else 3)
            q=(target-p).to_track_quat('-Z','Y')@Q((0,0,1),rolls[i])
            if last and last.dot(q)<0:q.negate()
            last=q.copy()
            cam.location=p
            cam.rotation_quaternion=q
            cam.keyframe_insert('location',frame=f)
            cam.keyframe_insert('rotation_quaternion',frame=f)
            dof.focus_distance=(smooth(heads,i,1)-p).dot(q@V((0,0,-1)))
            cam.data.keyframe_insert('dof.focus_distance',frame=f)
    s.frame_set(440 if night else 237)
def save(name):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(base/(name+'.blend')),compress=True)

def framing(night):
    if not night:
        O['Kamera rig'].data.lens=32.5
        return
    # Single sustained lens change as we leave the orbit. No per-beat zoom.
    awan=O['Shot Awan'].data
    awan.lens=25.6
    awan.shift_y=.094
    for name,keys in [
        ('Shot Kota',[(80,21.5,.027),(195,21.5,.027),(289,26.2,.060),(349,26.2,.043)]),
        ('Shot Stadion',[(344,29.4,0.),(368,29.4,.008),(405,29.4,.104),(439,29.4,0.),(503,29.4,0.)])]:
        cam=O[name].data
        for f,mm,y in keys:
            cam.lens=mm
            cam.shift_y=y
            cam.keyframe_insert('lens',frame=f)
            cam.keyframe_insert('shift_y',frame=f)
    bpy.context.scene.frame_set(440)
def blue():
    s=bpy.context.scene
    grade(s,True)
    textures(True)
    air()
    architecture(s)
    animate(s,True)
    framing(True)
    save('Garuda-Senayan-Film')

def micro():
    for m in bpy.data.materials:
        beak=m.name.startswith('paruh garuda')
        if not (beak or m.name.startswith('kulit garuda')): continue
        t=m.node_tree
        p=surface(m)
        bump=p.inputs['Normal'].links[0].from_node
        noise=bump.inputs['Height'].links[0].from_node
        socket(noise,'Scale',390 if beak else 305)
        socket(noise,'Detail',4.8)
        socket(bump,'Strength',.42 if beak else .54)
        socket(bump,'Distance',.00145 if beak else .0024)
        # Two scales of mottling anchored to rest coordinates.
        cloud=t.nodes.new('ShaderNodeTexNoise')
        cloud.location=p.location+V((-1200,720))
        t.links.new(noise.inputs['Vector'].links[0].from_socket,cloud.inputs['Vector'])
        socket(cloud,'Scale',64 if beak else 92)
        socket(cloud,'Detail',5)
        socket(cloud,'Roughness',.68)
        for j,source in enumerate([cloud,noise]):
            var=t.nodes.new('ShaderNodeMapRange')
            var.location=p.location+V((-910+420*j,660))
            t.links.new(source.outputs[0],var.inputs[0])
            for k,val in [('From Min',.26),('From Max',.75),('To Min',(.47 if beak else .32) if j==0 else .64),('To Max',1.12)]:
                socket(var,k,val)
            mix=t.nodes.new('ShaderNodeMix')
            mix.data_type='RGBA'
            mix.blend_type='MULTIPLY'
            mix.location=var.location+V((195,0))
            socket(mix,0,1.)
            t.links.new(p.inputs['Base Color'].links[0].from_socket,mix.inputs[6])
            t.links.new(var.outputs[0],mix.inputs[7])
            t.links.new(mix.outputs[2],p.inputs['Base Color'])
def dusk():
    textures(False)
    micro()
    for s in bpy.data.scenes:
        bpy.context.window.scene=s
        grade(s,False)
        if s.name.startswith('06'):continue
        for o in s.objects:
            if o.type!='LIGHT':continue
            if o.name.startswith('Sorot Monas'):
                o.data.energy*=1.62
            elif o.name.startswith('Sorot'):
                idx=int(o.name.split('.')[-1])%5 if '.' in o.name else 0
                o.data.energy*=(.54,1.19,.91,.49,.74)[idx]
                if idx==1:o.data.color=(1.,.57,.225)
                if idx==0:o.data.color=(.63,.79,1.)
            elif o.name.startswith('Isi kota'):
                o.data.energy*=.85
            elif o.name.startswith('Senja'):
                o.data.energy*=1.14
        if s.name.startswith('01'):
            s.camera.data.dof.aperture_fstop=1.82
            s.camera.data.shift_x=.026
            s.camera.data.lens=43.3
        if s.name.startswith('03'):
            s.camera.data.dof.aperture_fstop=4.4
            s.camera.data.lens=99
            s.camera.data.shift_x=-.044
        if s.name.startswith('05'):animate(s,False)
    bpy.context.window.scene=bpy.data.scenes[0]
    framing(False)
    save('Garuda-Jakarta-Film')

if len(bpy.data.scenes)==1: blue()
else: dusk()

