"""Di WSL: minta A100 dulu, lalu L4 bila A100 tidak tersedia (izin pengguna 28 Desember); siapkan Blender 4.5.3 dan biarkan menyala.

Dijalankan lewat v5/colab/v5l_root.sh:  minta | tugas <berkas.json> | mati
tugas.json: {"nama": "...", "kirim": {"lokal/relatif": "/content/tujuan"}, "perintah": "bash di mesin", "ambil": ["/content/pola/*.png"], "batas": 1800}
"""
import sys

PILIH, BERKAS = sys.argv[1], sys.argv[2:]          # nama sendiri: MODE dan SISA ditimpa oleh uji_jalan.py yang dimuat di bawah
if PILIH not in ("minta", "tugas", "tugas_sewa", "lihat", "mati"):
    raise SystemExit("MODE TIDAK DIKENAL " + PILIH + "; tidak ada yang dilakukan")
sys.argv = ["uji_jalan.py", "tunggu"]
SUMBER = "/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/uji_jalan.py"
exec(compile(open(SUMBER, encoding="utf8").read().split('\nif MODE == "sewa":\n')[0], SUMBER, "exec"))

PASANG = '''
import os, subprocess
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True)
if not os.path.exists("/content/blender45/blender"):
    sh("apt-get -qq update && apt-get -qq install -y libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 xz-utils ffmpeg")
    sh("curl -sSL -o /content/b45.tar.xz https://download.blender.org/release/Blender4.5/blender-4.5.3-linux-x64.tar.xz && mkdir -p /content/blender45 && tar -xf /content/b45.tar.xz -C /content/blender45 --strip-components=1")
print(sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; /content/blender45/blender --version | head -1; nproc; free -g | sed -n 2p").stdout, "ALAT SIAP" if os.path.exists("/content/blender45/blender") else "ALAT KURANG")
'''
MULAI2 = '''
import os, shutil, subprocess
N = "NAMA"
os.makedirs("/content/log", exist_ok=True)
for f in ("/content/log/" + N + ".kode", "/content/log/" + N + ".zip"):
    if os.path.exists(f):
        os.remove(f)
open("/content/log/" + N + ".sh", "w").write(open("/content/tugas_" + N + ".sh").read())
subprocess.Popen("bash /content/log/" + N + ".sh > /content/log/" + N + ".txt 2>&1; echo $? > /content/log/" + N + ".kode", shell=True, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("TUGAS DIMULAI")
'''
KEADAAN = '''
import glob, os, subprocess, zipfile
N, POLA = "NAMA", ISIPOLA
L = "/content/log/" + N
if os.path.exists(L + ".kode"):
    if not os.path.exists(L + ".zip"):
        with zipfile.ZipFile(L + ".tmp", "w") as q:
            q.write(L + ".txt", "log.txt")
            for p in POLA:
                for f in sorted(glob.glob(p)):
                    q.write(f, os.path.basename(f))
        os.replace(L + ".tmp", L + ".zip")
    print("TUGAS SELESAI", os.path.getsize(L + ".zip"), "KODE", open(L + ".kode").read().strip())
else:
    t = subprocess.run("tail -c 400 " + L + ".txt | tail -n 2", shell=True, capture_output=True, text=True).stdout if os.path.exists(L + ".txt") else ""
    print("TUGAS BERJALAN" if os.path.exists(L + ".txt") else "TUGAS BELUM MULAI", " ".join(t.split())[-230:])
    import json
    print("JADI " + json.dumps({f: os.path.getsize(f) for p in POLA for f in sorted(glob.glob(p)) if open(f, "rb").read()[-8:-4] == b"IEND"}))
'''


def alat():
    for _ in range(4):
        o = exec_kode(PASANG, 700)
        if "ALAT SIAP" in o:
            catat(" ".join(o.split())[-200:])
            return True
        catat("alat diulang", " ".join(o.split())[-160:])
        if hidup() is False:
            return False
        time.sleep(8)
    return False


def minta(kali=170):
    for n in range(kali):
        if hidup():
            return alat()
        for g in ("A100", "G4", "L4") + (("T4+",) if n >= 5 else ()):      # A100 dulu, lalu yang terbaik di bawahnya; T4 hanya bila lama tidak dapat
            k, o = colab("new", "-s", S, "--gpu", g.rstrip("+"), *(["--high-mem"] if g[-1] == "+" else []), batas=330)
            if hidup():
                catat("DAPAT", g)
                return alat()
            catat(g, "belum tersedia", n + 1, " ".join(o.split())[40:150])
        time.sleep(45)
    return False


