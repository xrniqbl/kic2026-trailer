#!/usr/bin/env bash
# Hentikan hanya pratinjau milik sendiri dan pastikan mesin kic6 mati.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab; S=kic6; export HOME=/home/iqbal PATH=/home/iqbal/.local/bin:$PATH
H=$(pgrep -f "^bash .*/v5/colab/pratinjau.sh$"); echo "pratinjau.sh: ${H:-tidak berjalan}"
if [ -n "$H" ]; then
  X=$(pgrep -f "colab (new|exec|upload|download) .*$S"); echo "perintah colab: ${X:-tidak ada}"
  kill -TERM $H; sleep 1
  [ -n "$X" ] && kill -TERM $X 2>/dev/null
  for i in $(seq 1 25); do pgrep -f "^bash .*/v5/colab/pratinjau.sh$" > /dev/null || break; sleep 2; done
fi
echo "== sesi"; colab sessions 2>&1 | grep -vi http | cut -c1-160
if colab sessions 2>&1 | grep -q "\[$S\]"; then colab stop -s $S 2>&1 | grep -vi http | cut -c1-160; echo "== sesi setelah stop"; colab sessions 2>&1 | grep -vi http | cut -c1-160; fi
echo "== saldo"; colab usage 2>&1 | grep -vi http | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<akun>/g' | cut -c1-160
