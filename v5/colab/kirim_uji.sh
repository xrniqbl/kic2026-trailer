#!/usr/bin/env bash
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic5; trap '' HUP
for i in $(seq 1 60); do colab status -s $S < /dev/null 2>&1 | grep -q "BUSY" || break; sleep 8; done
echo "== kirim $(date +%H:%M:%S)"; colab upload -s $S $D/kirim.zip /content/kirim.zip < /dev/null || exit 4
echo "== render $(date +%H:%M:%S)"; colab exec -s $S --timeout 1500 -f $D/uji_gpu.py < /dev/null
colab download -s $S /content/uji.zip $D/uji.zip < /dev/null
echo "UJI TERAMBIL $(date +%H:%M:%S)"; colab usage
