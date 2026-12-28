#!/usr/bin/env bash
# Root: uji penggabung film di mesin kicfin tanpa mengganggu render.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 280 colab "$@" < /dev/null 2>&1 | grep -v http; }
for i in 1 2 3 4; do c exec -s kicfin --timeout 200 -f $D/uji_rakit_mulai.py | grep "UJI DIMULAI" && break; sleep 10; done
sleep 100
for i in 1 2 3 4 5; do O=$(c exec -s kicfin --timeout 200 -f $D/uji_rakit_lihat.py); echo "$O" | grep -q "UJI SELESAI" && break; sleep 15; done
echo "$O" | tail -25
c download -s kicfin /content/kirim/v5/uji/stills/sheet.jpg $D/uji_rakit.jpg | tail -1
