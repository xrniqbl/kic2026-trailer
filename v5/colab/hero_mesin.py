"""Di mesin Colab: render satu adegan hero (variabel ADEGAN) dengan EEVEE di GPU."""
import glob, hashlib, json, os, subprocess, time, zipfile
W, name = "/content/kirim", os.environ["ADEGAN"]
info = json.load(open("/content/potongan/hero.json"))
if not os.path.exists("/content/hero_" + info["sha256"]):
    d = b"".join(open("/content/potongan/" + p, "rb").read() for p in info["potongan"])
    assert hashlib.sha256(d).hexdigest() == info["sha256"], "PAKET HERO RUSAK"
    open("/content/hero.zip", "wb").write(d)
    zipfile.ZipFile("/content/hero.zip").extractall(W)
    open("/content/hero_" + info["sha256"], "w").close()
n = {"kotak": 367, "tangkap": 168}.get(name, 252)
script, extra = ("kenangan", [name[-1]]) if name.startswith("kenangan") else (name, [])
out = "/content/hero/" + name
cmd = ["/content/blender/blender", "--gpu-backend", "vulkan", "-b"] + ([W + "/v5/altar.blend"] if name == "kotak" else [])
cmd += ["--python", f"{W}/v5/scripts/{script}.py", "--", W, out, "1920", "32", "1", *extra]
count = lambda: len(glob.glob(out + "/*.jpg"))
t = time.time()
for attempt in range(3):          # frame yang sudah ada dilewati
    p = subprocess.Popen(cmd, stdout=open(f"/content/hero_{name}.log", "a"), stderr=subprocess.STDOUT)
    k = 0
    while p.poll() is None:
        time.sleep(1); k += 1
        if k % 25 == 0:
            g = subprocess.run("nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
            print(name, count(), "/", n, "| GPU", g, "|", round(time.time() - t), "dtk", flush=True)
    if count() == n:
        break
    print("ulang", attempt + 1, open(f"/content/hero_{name}.log", errors="ignore").read()[-500:], flush=True)
F = sorted(glob.glob(out + "/*.jpg"))
for i in range(2):
    with zipfile.ZipFile(f"/content/hero_{name}_{i}.zip", "w") as q:
        for f in F[i * 200:(i + 1) * 200]:
            q.write(f, f"{name}/{os.path.basename(f)}")
print("==", name, count(), "/", n, round(time.time() - t), "dtk", "LENGKAP" if count() == n else "KURANG", flush=True)
