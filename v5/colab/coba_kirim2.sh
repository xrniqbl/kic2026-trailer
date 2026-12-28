#!/usr/bin/env bash
# Root: daftar mesin, lalu satu kiriman kecil ke kicfin bila hidup, untuk melihat pesan galat lengkap (token disamarkan).
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 150 colab "$@" < /dev/null 2>&1 | sed -E 's/[A-Za-z0-9._=-]{50,}/<token>/g'; }
O=$(c sessions); echo "$O" | cut -c1-160
echo "$O" | grep -q "\[kicfin\]" || { echo "mesin tidak ada"; exit; }
echo 'import os; print("FOLDER", os.path.isdir("/content/potongan"), len(os.listdir("/content/potongan")) if os.path.isdir("/content/potongan") else "")' > /tmp/lihat.py; chmod 644 /tmp/lihat.py
c exec -s kicfin --timeout 60 -f /tmp/lihat.py | tail -8 | cut -c1-300
time c upload -s kicfin $D/potongan/daftar.json /content/daftar_uji.json | tail -25 | cut -c1-300
