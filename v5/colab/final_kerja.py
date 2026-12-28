"""Di mesin Colab, berjalan terpisah dari sambungan: merender antrean adegan 60 fps di GPU dan membungkus gambar jadi per 40 buah.

Pakai: python final_kerja.py <fase>   (1 = kerangka, tiap gambar kelima; 2 = semua sisanya)
"""
import glob
import os
import subprocess
import sys
import threading
import time
import zipfile

W, OUT, KIRIM = "/content/kirim", "/content/final", "/content/unduh"
FASE = sys.argv[1]
# (nama, skrip, berkas, argumen, awal, akhir) dalam frame 24 fps; hanya bagian yang tampil di film
KERJA = [("kotak", "kotak", "v5/altar.blend", [], 78, 367), ("arena", "arena", "", [], 0, 288), ("kenangan0", "kenangan", "", ["0"], 0, 252), ("panggung", "panggung", "", [], 0, 324),
         ("kenangan1", "kenangan", "", ["1"], 0, 252), ("tangkap", "tangkap", "", [], 30, 178), ("dinding", "dinding", "", [], 0, 144), ("kenangan2", "kenangan", "", ["2"], 0, 252), ("intro", "intro", "", [], 0, 84),
         ("lorong", "lorong", "", [], 0, 108), ("hadiah", "piala", "", ["hadiah"], 0, 108), ("piala", "piala", "", ["piala"], 0, 108), ("akhir", "akhir", "", [], 0, 436)] + [("garuda", "garuda_film", "/content/garuda.blend", [], 0, 576)] * 2
BAGIAN = os.environ.get("BAGIAN", "").split()
if BAGIAN:
    KERJA.sort(key=lambda k: BAGIAN.index(k[0]) if k[0] in BAGIAN else 99)      # bagian yang diminta dulu, sisanya menyusul dalam antrean yang sama
os.makedirs(KIRIM, exist_ok=True)
ram = int(next(x for x in open("/proc/meminfo") if x.startswith("MemTotal")).split()[1]) / 1e6
PEKERJA = 1 if ram < 11 else 2 if ram < 45 else 3 if ram < 75 or os.cpu_count() < 10 else 5
antre, kunci, t0 = list(KERJA), threading.Lock(), time.time()
sudah = set(open("/content/sudah.txt").read().split()) if os.path.exists("/content/sudah.txt") else set()
terbungkus = set(sudah)


def catat(*x):
    print(time.strftime("%H:%M:%S"), *x, flush=True)


def target(k):
    a, b = (int(-(-q * 5 // 2)) for q in k[4:6])
    return [f"{k[0]}/{j:05d}.jpg" for j in range(a, b) if FASE != "1" or j % 5 == 0]


def ada(n):
    return n in sudah or os.path.exists(f"{OUT}/{n}")


def pekerja(i):
    while True:
        with kunci:
            if not antre:
                return
            k = antre.pop(0)
        n, skrip, blend, extra, a, b = k
        T = target(k)
        cmd = ["/content/blender/blender", "--gpu-backend", "vulkan", "-b"] + ([blend if blend[0] == "/" else f"{W}/{blend}"] if blend else [])
        cmd += ["--python", f"{W}/v5/scripts/{skrip}.py", "--", W, f"{OUT}/{n}", "1920", os.environ.get("SAMPEL", "32"), "1", *extra, str(a), str(b)]
        t = time.time()
        for coba in range(12):                        # gambar yang sudah ada dilewati, jadi aman diulang
            if all(map(ada, T)):
                break
            subprocess.run(cmd, stdout=open(f"/content/final_{n}.log", "a"), stderr=subprocess.STDOUT, env={**os.environ, "FILM60": "1", "FASE": FASE, "SUDAH": "/content/sudah.txt"})
        catat("ADEGAN", n, sum(map(ada, T)), "/", len(T), round(time.time() - t), "dtk", "LENGKAP" if all(map(ada, T)) else "KURANG")


def bungkus(akhir=False):
    F = []
    for f in sorted(glob.glob(OUT + "/*/*.jpg")):
        n = f[len(OUT) + 1:].replace("\\", "/")
        if n in terbungkus or time.time() - os.path.getmtime(f) < (0 if akhir else 15):
            continue
        d = open(f, "rb").read()
        if d[-2:] == b"\xff\xd9":
            F.append((n, d))
        elif akhir:
            catat("GAMBAR RUSAK", n)
            os.remove(f)
        if len(F) == 40:
            tulis(F)
            F = []
    if akhir and F:
        tulis(F)


def tulis(F):
    z = f"{KIRIM}/b{FASE}_{len(glob.glob(KIRIM + '/*.zip')):04d}_{int(time.time())}.zip"
    with zipfile.ZipFile(z + ".tmp", "w") as q:
        for n, d in F:
            q.writestr(n, d)
    os.replace(z + ".tmp", z)
    terbungkus.update(n for n, _ in F)


catat("MULAI fase", FASE, "pekerja", PEKERJA, "RAM", round(ram), "GB CPU", os.cpu_count(), "sudah", len(sudah))
P = [threading.Thread(target=pekerja, args=(i,)) for i in range(PEKERJA)]
for p in P:
    p.start()
    time.sleep(20)
while any(p.is_alive() for p in P):
    time.sleep(20)
    bungkus()
bungkus(True)
kurang = [n for k in KERJA for n in target(k) if not ada(n)]
catat("KURANG", len(kurang), kurang[:5])
catat("SELESAI fase", FASE, round((time.time() - t0) / 60), "menit")
open(f"/content/selesai_{FASE}.txt", "w").write(str(len(kurang)))
