"""Di WSL: kirim gambar yang dirender mesin lama ke mesin sekarang, beberapa paket sekaligus, supaya penggabungan nanti langsung jalan."""
import sys
sys.argv = ["final_kendali.py", "3", "biarkan"]
SUMBER = "/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_kendali.py"
exec(compile(open(SUMBER, encoding="utf8").read().split("\nok = False\n")[0], SUMBER, "exec"))
L = sorted(open(SUDAH).read().split())
def paket(i):
    z = f"/tmp/isi{i:05d}.zip"
    with zipfile.ZipFile(z, "w") as q:
        for n in L[i:i + 12]:
            q.write(f"{HASIL}/{n}", n)
    ok = kirim(z, "/content/" + os.path.basename(z))
    os.remove(z)
    return ok
def buka():
    open("/tmp/buka_isi.py", "w").write('import glob, os, zipfile\nfor z in sorted(glob.glob("/content/isi[0-9]*.zip")):\n    try:\n        zipfile.ZipFile(z).extractall("/content/final"); os.remove(z)\n    except zipfile.BadZipFile:\n        pass\nprint("SISA", len(glob.glob("/content/isi[0-9]*.zip")))')
    return colab("exec", "-s", S, "--timeout", "200", "-f", "/tmp/buka_isi.py", batas=240)[1]
print("mengirim", len(L), "gambar", flush=True)
with ThreadPoolExecutor(3) as k:
    H = list(k.map(paket, range(0, len(L), 12)))
print("paket terkirim", sum(H), "dari", len(H), "|", " ".join(buka().split())[-60:], flush=True)
