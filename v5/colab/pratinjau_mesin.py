"""Di mesin Colab: ADEGAN=siap menyatukan paket dan memasang driver; selain itu merender satu adegan hero dengan EEVEE di GPU."""
import glob, hashlib, json, os, subprocess, time, zipfile
W, name = "/content/kirim", os.environ["ADEGAN"]
LEBAR, SAMPEL = os.environ.get("LEBAR", "1280"), os.environ.get("SAMPEL", "16")

if name == "siap":
    for f in ("daftar.json", "hero.json"):
        info = json.load(open("/content/potongan/" + f))
        d = b"".join(open("/content/potongan/" + p, "rb").read() for p in info["potongan"])
        assert hashlib.sha256(d).hexdigest() == info["sha256"], "PAKET RUSAK " + f
        open("/content/x.zip", "wb").write(d)
        zipfile.ZipFile("/content/x.zip").extractall(W)      # paket hero menimpa skrip lama
    subprocess.run("apt-get -qq install -y libvulkan1 > /dev/null", shell=True)
    json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libEGL_nvidia.so.0"}}, open("/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "w"))
    os.makedirs("/usr/share/vulkan/icd.d", exist_ok=True)
    json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libGLX_nvidia.so.0", "api_version": "1.3.289"}}, open("/usr/share/vulkan/icd.d/nvidia_icd.json", "w"))
    print("PAKET SIAP", flush=True)
else:
    n = {"kotak": 367, "tangkap": 186, "panggung": 180, "arena": 144, "lorong": 108, "intro": 84, "akhir0": 216, "akhir1": 216}.get(name, 252)
    script, extra = ("kenangan", [name[-1]]) if name.startswith("kenangan") else (name, [])
    if name.startswith("akhir"):      # ending dibagi dua supaya tiap bagian selesai sebelum batas waktu
        k = int(name[-1])
        script, extra = "akhir", [str(216 * k), str(216 * (k + 1))]
    out = f"/content/hero{LEBAR}/{name}"
    cmd = ["/content/blender/blender", "--gpu-backend", "vulkan", "-b"] + ([W + "/v5/altar.blend"] if name == "kotak" else [])
    cmd += ["--python", f"{W}/v5/scripts/{script}.py", "--", W, out, LEBAR, SAMPEL, "1", *extra]
    count = lambda: len(glob.glob(out + "/*.jpg"))
    t = time.time()
    for attempt in range(3):          # frame yang sudah ada dilewati
        p = subprocess.Popen(cmd, stdout=open(f"/content/{name}.log", "a"), stderr=subprocess.STDOUT)
        k = 0
        while p.poll() is None:
            time.sleep(1); k += 1
            if k % 25 == 0:
                g = subprocess.run("nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
                print(name, count(), "/", n, "| GPU", g, "|", round(time.time() - t), "dtk", flush=True)
        if count() == n:
            break
        print("ulang", attempt + 1, open(f"/content/{name}.log", errors="ignore").read()[-500:], flush=True)
    F = sorted(glob.glob(out + "/*.jpg"))
    for i in range(2):
        with zipfile.ZipFile(f"/content/p{LEBAR}_{name}_{i}.zip", "w") as q:
            for f in F[i * 200:(i + 1) * 200]:
                q.write(f, f"{name}/{os.path.basename(f)}")
    print("==", name, count(), "/", n, round(time.time() - t), "dtk", "LENGKAP" if count() == n else "KURANG", flush=True)
