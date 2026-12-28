#!/usr/bin/env bash
# Root: hentikan hanya kendali render milik proyek ini, lalu tampilkan cara CLI mengirim berkas.
pkill -f "kic2026-trailer/v5/colab/final_kendali.py"; sleep 1; pkill -f "kic2026-trailer/v5/colab/final_root.sh"; pkill -f "colab new -s kicfin"; sleep 2
echo "sisa: $(pgrep -af 'final_kendali|final_root|colab new' | grep -v pgrep | cut -c1-100)"
P=$(ls -d /home/iqbal/.local/share/pipx/venvs/google-colab-cli/lib/python3*/site-packages/colab_cli)
grep -rn "Upload failed\|not found: " $P --include=*.py | cut -c1-200
F=$(grep -rln "Upload failed" $P --include=*.py | head -1); N=$(grep -n "Upload failed" $F | head -1 | cut -d: -f1); sed -n "$((N-45)),$((N+4))p" $F
grep -rn "def upload" -A32 $P/contents.py 2>/dev/null | head -50
