"""Render satu frame dari file .blend yang sudah disimpan, untuk dibandingkan dengan gambar film. Berkas tidak diubah."""
import bpy, sys
out, f = sys.argv[sys.argv.index("--") + 1:][:2]
s = bpy.context.scene; s.render.resolution_percentage = 50; s.eevee.taa_render_samples = 12
s.render.image_settings.file_format = "JPEG"; s.frame_set(int(f)); s.render.filepath = out; bpy.ops.render.render(write_still=True)
hil = [i.filepath for i in bpy.data.images if i.source == "FILE" and not i.packed_file and i.filepath and not i.has_data and not i.size[0]]
print("UJI", s.frame_start, s.frame_end, "gambar hilang", hil[:4])
