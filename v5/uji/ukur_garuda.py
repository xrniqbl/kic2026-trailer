import bpy, numpy as np
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath="C:/Users/Iqbal/Documents/kic2026-trailer/v5/hasil/v5l/Garuda-v5l.blend", use_scripts=False)
s = bpy.context.scene; h = bpy.data.objects["Hero_Bird"]; g = bpy.data.objects["Garuda"]
def titik():
    e = g.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh()
    P = np.empty(len(m.vertices)*3, "f4"); m.vertices.foreach_get("co", P); e.to_mesh_clear()
    M = np.array(h.matrix_world.inverted() @ g.matrix_world); return (P.reshape(-1,3) @ M[:3,:3].T) + M[:3,3]
for f in range(1, 241, 12):
    s.frame_set(f); P = titik()
    print("U", f, "bentang", round(float(np.ptp(P[:,0])),2), "panjang", round(float(np.ptp(P[:,1])),2), "bawah", round(float(P[:,2].min()),2), "atas", round(float(P[:,2].max()),2))
rig = bpy.data.objects["Garuda_Rig"]
for b in ("p9Ru","p10Ru","p9Lu","p10Lu","kakiR","kepala"):
    q = rig.pose.bones[b]; print("TULANG", b, [round(x,2) for x in rig.data.bones[b].head_local], [round(x,2) for x in rig.data.bones[b].tail_local])
print("ATRIBUT", [(a.name, a.domain, a.data_type) for a in g.data.attributes], len(g.vertex_groups))
t = bpy.data.materials["Bulu"].node_tree
for l in t.links: print("L", l.from_node.name, l.from_socket.name, "->", l.to_node.name, l.to_socket.name)
for n in t.nodes:
    if n.type == "ATTRIBUTE": print("ATTR", n.attribute_name)
    if n.type == "VALTORGB": print("RAMP", [(round(e.position,2), [round(c,3) for c in e.color]) for e in n.color_ramp.elements])
n = bpy.data.materials; import collections
mi = np.empty(len(g.data.polygons),"i4"); g.data.polygons.foreach_get("material_index", mi); print("BAGIAN", {g.data.materials[k].name: v for k, v in collections.Counter(mi.tolist()).items()})
