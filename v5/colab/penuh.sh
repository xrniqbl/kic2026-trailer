#!/usr/bin/env bash
# Render penuh di mesin kic5 yang sudah menyala, unduh tiap adegan, lalu matikan mesinnya apa pun yang terjadi.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
exec > $D/penuh.log 2>&1 < /dev/null; trap '' HUP
tutup() { echo "== tutup $(date +%H:%M:%S)"; colab stop -s $S; colab sessions; colab usage; echo "RENDER BERAKHIR $(date +%H:%M:%S)"; }
trap tutup EXIT
for a in tangkap intro panggung; do
  echo "== $a $(date +%H:%M:%S)"
  colab exec -s $S --timeout 900 --env ADEGAN=$a -f $D/adegan.py
  for c in 1 2 3 4; do
    colab download -s $S /content/penuh_$a.zip $D/penuh_$a.zip && python3 -m zipfile -t $D/penuh_$a.zip > /dev/null && { echo "TERAMBIL $a $(date +%H:%M:%S)"; break; }
    sleep 6
  done
done
