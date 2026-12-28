import bpy
import OpenImageIO as oiio
s = bpy.context.scene
s.render.engine = "BLENDER_EEVEE"
s.render.resolution_x, s.render.resolution_y = 320, 180
v = s.view_layers[0]
print("PASS", [p.identifier for p in v.bl_rna.properties if "pass" in p.identifier and ("z" in p.identifier or "depth" in p.identifier or "mist" in p.identifier)])
for p in ("use_pass_z", "use_pass_depth", "use_pass_mist"):
    if hasattr(v, p):
        setattr(v, p, True)
i = s.render.image_settings
i.media_type = "MULTI_LAYER_IMAGE"
i.file_format, i.color_depth = "OPEN_EXR_MULTILAYER", "32"
s.render.filepath = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/uji/coba_dalam2.exr"
bpy.ops.render.render(write_still=True)
f = oiio.ImageInput.open(s.render.filepath)
while True:
    print("SALURAN", f.current_subimage(), f.spec().channelnames)
    if not f.seek_subimage(f.current_subimage() + 1, 0):
        break
