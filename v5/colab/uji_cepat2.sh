#!/usr/bin/env bash
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; exec > $D/cepat2.log 2>&1 < /dev/null; trap '' HUP
for i in $(seq 1 60); do pgrep -f "uji_cepat\.sh" > /dev/null || break; sleep 5; done
colab exec -s kic5 --timeout 900 -f $D/cepat2.py
colab download -s kic5 /content/cepat2.zip $D/cepat2.zip; colab sessions; colab usage; echo "UJI CEPAT2 BERAKHIR $(date +%H:%M:%S)"
