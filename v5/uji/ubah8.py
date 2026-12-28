def edit(p, pairs):
    s = open(p, encoding="utf8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (p, s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "w", encoding="utf8").write(s)
p = "v5/scripts/kertas.py"
s = open(p, encoding="utf8").read()
i = s.index('    if os.environ.get("MESIN") == "cycles":'); j = s.index("    s.view_settings.view_transform", i)
s = s[:i] + "    gpu(s, samples)\n" + s[j:]
s = s.replace('def setup(width, samples):', '''def gpu(s, samples):
    """Pindah ke Cycles bila MESIN=cycles. Di Colab wajib memakai GPU: berhenti dengan pesan jelas kalau tidak terdeteksi."""
    if os.environ.get("MESIN") != "cycles":
        return
    s.render.engine, s.cycles.samples, s.cycles.volume_bounces = "CYCLES", samples, 1
    s.cycles.use_denoising = s.cycles.use_adaptive_sampling = True
    s.cycles.transparent_max_bounces = 24
    p = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        p.compute_device_type = t
        p.refresh_devices()
        if any(d.type == t for d in p.devices):
            for d in p.devices:
                d.use = d.type == t
            s.cycles.device = "GPU"
            print("CYCLES GPU", t, [d.name for d in p.devices if d.use], flush=True)
            return
    p.compute_device_type = "NONE"
    if os.environ.get("WAJIB_GPU"):
        raise SystemExit("GPU TIDAK TERDETEKSI")
    print("CYCLES CPU", flush=True)


def setup(width, samples):''', 1)
open(p, "w", encoding="utf8").write(s)
edit("v5/scripts/panggung.py", [
("    s.eevee.volumetric_end = 45\n", "    s.eevee.volumetric_end = 45\n    import kertas\n    kertas.gpu(s, samples)\n"),
])
