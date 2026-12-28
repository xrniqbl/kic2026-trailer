"""Di mesin Colab: tambah proses untuk arena di rentang frame berbeda setiap kali ada tempat kosong. Gambar yang sudah ada dilewati."""
import os, subprocess, sys, time
W, OUT = "/content/kirim", "/content/final/arena"
if len(sys.argv) == 1 or sys.argv[-1] != "jalan":
    if subprocess.run("pgrep -f '[b]antu_arena_lepas.py'", shell=True, capture_output=True).stdout.strip():
        print("BANTU SUDAH JALAN")
    else:
        open("/content/bantu_arena_lepas.py", "w").write(open("/content/potongan/bantu_arena.py").read())
        subprocess.Popen(["python3", "/content/bantu_arena_lepas.py", "jalan"], stdout=open("/content/bantu.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
        print("BANTU DIMULAI")
else:
    P = []
    for a, b in ((192, 288), (96, 192), (240, 288), (144, 192)):
        while int(subprocess.run("pgrep -xc blender", shell=True, capture_output=True, text=True).stdout or 0) >= 6:
            time.sleep(10)
        if sum(f.endswith(".jpg") for f in os.listdir(OUT)) >= 720:
            break
        cmd = ["/content/blender/blender", "--gpu-backend", "vulkan", "-b", "--python", W + "/v5/scripts/arena.py", "--", W, OUT, "1920", "32", "1", str(a), str(b)]
        P.append(subprocess.Popen(cmd, stdout=open(f"/content/bantu_{a}.log", "w"), stderr=subprocess.STDOUT, env={**os.environ, "FILM60": "1", "FASE": "3", "SUDAH": "/content/sudah.txt"}))
        print(time.strftime("%H:%M:%S"), "arena", a, b, flush=True)
        time.sleep(60)
    for p in P:
        p.wait()
    print("BANTU SELESAI", flush=True)
