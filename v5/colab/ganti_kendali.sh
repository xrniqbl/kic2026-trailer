#!/usr/bin/env bash
# Root: hentikan proses kendali kicfin saja. Dihentikan dengan SIGTERM, jadi bagian penutup yang mematikan mesin tidak ikut berjalan.
pkill -TERM -f "kic2026-trailer/v5/colab/final_kendali.py"; sleep 1; pkill -TERM -f "kic2026-trailer/v5/colab/final_root.sh"; sleep 2
echo "sisa: $(pgrep -af 'final_kendali|final_root' | grep -v pgrep | cut -c1-90)"
