import glob, os, subprocess, zipfile
subprocess.run("pkill -f '[f]inal_kerja.py'; sleep 1; pkill -f '/content/blender/[b]lender'; sleep 3", shell=True)
n = 0
with zipfile.ZipFile("/content/sisa.zip", "w") as q:
    for f in sorted(glob.glob("/content/final/*/*.jpg")):
        d = open(f, "rb").read()
        if d[-2:] == b"\xff\xd9":
            q.writestr(f[len("/content/final/"):], d)
            n += 1
print("SISA", n, os.path.getsize("/content/sisa.zip"))
