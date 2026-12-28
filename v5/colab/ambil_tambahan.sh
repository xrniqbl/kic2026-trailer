#!/usr/bin/env bash
# Ambil arena dan ending begitu zip-nya jadi, periksa isinya, lalu beri tanda supaya mesin boleh dimatikan.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
exec > $D/ambil_tambahan.log 2>&1 < /dev/null; trap '' HUP
colab upload -s $S $D/../aset/kartu.jpg /content/kartu_baru.jpg
for z in arena akhir_0 akhir_1; do
  while :; do
    if timeout 900 colab download -s $S /content/penuh_$z.zip $D/penuh_$z.zip > /tmp/at.txt 2>&1 && python3 -m zipfile -t $D/penuh_$z.zip > /dev/null 2>&1; then echo "TERAMBIL $z $(date +%H:%M:%S)"; break; fi
    grep -q "RENDER BERAKHIR" $D/penuh.log && { echo "MESIN SUDAH MATI, $z belum ada"; exit 1; }
    sleep 45
  done
done
echo ok > /tmp/diambil.txt; colab upload -s $S /tmp/diambil.txt /content/diambil.txt; echo "SEMUA TERAMBIL $(date +%H:%M:%S)"
