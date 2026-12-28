"""Rakit scene v5l tanpa merender (modul Blender 4.5), simpan, dan laporkan isinya."""
import runpy, sys, bpy
R = "C:/Users/Iqbal/Documents/kic2026-trailer/v5"
bpy.ops.wm.open_mainfile(filepath=R + "/riset/v5k/Garuda.blend", use_scripts=False)
sys.argv = ["x", "--", R + "/hasil/v5l/Garuda-v5l.blend"]
runpy.run_path(R + "/scripts/v5l/rakit.py", run_name="__main__")