def kirim_besar(f, tujuan):
    """Berkas besar dipotong 4 MB lalu disatukan di mesin; potongan yang sudah ada dilewati."""
    import hashlib
    d = open(f, "rb").read()
    h = hashlib.sha256(d).hexdigest()
    if len(d) < 3 << 20:
        return kirim(f, tujuan)
    T = f"/tmp/ptg_{h[:12]}"
    os.makedirs(T, exist_ok=True)
    F = []
    for i in range(0, len(d), 4 << 20):
        F.append(f"{T}/{h[:12]}_{i >> 22:03d}")
        open(F[-1], "wb").write(d[i:i + (4 << 20)])
    for _ in range(3):
        m = re.search(r"ADA (\{.*\})", siap("daftar"))
        ada = json.loads(m.group(1)) if m else {}
        if not kirim_semua([p for p in F if ada.get(os.path.basename(p)) != os.path.getsize(p)], 4):
            continue
        o = exec_kode(f'import glob, hashlib, os\nd = b"".join(open(p, "rb").read() for p in sorted(glob.glob("/content/potongan/{h[:12]}_*")))\nok = hashlib.sha256(d).hexdigest() == "{h}"\nif ok:\n    os.makedirs(os.path.dirname("{tujuan}"), exist_ok=True)\n    open("{tujuan}", "wb").write(d)\nprint("SATU", ok)')
        if "SATU True" in o:
            return True
    return False


def cicil(N, o):
    """Unduh gambar yang sudah utuh selagi tugas masih berjalan, supaya tidak hilang bila laptop atau mesin mati."""
    m = re.search(r"JADI (\{.*?\})", o)
    t = f"{AKAR}/v5/uji/colab/{N}"
    os.makedirs(t, exist_ok=True)
    for f, b in (json.loads(m.group(1)) if m else {}).items():
        n = os.path.basename(f)
        if not re.fullmatch(r"\d{4}\.png", n) or (os.path.exists(f"{t}/{n}") and os.path.getsize(f"{t}/{n}") == b):
            continue
        z = f"/tmp/cicil_{n}"
        colab("download", "-s", S, f, z, batas=300)
        if os.path.exists(z) and os.path.getsize(z) == b:
            open(f"{t}/{n}", "wb").write(open(z, "rb").read())
            catat("GAMBAR", N, n)


def tugas(berkas):
    T = json.load(open(berkas, encoding="utf8"))
    N = T["nama"]
    if not hidup():
        catat("MESIN TIDAK ADA")
        return False
    folder()
    for a, b in T.get("kirim", {}).items():
        if not kirim_besar(f"{AKAR}/{a}", b):
            catat("GAGAL KIRIM", a)
            return False
    f = f"/tmp/tugas_{N}.sh"
    open(f, "w").write(T["perintah"] + "\n")
    if not kirim(f, f"/content/tugas_{N}.sh"):
        return False
    exec_kode(MULAI2.replace("NAMA", N))
    t0, lama = time.time(), 0
    while time.time() - t0 < T.get("batas", 1800):
        time.sleep(10)
        o = exec_kode(KEADAAN.replace("NAMA", N).replace("ISIPOLA", repr(T.get("ambil", []))), 200)
        if "TUGAS BELUM MULAI" in o:
            catat("perintah mulai belum sampai, dikirim lagi")
            exec_kode(MULAI2.replace("NAMA", N))
            continue
        m = re.search(r"TUGAS SELESAI (\d+) KODE (\d+)", o)
        if m:
            z = f"/tmp/ambil_{N}.zip"
            for _ in range(5):
                colab("download", "-s", S, f"/content/log/{N}.zip", z, batas=900)
                if os.path.exists(z) and os.path.getsize(z) == int(m[1]):
                    t = f"{AKAR}/v5/uji/colab/{N}"
                    os.makedirs(t, exist_ok=True)
                    with zipfile.ZipFile(z) as q:
                        for n in q.namelist():
                            if "/" in n or ".." in n:
                                raise SystemExit("NAMA ANEH " + n)
                        q.extractall(t)
                    catat("TUGAS", N, "selesai", round(time.time() - t0), "dtk, kode", m[2])
                    return m[2] == "0"
                time.sleep(5)
            return False
        cicil(N, o)
        if time.time() - lama > 120:
            lama = time.time()
            catat(N, " ".join(o.split())[-200:])
        if hidup() is False:
            catat("MESIN HILANG")
            return False
    catat("TUGAS", N, "melewati batas waktu")
    return False


if PILIH == "minta":
    catat("SIAP" if minta() else "TIDAK DAPAT")
elif PILIH == "tugas":
    catat("HASIL", tugas(BERKAS[0]))
elif PILIH == "tugas_sewa":                              # sesi terpisah: sewa mesin dulu, baru jalankan tugas
    catat("SIAP" if minta(kali=12) else "TIDAK DAPAT")
    catat("HASIL", tugas(BERKAS[0]))
elif PILIH == "lihat":
    catat("HIDUP", hidup())
elif PILIH == "mati":
    tutup()
