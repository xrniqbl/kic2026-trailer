#!/usr/bin/env bash
# Minta GPU sampai dapat (G4, L4, T4 bergiliran), paling lama sekitar 40 menit. Satu mesin saja, sesi kic5.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
trap '' HUP
for i in $(seq 1 14); do
  for g in G4 L4 T4; do
    echo "== minta $g putaran $i $(date +%H:%M:%S)"
    if colab new -s $S --gpu $g < /dev/null; then
      echo "DAPAT $g"
      if colab exec -s $S --timeout 900 -f $D/siapkan_mesin.py < /dev/null; then echo "MESIN OK"; else echo "PERSIAPAN GAGAL, mesin dimatikan"; colab stop -s $S; fi
      colab sessions; colab usage; echo "SEWA SELESAI"; exit 0
    fi
    sleep 5
  done
  sleep 60
done
echo "SEMUA GPU TIDAK TERSEDIA"; colab sessions; colab usage; exit 3
