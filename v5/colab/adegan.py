"""Di mesin Colab: render penuh satu adegan (variabel ADEGAN). Tangkap memakai Cycles, intro dan stage memakai EEVEE; dua-duanya di GPU."""
import glob, hashlib, json, os, subprocess, time, zipfile
W, name = "/content/kirim", os.environ["ADEGAN"]
FRAMES = {"tangkap": (168, "cycles"), "intro": (84, "eevee"), "panggung": (180, "eevee"), "arena": (144, "eevee"), "akhir": (432, "eevee")}
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libEGL_nvidia.so.0"}}, open("/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "w"))
os.makedirs("/usr/share/vulkan/icd.d", exist_ok=True)
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libGLX_nvidia.so.0", "api_version": "1.3.289"}}, open("/usr/share/vulkan/icd.d/nvidia_icd.json", "w"))
open("/content/setel3.py", "w").write('''
import bpy
from bpy.app.handlers import persistent
@persistent
def pre(s, *a):
    c = s.cycles
    c.samples, c.adaptive_threshold = 48, .04
    c.denoiser, c.denoising_use_gpu = "OPENIMAGEDENOISE", True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces = 4, 2, 2, 2, 0
bpy.app.handlers.render_pre.append(pre)
''')


def render(name):
    n, engine = FRAMES[name]
    out = f"/content/penuh/{name}"
    blend = W + "/tokoh.blend" if name in ("tangkap", "intro") else ""
    cmd = ["/content/blender/blender", "--gpu-backend", "vulkan", "-b"] + ([blend] if blend else [])
    env = dict(os.environ)
    if engine == "cycles":
        cmd += ["--python", "/content/setel3.py"]
        env.update(MESIN="cycles", WAJIB_GPU="1")
    cmd += ["--python", f"{W}/v5/scripts/{name}.py", "--", W, out, "1920", "48" if engine == "cycles" else "32", "1", "0", str(n)]
    count = lambda: len(glob.glob(out + "/*.jpg"))
    t = time.time()
    for attempt in range(3):          # frame yang sudah ada dilewati, jadi aman diulang bila Blender terhenti
        log = open(f"/content/penuh_{name}.log", "a")
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
        k = 0
        while p.poll() is None:
            time.sleep(1); k += 1
            if k % 25 == 0:
                g = subprocess.run("nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
                print(name, count(), "/", n, "| GPU", g, "|", round(time.time() - t), "dtk", flush=True)
        if count() == n:
            break
        print("ulang", attempt + 1, open(f"/content/penuh_{name}.log", errors="ignore").read()[-400:], flush=True)
    F = sorted(glob.glob(out + "/*.jpg"))
    for i in range(0, max(1, len(F)), 220):
        z = f"/content/penuh_{name}" + (f"_{i // 220}" if n > 220 else "") + ".zip"
        with zipfile.ZipFile(z + ".tmp", "w") as q:
            for f in F[i:i + 220]:
                q.write(f, f"{name}/{os.path.basename(f)}")
        os.replace(z + ".tmp", z)
    print("==", name, count(), "/", n, engine, round(time.time() - t), "dtk", "LENGKAP" if count() == n else "KURANG", flush=True)


render(name)
if name == "panggung":            # arena dan ending ikut di mesin yang sama
    info = json.load(open("/content/potongan/tambahan.json"))
    d = b"".join(open("/content/potongan/" + p, "rb").read() for p in info["potongan"])
    assert hashlib.sha256(d).hexdigest() == info["sha256"], "TAMBAHAN RUSAK"
    open("/content/tambahan.zip", "wb").write(d)
    zipfile.ZipFile("/content/tambahan.zip").extractall(W)
    if os.path.exists("/content/kartu_baru.jpg"):
        open(W + "/v5/aset/kartu.jpg", "wb").write(open("/content/kartu_baru.jpg", "rb").read())
    render("arena")
    render("akhir")
    t = time.time()               # mesin jangan dimatikan sebelum hasilnya terambil
    while not os.path.exists("/content/diambil.txt") and time.time() - t < 1500:
        time.sleep(20)
        print("menunggu unduhan", round(time.time() - t), flush=True)
