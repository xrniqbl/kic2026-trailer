#!/usr/bin/env bash
# Kirim potongan tambahan ke kic5 selagi render berjalan, lalu uji unduhan berkas besar.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5
exec > $D/kirim_tambahan.log 2>&1 < /dev/null
for f in $D/tambahan/t[0-9]* $D/tambahan/tambahan.json; do
  b=$(basename $f); ok=0
  for c in 1 2 3 4 5; do
    if timeout 120 colab upload -s $S $f /content/potongan/$b > /tmp/kt.txt 2>&1 && ! grep -qi failed /tmp/kt.txt; then ok=1; break; fi
    sleep 4
  done
  [ $ok = 1 ] && echo "terkirim $b" || { echo "GAGAL $b"; tail -2 /tmp/kt.txt; exit 1; }
done
echo "KIRIM LENGKAP $(date +%H:%M:%S)"
timeout 400 colab download -s $S /content/kirim.zip /tmp/uji_unduh.zip; echo "kode unduh $? $(date +%H:%M:%S)"
sha256sum /tmp/uji_unduh.zip $D/kirim.zip; rm -f /tmp/uji_unduh.zip
echo SELESAI
