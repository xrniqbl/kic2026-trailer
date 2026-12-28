#!/usr/bin/env bash
# Hentikan hanya proses penyewaan milik skrip ini yang tertinggal.
echo "== sebelum"; pgrep -af "sewa(_gpu)?\.sh|kirim\.sh|colab new" | cut -c1-150
pkill -f "colab/sewa(_gpu)?\.sh"; pkill -f "colab/kirim\.sh"; pkill -f "colab new -s kic5"; sleep 2
echo "== sesudah"; pgrep -af "sewa(_gpu)?\.sh|kirim\.sh|colab new" | cut -c1-150
colab sessions; colab usage
