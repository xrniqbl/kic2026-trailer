"""Di WSL, setelah fase 2 selesai: lengkapi gambar di mesin Colab, gabungkan film di GPU, unduh hasilnya, lalu matikan mesin.

Dijalankan lewat final_akhir_root.sh. Memakai fungsi dari final_kendali.py tanpa menjalankan bagian utamanya.
"""
import hashlib
import sys

sys.argv = ["final_kendali.py", "3", "biarkan"]
SUMBER = "/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_kendali.py"
exec(compile(open(SUMBER, encoding="utf8").read().split("\nok = False\n")[0], SUMBER, "exec"))
AKAR = os.path.dirname(os.path.dirname(D))
BUTUH = {"kotak": (78, 367), "arena": (0, 288), "kenangan0": (0, 252), "kenangan1": (0, 252), "kenangan2": (0, 252), "panggung": (0, 324), "garuda": (0, 576), "tangkap": (30, 178), "dinding": (0, 144), "intro": (0, 84),
         "lorong": (0, 108), "hadiah": (0, 108), "piala": (0, 108), "akhir": (0, 436)}


def jalan(kode, batas=280):
    """Jalankan potongan Python pendek di mesin Colab."""
    f = "/tmp/pendek.py"
    open(f, "w").write(kode)
    return colab("exec", "-s", S, "--timeout", "250", "-f", f, batas=batas)[1]


def rakit(aksi):
    return colab("exec", "-s", S, "--timeout", "200", "--env", f"AKSI={aksi}", "-f", D + "/rakit_perintah.py", batas=280)[1]


def lengkapi():
    perlu = {f"{n}/{j:05d}.jpg" for n, (a, b) in BUTUH.items() for j in range(-(-a * 5 // 2), -(-b * 5 // 2))}
    kurang = perlu - punya()
    if kurang:
        catat("GAMBAR LOKAL KURANG", len(kurang), sorted(kurang)[:5])
        return False
    for putaran in range(4):
        o = jalan('import glob, json\nprint("ADA " + json.dumps(sorted(x[15:] for x in glob.glob("/content/final/*/*.jpg"))))')
        m = re.search(r"ADA (\[.*\])", o)
        if not m:
            catat("daftar gambar tidak terbaca", " ".join(o.split())[-160:])
            time.sleep(15)
            continue
        kirimkan = sorted(perlu - set(json.loads(m.group(1))))
        catat("gambar yang belum ada di mesin", len(kirimkan))
        if not kirimkan:
            return True
        for i in range(0, len(kirimkan), 12):
            z = f"/tmp/l{i:05d}.zip"
            with zipfile.ZipFile(z, "w") as q:
                for n in kirimkan[i:i + 12]:
                    q.write(f"{HASIL}/{n}", n)
            if not kirim(z, "/content/" + os.path.basename(z)):
                return False
            os.remove(z)
        jalan('import glob, os, zipfile\nfor z in glob.glob("/content/l[0-9]*.zip"):\n    zipfile.ZipFile(z).extractall("/content/final"); os.remove(z)\nprint("BUKA")')
    return False


def unduh_film(n, besar):
    f = f"{AKAR}/out/{n[1]}"
    for _ in range(5):
        colab("download", "-s", S, "/content/" + n[0], f, batas=1200)
        if os.path.exists(f) and os.path.getsize(f) == besar:
            catat("TERUNDUH", n[1], besar, hashlib.sha256(open(f, "rb").read()).hexdigest()[:16])
            return True
        time.sleep(8)
    return False


hasil = False
try:
    if hidup():
        if lengkapi() and kirim(D + "/final_rakit.py", "/content/potongan/final_rakit.py") and kirim(AKAR + "/v5/scripts/film5.py", "/content/film5_baru.py"):
            catat("RAKIT", " ".join(rakit("mulai").split())[-120:])
            terakhir = ""
            for _ in range(400):
                time.sleep(30)
                m = re.search(r"STATUS (\{.*\})", rakit("status"))
                if not m:
                    if hidup() is False:
                        catat("MESIN HILANG")
                        break
                    continue
                x = json.loads(m.group(1))
                if x["catatan"][-1:] != terakhir:
                    terakhir = x["catatan"][-1:]
                    catat("rakit", terakhir)
                if x["selesai"]:
                    catat("RAKIT", x["selesai"], x["catatan"])
                    if x["selesai"] == "BERHASIL":
                        hasil = all([unduh_film(n, x["besar"][n[0]]) for n in (("film.mp4", "trailer-kic2026-final.mp4"), ("film_share.mp4", "trailer-kic2026-final-share.mp4"))])
                    break
    else:
        catat("MESIN TIDAK ADA")
finally:
    if hasil or "--tahan" not in os.environ.get("OPSI", ""):
        tutup()
    catat("AKHIR", "BERHASIL" if hasil else "GAGAL")
