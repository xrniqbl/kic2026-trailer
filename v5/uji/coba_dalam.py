"""Coba: apakah Blender bisa menulis kedalaman gambar (untuk awan yang digabung sesudahnya), dan modul apa yang tersedia."""
import bpy, os
for m in ("OpenImageIO", "numpy"):
    try:
        print("MODUL", m, __import__(m).__version__)
    except Exception as e:
        print("MODUL", m, "TIDAK ADA", e)
s = bpy.context.scene
s.render.engine = "BLENDER_EEVEE"
s.render.resolution_x, s.render.resolution_y = 320, 180
s.view_layers[0].use_pass_z = True
i = s.render.image_settings
print("MEDIA", [x.identifier for x in i.bl_rna.properties["media_type"].enum_items] if "media_type" in i.bl_rna.properties else "tanpa media_type")
if "media_type" in i.bl_rna.properties:
    i.media_type = "MULTI_LAYER_IMAGE"
i.file_format, i.color_depth = "OPEN_EXR_MULTILAYER", "16"
s.render.filepath = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/coba_dalam.exr"
bpy.ops.render.render(write_still=True)
import OpenImageIO as oiio
f = oiio.ImageInput.open(s.render.filepath)
print("SALURAN", f.spec().channelnames, os.path.getsize(s.render.filepath))
