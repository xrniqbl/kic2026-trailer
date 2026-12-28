# Git Bash: tunggu mesin siap, kirim paket film, lalu jalankan tugas uji. Pakai: bash uji_film.sh <tugas> [lewati_paket]
P=/c/Users/Iqbal/Documents/kic2026-trailer; W=/mnt/c/Users/Iqbal/Documents/kic2026-trailer
if [ -z "$2" ]; then
  until tail -n 4 $P/v5/colab/v5l.log | grep -qE "kicfin (SIAP|TIDAK DAPAT)"; do sleep 8; done
  tail -n 4 $P/v5/colab/v5l.log | grep -q "kicfin SIAP" || { echo "GPU TIDAK DAPAT"; exit 1; }
  MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash $W/v5/colab/jalan_root.sh < /dev/null 2>&1 | tr -d '\r' | cut -c1-200 | tail -5
  tail -n 3 $P/v5/colab/final.log | grep -q "PAKET FILM SIAP" || { echo "PAKET GAGAL"; exit 1; }
fi
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash $W/v5/colab/v5l_root.sh tugas $W/v5/uji/tugas/$1.json < /dev/null 2>&1 | tr -d '\r' | sed -E 's/[A-Za-z0-9._-]{70,}/<token>/g' | cut -c1-230 | tail -14
