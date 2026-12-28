import bpy,glob,os,sys
root=sys.argv[-1]
for f in sorted(glob.glob(root+"/v3/dl/polyhaven/*/*.blend")):
    n=os.path.basename(f)[:-6]
    if n in ("forrest_ground_01","castle_wall_slates","concrete_moss"): continue
    with bpy.data.libraries.load(f,link=True) as (a,b): b.objects=list(a.objects); cols=list(a.collections)
    O=[o for o in b.objects if o]; print("ASET",n,"koleksi",cols[:6],"|",[(o.name,o.type,len(o.data.polygons) if o.type=="MESH" else 0,tuple(round(x,1) for x in o.dimensions)) for o in O][:9],"total",len(O),flush=True)
