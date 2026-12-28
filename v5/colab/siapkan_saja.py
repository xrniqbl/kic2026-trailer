"""Di WSL: kirim paket film ke mesin Colab yang sudah menyala dan buka di sana, tanpa memulai render."""
import sys
sys.argv = ["final_kendali.py", "5", "biarkan"]
SUMBER = "/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_kendali.py"
exec(compile(open(SUMBER, encoding="utf8").read().split("\nok = False\n")[0], SUMBER, "exec"))
for _ in range(6):
    if not hidup():
        catat("MESIN TIDAK ADA")
        raise SystemExit(1)
    if siapkan():
        catat("PAKET FILM SIAP")
        raise SystemExit(0)
    time.sleep(15)
raise SystemExit(1)
