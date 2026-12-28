import bpy, sys, glob
for f in sorted(glob.glob(sys.argv[sys.argv.index("--")+1] + "/v5/dl/nyata/*/*.blend")):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(f) as (a, b): b.objects = a.objects[:]
    print("MODEL", f.replace("\\", "/").split("/")[-1], [(o.name, o.type, len(o.data.polygons) if o.type == "MESH" else 0, [round(x, 1) for x in o.dimensions]) for o in b.objects][:8])
