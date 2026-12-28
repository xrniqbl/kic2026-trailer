"""Di mesin Colab: AKSI=daftar mencetak potongan yang sudah ada; AKSI=siap membuka paket terpisah dari sambungan dan melaporkan keadaannya."""
import glob, json, os, subprocess
TANDA, LOG = "/content/paket_siap.txt", "/content/siap.log"
if os.environ["AKSI"] == "daftar":
    print("ADA " + json.dumps({os.path.basename(f): os.path.getsize(f) for f in glob.glob("/content/potongan/*")}))
elif os.path.exists(TANDA):
    print("KEADAAN SIAP")
elif subprocess.run("pgrep -f '[b]uka_paket.py'", shell=True, capture_output=True).stdout.strip():
    print("KEADAAN JALAN")
else:
    L = open(LOG, errors="ignore").read() if os.path.exists(LOG) else ""
    if "Error" in L:
        print("KEADAAN GAGAL", L[-300:])
        os.remove(LOG)
    else:
        subprocess.Popen("python3 /content/potongan/buka_paket.py && grep -q 'PAKET SIAP' " + LOG + " && touch " + TANDA, shell=True, stdout=open(LOG, "w"), stderr=subprocess.STDOUT,
                         start_new_session=True, env={**os.environ, "ADEGAN": "siap"})
        print("KEADAAN JALAN")
