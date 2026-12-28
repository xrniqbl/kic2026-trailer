import bpy,sys
root=sys.argv[-1]
for n in ("fir_tree_01","island_tree_02","pine_tree_01"):
    f=f"{root}/v3/dl/polyhaven/{n}/{n}.blend"
    with bpy.data.libraries.load(f,link=True) as (a,b): b.objects=list(a.objects)
    for o in sorted([o for o in b.objects if o and o.type=="MESH"],key=lambda o:-o.dimensions.z)[:9]: print("POHON",n,o.name,len(o.data.polygons),tuple(round(x,1) for x in o.dimensions),[m.type for m in o.modifiers],[m.name for m in o.data.materials if m][:4],flush=True)
