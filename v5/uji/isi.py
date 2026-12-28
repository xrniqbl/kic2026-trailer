import bpy
for n in ("pine_tree_01","fir_tree_01"):
    with bpy.data.libraries.load(f"C:/Users/Iqbal/Documents/kic2026-trailer/v3/dl/polyhaven/{n}/{n}.blend") as (a,b): print("ISI",n,a.objects)
