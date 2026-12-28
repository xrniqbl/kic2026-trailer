"""Di mesin Colab: hentikan render lama, lalu bandingkan beberapa pengaturan pada frame yang sama."""
import glob, os, subprocess, time
subprocess.run("pkill -KILL -x blender", shell=True); time.sleep(2)
W = "/content/kirim"
print(subprocess.run("ls /usr/share/glvnd/egl_vendor.d /etc/glvnd/egl_vendor.d 2>&1; ldconfig -p | grep -iE 'EGL_nvidia|GLX_nvidia|nvoptix|nvidia-glcore' ; ls /usr/lib64-nvidia 2>/dev/null | grep -iE 'egl|glx|optix|vulkan' | head -20", shell=True, capture_output=True, text=True).stdout, flush=True)
os.makedirs("/content/cepat", exist_ok=True)
open("/content/setel.py", "w").write('''
import bpy, os
from bpy.app.handlers import persistent
@persistent
def pre(s, *a):
    c = s.cycles
    c.samples = int(os.environ["SMP"]); c.adaptive_threshold = float(os.environ["AMB"])
    c.denoiser = "OPTIX"; c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 4, 2, 2, 2, 0
bpy.app.handlers.render_pre.append(pre)
''')
def run(tag, name, f, env, engine):
    blend = "" if name == "panggung" else W + "/tokoh.blend"
    out = f"/content/cepat/{tag}_{name}"
    pre = "--python /content/setel.py" if engine == "cycles" else ""
    t = time.time()
    o = subprocess.run(f"timeout 400 /content/blender/blender -b {blend} {pre} --python {W}/v5/scripts/{name}.py -- {W} {out} 1920 {env.get('SMP', '32')} 1 {f} {f + 3}",
                       shell=True, capture_output=True, text=True, env={**os.environ, **env, **({"MESIN": "cycles", "WAJIB_GPU": "1"} if engine == "cycles" else {})})
    fs = sorted(glob.glob(out + "/*.jpg")); m = [os.path.getmtime(x) for x in fs]
    err = [l[:160] for l in (o.stdout + o.stderr).splitlines() if any(k in l for k in ("Error", "Traceback", "EGL", "Unable", "GPU TIDAK")) and "Deprecat" not in l][:4]
    print("==", tag, name, len(fs), "frame |", round((m[-1] - m[0]) / max(1, len(m) - 1), 1) if len(m) > 1 else "-", "dtk/frame | total", round(time.time() - t), err, flush=True)
run("eevee", "tangkap", 90, {"SMP": "32"}, "eevee")
for n, f in (("tangkap", 90), ("intro", 40), ("panggung", 20)):
    run("c32", n, f, {"SMP": "32", "AMB": "0.05"}, "cycles")
subprocess.run("cd /content && rm -f cepat.zip && zip -q -r cepat.zip cepat uji", shell=True)
print("CEPAT SELESAI", flush=True)
