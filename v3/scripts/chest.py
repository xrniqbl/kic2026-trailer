"""Peti kayu-logam berukir dengan logo Honor of Kings timbul. Depan menghadap -Y, engsel di belakang."""
import json,math,os,sys
import bpy
from mathutils import Vector
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..","blender"))
import assets as A

def worn(name,dark,light,metal,rough,scale=7,bump=.18):
    """Logam atau kayu tua: warna, kekasaran, dan benjolan diatur derau yang sama."""
    m=bpy.data.materials.new(name); m.use_nodes=True; n,l=m.node_tree.nodes,m.node_tree.links; b=n["Principled BSDF"]
    co=n.new("ShaderNodeTexCoord"); t=n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value=scale; t.inputs["Detail"].default_value=10; t.inputs["Roughness"].default_value=.65
    l.new(co.outputs["Object"],t.inputs["Vector"]); r=n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position=.36; r.color_ramp.elements[1].position=.64
    r.color_ramp.elements[0].color=(*dark,1); r.color_ramp.elements[1].color=(*light,1); l.new(t.outputs[0],r.inputs[0]); l.new(r.outputs[0],b.inputs["Base Color"])
    q=n.new("ShaderNodeMapRange"); q.inputs["To Min"].default_value=rough+.14; q.inputs["To Max"].default_value=rough-.08; l.new(t.outputs[0],q.inputs["Value"]); l.new(q.outputs[0],b.inputs["Roughness"])
    u=n.new("ShaderNodeBump"); u.inputs["Strength"].default_value=bump; u.inputs["Distance"].default_value=.01; l.new(t.outputs[0],u.inputs["Height"]); l.new(u.outputs[0],b.inputs["Normal"]); b.inputs["Metallic"].default_value=metal
    return m

def relief(contours,size,depth,bevel,material,name,parent,loc,rot):
    cu=bpy.data.curves.new(name,"CURVE"); cu.dimensions,cu.fill_mode="2D","BOTH"; cu.extrude,cu.bevel_depth,cu.bevel_resolution,cu.offset=depth,bevel,3,-bevel
    for c in contours:
        s=cu.splines.new("POLY"); s.points.add(len(c)-1); s.use_cyclic_u=True
        for p,(x,y) in zip(s.points,c): p.co=(x*size,y*size,0,1)
    cu.materials.append(material); o=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(o); o.parent=parent; o.location=loc; o.rotation_euler=rot
    return o

def disc(r,n=96): return [[r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n)] for i in range(n)]

