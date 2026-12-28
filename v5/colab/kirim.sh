#!/usr/bin/env bash
# Sewa G4 di Colab, render, ambil hasil, lalu matikan mesinnya. Mesin selalu dimatikan walau ada langkah yang gagal.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5; GPU=${1:-G4}; LANGKAH=${2:-24}; SAMPEL=${3:-128}
# G4 kadang ditolak karena kapasitas: coba beberapa kali, tanpa menyentuh sesi lain di akun ini
ok=0
for i in 1 2 3 4 5 6; do
  if colab new -s $S --gpu $GPU; then ok=1; break; fi
  echo "percobaan $i ditolak $(date +%H:%M:%S)"; sleep 90
done
[ $ok = 1 ] || { echo "GPU $GPU TIDAK TERSEDIA"; exit 3; }
trap 'colab stop -s $S; colab sessions; colab usage' EXIT
set -e
colab upload -s $S $D/paket.zip /content/paket.zip
colab exec -s $S --timeout 900 -f $D/siapkan_mesin.py
colab exec -s $S --timeout 1200 --env LANGKAH=$LANGKAH --env SAMPEL=$SAMPEL -f $D/render_mesin.py
colab download -s $S /content/hasil.tar $D/hasil.tar
echo "HASIL DIAMBIL"
