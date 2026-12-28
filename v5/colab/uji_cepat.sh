#!/usr/bin/env bash
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; exec > $D/cepat.log 2>&1 < /dev/null; trap '' HUP
colab exec -s kic5 --timeout 900 -f $D/cepat.py
colab download -s kic5 /content/cepat.zip $D/cepat.zip; colab usage; echo "UJI CEPAT BERAKHIR $(date +%H:%M:%S)"
