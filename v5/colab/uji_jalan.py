"""Di WSL: jalankan uji Blender di mesin Colab, bukan di laptop. Dipanggil lewat uji_root.sh.

python3 uji_jalan.py sewa               -> sewa A100, atau G4 bila A100 penuh; kirim paket, biarkan menyala
python3 uji_jalan.py jalan <tugas.json> -> kirim berkas yang berubah, jalankan perintah Blender bersamaan, unduh hasilnya
python3 uji_jalan.py mati               -> matikan mesin dan buktikan
tugas.json: {"nama": "...", "kirim": ["v5/scripts/x.py"], "perintah": [["--python", "{W}/v5/scripts/x.py", "--", "{W}", "{O}"]], "batas": 900}
{W} = folder proyek di mesin, {O} = folder hasil
"""
import sys

MODE, SISA = sys.argv[1], sys.argv[2:]
if MODE not in ("sewa", "mini", "uji", "jalan", "tunggu", "mati"):
    raise SystemExit("MODE TIDAK DIKENAL " + MODE + "; tidak ada yang dilakukan")
sys.argv = ["final_kendali.py", "3", "biarkan"]
SUMBER = "/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_kendali.py"
exec(compile(open(SUMBER, encoding="utf8").read().split("\nok = False\n")[0], SUMBER, "exec"))
AKAR = os.path.dirname(os.path.dirname(D))

MULAI = '''
import json, os, shutil, subprocess, zipfile
T = json.load(open("/content/tugas.json"))
W, O = "/content/kirim", "/content/uji/" + T["nama"]
if os.path.exists("/content/ubah.zip"):
    zipfile.ZipFile("/content/ubah.zip").extractall(W)
    os.remove("/content/ubah.zip")
shutil.rmtree(O, ignore_errors=True)
os.makedirs(O)
L = []
for i, p in enumerate(T["perintah"]):
    c = ["/content/blender/blender", "--gpu-backend", "vulkan", "-b"] + [x.replace("{W}", W).replace("{O}", O) for x in p]
    L.append(" ".join("'" + x + "'" for x in c) + f" > {O}/log{i}.txt 2>&1; echo $? > {O}/kode{i}")
open("/content/uji.sh", "w").write("\\n".join("( " + x + " ) &" for x in L) + "\\nwait\\n")
subprocess.Popen(["bash", "/content/uji.sh"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("UJI DIMULAI", len(L))
'''
LIHAT = '''
import glob, os, zipfile
O, n = "/content/uji/NAMA", JUMLAH
K = glob.glob(O + "/kode*")
if len(K) >= n:
    with zipfile.ZipFile("/content/hasil.zip", "w") as q:
        for r, _, F in os.walk(O):
            for f in F:
                q.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), O))
    print("UJI SELESAI", os.path.getsize("/content/hasil.zip"))
else:
    print("UJI BERJALAN" if os.path.isdir(O) else "UJI BELUM MULAI", len(K), "/", n)
'''


hidup_asli = hidup


def hidup():
    """Seperti aslinya, tetapi bila catatan lokal hilang padahal mesinnya masih menyala, sambungkan lagi."""
    h = hidup_asli()
    if h is False:
        r = subprocess.run(["/home/iqbal/.local/share/pipx/venvs/google-colab-cli/bin/python", D + "/sambung_lagi.py", S], capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL)
        if "TERSAMBUNG" in r.stdout:
            catat("catatan sesi hilang, disambungkan lagi")
            return True
    return h


MINI = ["v5/scripts/garuda.py", "v5/scripts/jakarta.py", "v5/scripts/nyata.py", "v5/scripts/kertas.py", "v5/dl/jakarta/denah.npz", "v5/dl/jakarta/tinggi.json", "v5/dl/jakarta/senayan.json", "v5/dl/jakarta/jalan.json",
        "v5/dl/jakarta/alam.json", "v5/dl/nyata/kloppenheim_07_puresky/kloppenheim_07_puresky.hdr"]
BUKA = '''
import glob, hashlib, io, json, os, subprocess, zipfile
P, W = "/content/potongan/", "/content/kirim"
if not os.path.exists("/content/dasar_siap") and os.path.exists(P + "daftar.json") and all(os.path.exists(P + p) for p in json.load(open(P + "daftar.json"))["potongan"]):
    i = json.load(open(P + "daftar.json"))
    d = b"".join(open(P + p, "rb").read() for p in i["potongan"])
    assert hashlib.sha256(d).hexdigest() == i["sha256"], "DASAR RUSAK"
    zipfile.ZipFile(io.BytesIO(d)).extractall(W)
    open("/content/dasar_siap", "w").write("1")
d = b"".join(open(f, "rb").read() for f in sorted(glob.glob(P + "mini_*")))
assert hashlib.sha256(d).hexdigest() == "SIDIK", "MINI RUSAK"
zipfile.ZipFile(io.BytesIO(d)).extractall(W)
subprocess.run("apt-get -qq install -y libvulkan1 > /dev/null", shell=True)
os.makedirs("/usr/share/vulkan/icd.d", exist_ok=True)
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libEGL_nvidia.so.0"}}, open("/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "w"))
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "libGLX_nvidia.so.0", "api_version": "1.3.289"}}, open("/usr/share/vulkan/icd.d/nvidia_icd.json", "w"))
print("MINI SIAP", len(os.listdir(W)))
'''


