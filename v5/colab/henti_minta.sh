#!/usr/bin/env bash
# Root WSL: hentikan pengulang minta.py HANYA saat tidak ada permintaan "colab new" yang berjalan, supaya tidak ada mesin yatim.
for i in $(seq 1 300); do
  if ! pgrep -f "colab new" > /dev/null; then
    P=$(pgrep -f "v5l/minta.py minta")
    [ -z "$P" ] && { echo "TIDAK ADA PENGULANG"; exit 0; }
    kill $P; sleep 1
    pgrep -f "v5l/minta.py minta" > /dev/null && echo "MASIH ADA" || echo "BERHENTI"
    exit 0
  fi
  sleep 1
done
echo "MASIH MEMINTA, TIDAK DIHENTIKAN"
