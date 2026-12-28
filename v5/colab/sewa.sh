#!/usr/bin/env bash
# Sewa satu GPU untuk sesi kic5: G4, lalu L4, lalu T4. Sesi lain di akun ini tidak disentuh.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
echo "== sebelum"; colab sessions; colab usage
for g in G4 G4 L4 T4; do
  echo "== minta $g $(date +%H:%M:%S)"
  if colab new -s $S --gpu $g; then
    echo "DAPAT $g"
    if colab exec -s $S --timeout 900 -f $D/siapkan_mesin.py; then echo "MESIN OK"; else echo "PERSIAPAN GAGAL, mesin dimatikan"; colab stop -s $S; fi
    echo "== sesudah"; colab sessions; colab usage; exit 0
  fi
  sleep 8
done
echo "SEMUA GPU DITOLAK"; colab sessions; colab usage; exit 3