def pasang():
    """Pasang Blender di mesin baru; diulang bila sambungan putus."""
    for _ in range(4):
        o = colab("exec", "-s", S, "--timeout", "900", "-f", D + "/siapkan_mesin.py", batas=1500)[1]
        if "MESIN SIAP" in o:
            return folder()
        catat("persiapan diulang", " ".join(o.split())[-160:])
        if hidup() is False:
            return False
        time.sleep(10)
    return False


def mini():
    """Paket kecil untuk uji Garuda dan kota, supaya tidak menunggu seluruh aset terkirim."""
    import hashlib
    import io
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as q:
        for f in MINI:
            q.write(f"{AKAR}/{f}", f)
    d, T = b.getvalue(), f"/tmp/mini_{S}"
    os.makedirs(T, exist_ok=True)
    F = []
    for i in range(0, len(d), 2 << 20):
        F.append(f"{T}/mini_{i >> 21:03d}")
        open(F[-1], "wb").write(d[i:i + (2 << 20)])
    catat("mini", round(len(d) / 1e6), "MB")
    if not kirim_semua(F, 3):
        return False
    o = exec_kode(BUKA.replace("SIDIK", hashlib.sha256(d).hexdigest()), 400)
    catat(" ".join(o.split())[-200:])
    return "MINI SIAP" in o


def exec_kode(kode, batas=150):
    f = f"/tmp/uji_{S}.py"
    open(f, "w").write(kode)
    return colab("exec", "-s", S, "--timeout", str(batas), "-f", f, batas=batas + 60)[1]


def sewa_a100():
    for putaran in range(16):
        for g in ("A100", "G4"):
            if hidup():
                return True
            k, o = colab("new", "-s", S, "--gpu", g, batas=320)
            if hidup():
                catat("DAPAT", g)
                return True
            catat(g, "belum tersedia", putaran + 1, " ".join(o.split())[:110])
            time.sleep(20)
    return False


def jalan(berkas):
    T = json.load(open(berkas, encoding="utf8"))
    if not hidup():
        catat("MESIN TIDAK ADA")
        return False
    if T.get("kirim"):
        z = f"/tmp/ubah_{S}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as q:
            for f in T["kirim"]:
                q.write(f"{AKAR}/{f}", f)
        if not kirim(z, "/content/ubah.zip"):
            return False
    if not kirim(berkas, "/content/tugas.json"):
        return False
    o = exec_kode(MULAI)
    if "UJI DIMULAI" not in o:                       # balasan bisa hilang di jaringan walau perintahnya sampai; statusnya dicek di bawah
        catat("balasan mulai tidak terbaca", " ".join(o.split())[-200:])
    return tunggu(T)


def tunggu(T):
    t0 = time.time()
    while time.time() - t0 < T.get("batas", 900):
        time.sleep(8)
        o = exec_kode(LIHAT.replace("NAMA", T["nama"]).replace("JUMLAH", str(len(T["perintah"]))))
        if "UJI BELUM MULAI" in o:
            catat("perintah mulai belum sampai, dikirim lagi")
            exec_kode(MULAI)
            continue
        m = re.search(r"UJI SELESAI (\d+)", o)
        if m:
            f = f"/tmp/hasil_{S}.zip"
            for _ in range(4):
                colab("download", "-s", S, "/content/hasil.zip", f, batas=600)
                if os.path.exists(f) and os.path.getsize(f) == int(m[1]):
                    t = f"{AKAR}/v5/uji/colab/{T['nama']}"
                    os.makedirs(t, exist_ok=True)
                    with zipfile.ZipFile(f) as q:
                        for n in q.namelist():
                            if n.startswith("/") or ".." in n:
                                raise SystemExit("NAMA ANEH " + n)
                        q.extractall(t)
                    catat("UJI", T["nama"], "selesai", round(time.time() - t0), "dtk")
                    return True
                time.sleep(4)
            return False
    catat("UJI", T["nama"], "melewati batas waktu")
    return False


if MODE == "sewa":
    ok = sewa_a100()
    for _ in range(4):
        if not ok or siapkan():
            break
        ok = hidup() is not False
        time.sleep(10)
    catat("SEWA", "BERHASIL" if ok and hidup() else "GAGAL")
elif MODE == "mini":
    catat("MINI", bool(hidup()) and mini())
elif MODE == "tunggu":
    catat("HASIL", bool(hidup()) and tunggu(json.load(open(SISA[0], encoding="utf8"))))
elif MODE == "jalan":
    catat("HASIL", jalan(SISA[0]))
elif MODE == "uji":
    ok = sewa_a100() and pasang() and mini()
    catat("SIAP UJI", bool(ok))
    if ok:
        catat("HASIL", jalan(SISA[0]))
elif MODE == "mati":
    tutup()
