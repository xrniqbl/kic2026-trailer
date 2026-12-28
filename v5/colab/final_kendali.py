"""Di WSL: sewa GPU Colab (terkuat dulu), kirim paket, jalankan render, unduh hasil bertahap, sewa ulang bila mesin hilang, dan selalu matikan mesin di akhir.

Dijalankan lewat final_root.sh:  python3 final_kendali.py <fase> [biarkan]
"biarkan" = mesin tidak dimatikan setelah fase selesai, supaya fase berikutnya bisa langsung dilanjutkan.
"""
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor

D = "/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab"
HASIL = os.path.join(os.path.dirname(D), "hasil_final")
S, FASE, BIARKAN = os.environ.get("SESI", "kicfin"), sys.argv[1], "biarkan" in sys.argv
UNDUH, SUDAH = f"{D}/final/{S}", f"{D}/sudah_{S}.txt"
GPU = os.environ.get("GPU", "A100 G4 L4 T4+ T4").split()       # T4+ = T4 dengan memori besar
NAMA = re.compile(r"^[a-z0-9]+/\d{5}\.jpg$")
os.makedirs(UNDUH, exist_ok=True)
os.makedirs(HASIL, exist_ok=True)


def catat(*x):
    print(time.strftime("%H:%M:%S"), S, *(re.sub(r"[A-Za-z0-9._=-]{60,}", "<token>", str(q)) for q in x), flush=True)      # token mesin tidak ikut tercatat