def build(root_dir,w=1.0,d=.66,h=.44):
    root=bpy.data.objects.new("chest",None); lid=bpy.data.objects.new("chest_lid",None)
    for o in (root,lid): bpy.context.collection.objects.link(o)
    lid.parent=root; lid.location=(0,d/2,h)
    navy=worn("c_lacquer",(.004,.007,.030),(.014,.026,.095),.25,.30,9,.10); gold=worn("c_gold",(.34,.17,.035),(.92,.60,.20),1,.27,14,.10); dark=worn("c_iron",(.012,.011,.012),(.05,.045,.045),1,.45,20,.2)
    core=A.mat("c_core",(0,0,0),0,1,(.50,.36,1),0); inner=worn("c_inner",(.02,.008,.04),(.06,.02,.10),0,.7); t=.035
    A.cube("c_floor",(w,d,t),(0,0,t/2),navy,.004,root)
    for s in (-1,1):
        A.cube("c_wall",(w,t,h),(0,s*(d-t)/2,h/2),navy,.004,root); A.cube("c_wall",(t,d-2*t,h),(s*(w-t)/2,0,h/2),navy,.004,root)
        A.cube("c_lin",(w-2*t,.004,h-.02),(0,s*(d/2-t-.003),h/2),inner,0,root)
        for q in (-1,1): 
            A.cube("c_post",(.085,.085,h+.006),(s*(w/2-.022),q*(d/2-.022),h/2),gold,.014,root)
            A.cube("c_foot",(.12,.12,.05),(s*(w/2-.028),q*(d/2-.028),.018),gold,.016,root)
    for z,k in ((.045,.05),(h-.022,.044)):
        for s in (-1,1): A.cube("c_band",(w+.012,.018,k),(0,s*(d/2+.004),z),gold,.006,root); A.cube("c_band",(.018,d+.012,k),(s*(w/2+.004),0,z),gold,.006,root)
    glow=A.cube("c_glow",(w-2*t-.01,d-2*t-.01,.008),(0,0,h*.42),core,0,root)
    # panel berbingkai di kiri kanan medali
    for s in (-1,1):
        x=s*w*.335
        for dx,dz,a,b in ((0,.105,.165,.011),(0,-.105,.165,.011),(.077,0,.011,.21),(-.077,0,.011,.21)): A.cube("c_frame",(a,.012,b),(x+dx,-d/2-.004,h/2+dz),gold,.004,root)
        g=A.cube("c_stud",(.044,.016,.044),(x,-d/2-.005,h/2),gold,.008,root); g.rotation_euler.y=math.pi/4
    # tutup melengkung
    seg,rise=40,.215; v=[]
    pr=[(-d/2-math.cos(math.pi*i/seg)*d/2,.018+math.sin(math.pi*i/seg)*rise) for i in range(seg+1)]
    for x in (-w/2,w/2): v+=[(x,y,z) for y,z in pr]
    n=seg+1; f=[(i,i+1,n+i+1,n+i) for i in range(seg)]+[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    top=A.mesh("c_top",v,f,navy); top.parent=lid
    for p in top.data.polygons[-2:]: p.use_smooth=False
    under=A.cube("c_under",(w-.05,d-.05,.006),(0,-d/2,.012),inner,0,lid)
    for x,k in ((-w/2+.03,.075),(-w*.215,.05),(w*.215,.05),(w/2-.03,.075)):
        vv=[]; m=0
        for dx,g in ((-k/2,0),(-k/2,.02),(k/2,.02),(k/2,0)): vv+=[(x+dx,-d/2-math.cos(math.pi*i/seg)*(d/2+.002+g),.018+math.sin(math.pi*i/seg)*(rise+.002+g)) for i in range(n)]
        ff=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(3) for i in range(seg)]
        rib=A.mesh("c_rib",vv,ff,gold,False); rib.parent=lid; b=rib.modifiers.new("b","BEVEL"); b.width,b.segments=.006,3; b.limit_method="ANGLE"
        for i in range(3,seg-2,5):
            a=math.pi*i/seg; bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.0105); o=bpy.context.object; o.data.materials.append(dark); o.data.polygons.foreach_set("use_smooth",[True]*len(o.data.polygons)); o.parent=lid; o.location=(x,-d/2-math.cos(a)*(d/2+.022),.018+math.sin(a)*(rise+.022))
    A.cube("c_rim",(w+.022,.02,.04),(0,-d-.004,.02),gold,.006,lid); A.cube("c_rim",(w+.022,.02,.04),(0,.004,.02),gold,.006,lid)
    for s in (-1,1): A.cube("c_rim",(.02,d+.02,.04),(s*(w/2+.004),-d/2,.02),gold,.006,lid)
    # medali logo di badan depan
    L=json.load(open(root_dir+"/assets/logo/hok.json")); R=(math.pi/2,0,0); y=-d/2
    relief([disc(.158)],1,.010,.004,dark,"c_med",root,(0,y-.012,h/2-.012),R); relief([disc(.172),disc(.150)],1,.016,.005,gold,"c_medring",root,(0,y-.014,h/2-.012),R)
    relief(L,.245,.013,.0035,gold,"c_logo",root,(0,y-.030,h/2-.012),R)
    return root,lid,core

if __name__=="__main__":
    root_dir,out=sys.argv[-2:]; s=A.reset(); s.eevee.taa_render_samples=48
    nt=s.world.node_tree; e=nt.nodes.new("ShaderNodeTexEnvironment"); e.image=bpy.data.images.load(root_dir+"/v3/dl/polyhaven/autumn_forest_04/autumn_forest_04.hdr"); nt.links.new(e.outputs[0],nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value=.35
    A.cube("fl",(20,20,.1),(0,0,-.05),A.mat("fl",(.04,.04,.04),0,.6),0); c,lid,core=build(root_dir)
    A.light("AREA",(-1.8,-2.6,1.9),(0,0,.3),(1,.86,.66),110,1.1); A.light("AREA",(2,1.8,1.9),(0,0,.4),(.55,.7,1),140,1)
    A.camera((-.75,-2.35,.95),(0,-.05,.30),58,5.6,(0,-.33,.25)); s.render.resolution_x,s.render.resolution_y=1280,720
    for k,a in (("a",0),("b",-104)):
        lid.rotation_euler.x=math.radians(a); core.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=0 if k=="a" else 9
        s.render.filepath=f"{out}/chest_{k}.png"; bpy.ops.render.render(write_still=True)
    print("DONE")
