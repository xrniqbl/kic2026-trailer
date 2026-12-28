"""Simpan scene dengan nomor baru dan folder render yang sesuai."""
import bpy, os, sys
baru = sys.argv[sys.argv.index("--") + 1]
bpy.context.scene.render.filepath = f"//../render/{os.path.splitext(os.path.basename(baru))[0]}/"
bpy.ops.wm.save_as_mainfile(filepath=baru, compress=True); print("NOMOR", baru)