def colab(*a, batas=300):
    try:
        r = subprocess.run(["colab", *a], capture_output=True, text=True, timeout=batas, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        return 124, "BATAS WAKTU " + str(e.stdout or "")[-300:]


def hidup():
    """True/False bila server menjawab; None bila jaringan bermasalah."""
    for _ in range(5):
        k, o = colab("sessions", batas=90)
        if f"[{S}]" in o:
            return True
        if "No active sessions" in o or (k == 0 and "rror" not in o and "resolve" not in o):
            return False
        time.sleep(12)
    return None


def sewa():
    for putaran in range(8):
        for g in GPU + (["T4"] if putaran >= 3 and "T4" not in GPU else []):      # tetap penuh setelah tiga putaran: pakai T4 standar
            catat("minta", g)
            a = ["new", "-s", S, "--gpu", g.rstrip("+")] + (["--high-mem"] if g.endswith("+") else [])
            k, o = colab(*a, batas=320)
            if hidup():
                catat("DAPAT", g)
                return True
            catat("tidak dapat", g, " ".join(o.split())[:140])
            time.sleep(5)
        time.sleep(60)
    return False


def kirim(f, tujuan):
    for coba in range(14):
        k, o = colab("upload", "-s", S, f, tujuan, batas=180)
        if k == 0 and "failed" not in o.lower():
            return True
        if coba in (3, 8):
            catat("kiriman tersendat, diulang", os.path.basename(f), " ".join(o.split())[-200:])
            folder()
            if hidup() is False:
                break
        time.sleep(min(30, 5 + 3 * coba))
    catat("KIRIM GAGAL", f, " ".join(o.split())[-300:])
    return False


def folder():
    """Pastikan folder tujuan benar-benar ada di mesin; tanpa ini kiriman pertama ditolak."""
    open(f"/tmp/buat_{S}.py", "w").write('import os\nos.makedirs("/content/potongan", exist_ok=True)\nprint("FOLDER ADA")')
    for _ in range(8):
        if "FOLDER ADA" in colab("exec", "-s", S, "--timeout", "60", "-f", f"/tmp/buat_{S}.py", batas=120)[1]:
            return True
        time.sleep(8)
    return False


def siapkan():
    k, o = colab("exec", "-s", S, "--timeout", "900", "-f", D + "/siapkan_mesin.py", batas=1500)
    if "MESIN SIAP" not in o:
        catat("PERSIAPAN GAGAL", o[-400:])
        return False
    if not folder():
        catat("FOLDER GAGAL DIBUAT")
        return False
    F = [f"{D}/{d}/{n}" for d in ("potongan", "hero") for n in sorted(os.listdir(f"{D}/{d}"))]
    m = re.search(r"ADA (\{.*\})", siap("daftar"))
    ada = json.loads(m.group(1)) if m else {}
    F = [f for f in F if f.endswith(".json") or ada.get(os.path.basename(f)) != os.path.getsize(f)]      # lanjutkan kiriman yang terputus
    catat("mengirim", len(F), "potongan, sudah ada", len(ada))
    if not kirim_semua(F) or not kirim(D + "/pratinjau_mesin.py", "/content/potongan/buka_paket.py"):
        return False
    for _ in range(60):                               # paket dibuka terpisah dari sambungan, jadi aman kalau sambungan putus
        o = siap("siap")
        if "KEADAAN SIAP" in o:
            catat("PAKET SIAP")
            return True
        if "KEADAAN GAGAL" in o:
            catat("PAKET GAGAL", " ".join(o.split())[-300:])
            return False
        time.sleep(15)
    return False


def kirim_semua(F, jalur=4):
    """Kirim beberapa potongan sekaligus. Tiap 2 menit isi mesin dicek lewat kernel: memastikan kiriman utuh, dan mesin terbaca sedang dipakai."""
    with ThreadPoolExecutor(jalur) as kolam:
        T = [kolam.submit(kirim, f, "/content/potongan/" + os.path.basename(f)) for f in F]
        cek = time.time()
        while not all(t.done() for t in T):
            if any(t.done() and not t.cancelled() and not t.result() for t in T):
                for t in T:
                    t.cancel()
                break
            time.sleep(5)
            if time.time() - cek > 120:
                m, cek = re.search(r"ADA (\{.*\})", siap("daftar")), time.time()
                ada = json.loads(m.group(1)) if m else {}
                catat("terkirim utuh", sum(ada.get(os.path.basename(f)) == os.path.getsize(f) for f in F), "dari", len(F), "" if m else "(daftar tidak terbaca)")
    return all(not t.cancelled() and t.result() for t in T)


def siap(aksi):
    return colab("exec", "-s", S, "--timeout", "60", "--env", f"AKSI={aksi}", "-f", D + "/siap_perintah.py", batas=120)[1]


def perintah(aksi):
    return colab("exec", "-s", S, "--timeout", "200", "--env", f"AKSI={aksi}", "--env", f"FASE={FASE}", "--env", "BAGIAN=" + os.environ.get("BAGIAN", ""), "--env", "SAMPEL=" + os.environ.get("SAMPEL", "32"), "-f", D + "/final_perintah.py", batas=280)


def punya():
    return {f"{d}/{n}" for d in os.listdir(HASIL) if os.path.isdir(f"{HASIL}/{d}") for n in os.listdir(f"{HASIL}/{d}") if n.endswith(".jpg")}


def mulai():
    open(SUDAH, "w").write("\n".join(sorted(punya())))
    for n in ("buang.txt", "perbaikan.zip"):          # dibuat oleh ganti_gambar.py
        if os.path.exists(f"{D}/{n}") and not kirim(f"{D}/{n}", "/content/" + n):
            return False
    ok = kirim(SUDAH, "/content/sudah.txt") and kirim(D + "/final_kerja.py", "/content/potongan/final_kerja.py")
    o = perintah("mulai")[1] if ok else ""
    catat(" ".join(o.split())[-200:])
    if "DIMULAI" in o and os.path.exists(D + "/buang.txt"):      # sekali saja: gambar perbaikan tidak boleh ikut terbuang saat dimulai ulang
        os.replace(D + "/buang.txt", D + "/buang_terkirim.txt")
    return "DIMULAI" in o


def ambil(z, besar, selesai):
    f = f"{UNDUH}/{z}"
    for _ in range(4):
        colab("download", "-s", S, "/content/unduh/" + z, f, batas=900)
        try:
            with zipfile.ZipFile(f) as q:
                if os.path.getsize(f) == besar and q.testzip() is None:
                    for i in q.infolist():
                        if not NAMA.match(i.filename):
                            raise SystemExit("NAMA ANEH " + i.filename)
                        t = f"{HASIL}/{i.filename}"
                        os.makedirs(os.path.dirname(t), exist_ok=True)
                        open(t, "wb").write(q.read(i))
                    selesai.add(z)
                    break
        except (OSError, zipfile.BadZipFile):
            pass
        time.sleep(6)
    if z in selesai:
        os.remove(f)                                  # isinya sudah tersimpan sebagai gambar
    return z in selesai


def jalankan():
    """Satu mesin sampai fase selesai. Mengembalikan True bila semua terunduh."""
    if hidup():
        catat("memakai mesin yang masih menyala")
    elif not sewa():
        return False
    for _ in range(6):                                # mesin tidak dibuang hanya karena sambungan putus
        if siapkan():
            break
        if hidup() is False:
            catat("MESIN HILANG saat disiapkan")
            return False
        time.sleep(15)
    else:
        return False
    if not mulai():
        catat("GAGAL MULAI")
        return False
    selesai, gagal, terakhir = set(), 0, 0
    while True:
        k, o = perintah("status")
        m = re.search(r"STATUS (\{.*\})", o)
        if not m:
            gagal += 1
            catat("status tidak terbaca", gagal, " ".join(o.split())[-160:])
            if gagal >= 4 and hidup() is False:
                catat("MESIN HILANG")
                return False
            if gagal > 40:
                return False
            time.sleep(30)
            continue
        gagal, x = 0, json.loads(m.group(1))
        if time.time() - terakhir > 240 or x["selesai"]:
            terakhir = time.time()
            catat("render", x["total"], x["jumlah"], "| GPU", x["gpu"], "| terunduh", len(punya()), "|", x["catatan"][-1:] )
        x["zip"] = {z: b for z, b in x["zip"].items() if z.startswith(f"b{FASE}_")}
        baru = [z for z in x["zip"] if z not in selesai]
        for z in baru:
            ambil(z, x["zip"][z], selesai)
        if x["selesai"] and all(z in selesai for z in x["zip"]):
            for c in x["catatan"]:
                catat("|", c)
            return True
        if not x["hidup"] and not x["selesai"]:
            catat("proses di mesin berhenti, dimulai lagi", x["catatan"][-2:])
            mulai()
        if not baru:
            time.sleep(45)


def tutup():
    for _ in range(8):
        h = hidup()
        if h is False:
            catat("TERBUKTI MATI", S)
            break
        colab("stop", "-s", S, batas=120)
        time.sleep(5)
    catat(" ".join(x for x in colab("usage", batas=90)[1].splitlines() if re.search("balance|rate|assignments", x, re.I)))


ok = False
try:
    for mesin in range(6):
        ok = jalankan()
        if ok:
            break
        if hidup():
            colab("stop", "-s", S, batas=120)
        time.sleep(30)
finally:
    if not (ok and BIARKAN):
        tutup()
    catat("FASE", FASE, "BERHASIL" if ok else "GAGAL", "| gambar tersimpan", len(punya()))
