"""Di mesin Colab: daftarkan driver NVIDIA untuk EGL/Vulkan, lalu ukur EEVEE dan Cycles ringan pada frame yang sama."""
import glob, json, os, subprocess, time
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True)
sh("pkill -KILL -x blender"); time.sleep(1)
os.makedirs("/usr/share/vulkan/icd.d", exist_ok=True)
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libEGL_nvidia.so.0"}}, open("/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "w"))
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libGLX_nvidia.so.0", "api_version": "1.3.289"}}, open("/usr/share/vulkan/icd.d/nvidia_icd.json", "w"))
sh("apt-get -qq install -y libvulkan1 > /dev/null 2>&1")
W = "/content/kirim"; os.makedirs("/content/cepat2", exist_ok=True)
open("/content/setel2.py", "w").write('''
import bpy
from bpy.app.handlers import persistent
@persistent
def pre(s, *a):
    c = s.cycles
    c.samples, c.adaptive_threshold = 32, .05
    c.denoiser, c.denoising_use_gpu = "OPENIMAGEDENOISE", True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 4, 2, 2, 2, 0
bpy.app.handlers.render_pre.append(pre)
''')
def run(tag, name, f, smp, args="", env={}):
    blend = "" if name == "panggung" else W + "/tokoh.blend"
    out = f"/content/cepat2/{tag}_{name}"; t = time.time()
    o = sh(f"timeout 200 /content/blender/blender {args} -b {blend} {'--python /content/setel2.py' if env else ''} --python {W}/v5/scripts/{name}.py -- {W} {out} 1920 {smp} 1 {f} {f + 3}") if not env else subprocess.run(
        f"timeout 260 /content/blender/blender -b {blend} --python /content/setel2.py --python {W}/v5/scripts/{name}.py -- {W} {out} 1920 {smp} 1 {f} {f + 3}", shell=True, capture_output=True, text=True, env={**os.environ, **env})
    fs = sorted(glob.glob(out + "/*.jpg")); m = [os.path.getmtime(x) for x in fs]
    err = [l.strip()[:150] for l in (o.stdout + o.stderr).splitlines() if any(k in l for k in ("Error", "Traceback", "EGL", "Unable", "TERDETEKSI")) and "Deprecat" not in l and "HIP" not in l][:3]
    print("==", tag, name, len(fs), "frame |", round((m[-1] - m[0]) / (len(m) - 1), 1) if len(m) > 1 else "-", "dtk/frame | total", round(time.time() - t), err, flush=True)
    return len(fs) == 3
ok = None
for b in ("opengl", "vulkan"):
    if run("eevee_" + b, "tangkap", 90, 16, f"--gpu-backend {b}"):
        ok = b; break
if ok:
    run("eevee_" + ok, "intro", 40, 16, f"--gpu-backend {ok}"); run("eevee_" + ok, "panggung", 20, 16, f"--gpu-backend {ok}")
run("cycles32", "tangkap", 90, 32, env={"MESIN": "cycles", "WAJIB_GPU": "1"})
sh("cd /content && rm -f cepat2.zip && zip -q -r cepat2.zip cepat2 uji")
print("BACKEND EEVEE", ok, "| CEPAT2 SELESAI", flush=True)
