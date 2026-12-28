#!/usr/bin/env bash
# Root: hentikan hanya kendali uji milik proyek ini, tunggu permintaan sewa yang sedang berjalan selesai supaya tidak ada mesin yatim.
pkill -TERM -f "kic2026-trailer/v5/colab/uji_jalan.py"; sleep 1
for i in $(seq 1 14); do pgrep -f "colab new -s kicfin" > /dev/null || break; sleep 5; done
echo "sisa: $(pgrep -af 'uji_jalan|final_kendali|colab new' | grep -v pgrep | cut -c1-100)"
