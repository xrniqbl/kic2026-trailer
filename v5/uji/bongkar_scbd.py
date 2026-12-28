import sys, runpy
sys.argv=["x"]
exec(open("v5/uji/cek_scbd.py",encoding="utf8").read().split("dg = bpy.context")[0])
g = bpy.data.node_groups["KIC | Detail atap"]
o = L[2]
def ukur(nama, soket):
    out = next(n for n in g.nodes if n.type == "GROUP_OUTPUT"); lama = out.inputs[0].links[0].from_socket
    g.links.new(soket, out.inputs[0]); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg)
    gs = e.evaluated_geometry() if hasattr(e, "evaluated_geometry") else None
    print("UJI", nama, "mesh", len(gs.mesh.vertices) if gs and gs.mesh else 0, "titik", len(gs.pointcloud.points) if gs and gs.pointcloud else 0, "instans", len(gs.instances_pointcloud().points) if gs and gs.instances_pointcloud() else 0)
    g.links.new(lama, out.inputs[0])
for n in list(g.nodes):
    for q in n.outputs:
        if q.type == "GEOMETRY" and q.enabled and n.type not in ("GROUP_INPUT",): ukur(n.bl_idname[13:] + "." + q.name, q)
print("ASET", [(c.name, [x.name for x in c.objects]) for c in bpy.data.collections if c.name.startswith("KIC")])
