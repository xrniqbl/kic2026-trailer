#!/usr/bin/env bash
# Root: hentikan kendali kicfin (SIGTERM, penutup tidak berjalan), lalu tunggu permintaan sewa yang sedang berjalan selesai supaya tidak ada mesin yatim.
pkill -TERM -f "kic2026-trailer/v5/colab/final_kendali.py"; sleep 1
for i in $(seq 1 50); do pgrep -f "colab new -s kicfin" > /dev/null || break; sleep 5; done
pkill -TERM -f "kic2026-trailer/v5/colab/final_root.sh"; sleep 1
echo "sisa: $(pgrep -af 'final_kendali|final_root|colab new' | grep -v pgrep | cut -c1-90)"
