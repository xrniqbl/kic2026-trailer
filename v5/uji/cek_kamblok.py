"""Jalankan lukis_blok.py dengan render diganti laporan: apakah kamera di dalam benda, dan apa yang ada di tengah gambar."""
import os, sys
import bpy
from mathutils import Vector as V
S = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/"
t = open(S + "lukis_blok.py", encoding="utf8").read()
t = t.replace('if not os.path.isdir("/content"):\n    raise SystemExit("Hanya untuk runtime Google Colab")\n', "").replace('print("GPU", LD.gpu(), flush=True)', "").replace("    bpy.ops.render.render(write_still=True)", "    lapor(n, s)")
assert "ops.render" not in t
def lapor(n, s):
    s.objects["Kabut kota"].hide_viewport = True
    dg = bpy.context.evaluated_depsgraph_get()
    m = s.camera.matrix_world; e = m.translation.copy(); q = m.to_quaternion(); out = []
    L = 18 / s.camera.data.lens
    for y in (.45, 0, -.45):
        for x in (-.8, -.4, 0, .4, .8):
            ok, p, _, _, o, _ = s.ray_cast(dg, e, q @ V((x * L, y * L, -1)).normalized())
            out.append(f"{o.name[:22]}@{(p - e).length:.0f}" if ok else "langit")
    print("KAM", n, tuple(round(v) for v in e), out)
sys.argv = ["x", "--", os.environ["TEMP"].replace("\\", "/") + "/kamblok", "8"]
exec(compile(t, S + "lukis_blok.py", "exec"), {"__file__": S + "lukis_blok.py", "__name__": "__main__", "lapor": lapor})
