"""Di mesin Colab: AKSI=mulai menjalankan final_rakit.py terpisah; AKSI=status mencetak kemajuannya."""
import json, os, subprocess
if os.environ["AKSI"] == "mulai":
    if subprocess.run("pgrep -f '[f]inal_rakit.py'", shell=True, capture_output=True).stdout.strip():
        print("SUDAH BERJALAN")
    else:
        if os.path.exists("/content/film5_baru.py"):
            os.replace("/content/film5_baru.py", "/content/kirim/v5/scripts/film5.py")
        for f in ("/content/rakit_selesai.txt",):
            if os.path.exists(f): os.remove(f)
        subprocess.Popen(["python3", "/content/potongan/final_rakit.py"], stdout=open("/content/rakit.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
        print("DIMULAI")
else:
    L = open("/content/rakit.log", errors="ignore").read().splitlines()[-5:] if os.path.exists("/content/rakit.log") else []
    S = open("/content/rakit_selesai.txt").read() if os.path.exists("/content/rakit_selesai.txt") else ""
    print("STATUS " + json.dumps(dict(selesai=S, catatan=L, besar={f: os.path.getsize("/content/" + f) for f in ("film.mp4", "film_share.mp4") if os.path.exists("/content/" + f)})))
