F = "C:/Users/Iqbal/Documents/kic2026-trailer/v5/scripts/v5l/kic_lookdev.py"
t = open(F, encoding="utf8").read()
a = '''            if j == "OPTIX":
                bpy.context.scene.cycles.denoiser = "OPTIX"
            return j, [x.name for x in d]
'''
b = '''            return j, [x.name for x in d], "denoiser " + denoiser(bpy.context.scene)
'''
assert t.count(a) == 1
t = t.replace(a, b)
a = "def gpu(jenis=(\"OPTIX\", \"CUDA\")):\n"
assert t.count(a) == 1
t = t.replace(a, '''def denoiser(s):
    """OpenImageDenoise di GPU bila mesin mendukungnya, kalau tidak di CPU. OptiX tidak dipakai: gagal dibuat di Colab."""
    u = bpy.data.scenes.new("uji denoiser")
    c = bpy.data.objects.new("uji denoiser", bpy.data.cameras.new("uji denoiser"))
    u.collection.objects.link(c)
    u.camera = c
    u.render.engine, u.cycles.device, u.cycles.samples = "CYCLES", "GPU", 1
    u.render.resolution_x = u.render.resolution_y = 64
    hasil = "CPU"
    for x in (u, s):
        x.cycles.use_denoising, x.cycles.denoiser = True, "OPENIMAGEDENOISE"
    try:
        u.cycles.denoising_use_gpu = True
        bpy.ops.render.render(scene=u.name)
        hasil = "GPU"
    except (RuntimeError, AttributeError):
        pass
    if hasattr(s.cycles, "denoising_use_gpu"):
        s.cycles.denoising_use_gpu = hasil == "GPU"
    d = c.data
    bpy.data.objects.remove(c)
    bpy.data.cameras.remove(d)
    bpy.data.scenes.remove(u)
    return "OpenImageDenoise " + hasil


''' + a)
open(F, "w", encoding="utf8", newline="\n").write(t)
print("DIUBAH")
