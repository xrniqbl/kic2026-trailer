#!/usr/bin/env bash
# Hentikan hanya render hero milik sendiri; trap di hero.sh yang mematikan mesin kic5.
H=$(pgrep -f "^bash .*/v5/colab/hero.sh$"); echo "hero.sh: $H"
[ "$(echo $H | wc -w)" = 1 ] || { echo "tidak tepat satu, tidak dihentikan"; exit 1; }
X=$(pgrep -f "colab exec -s kic5 .*hero_mesin.py"); echo "exec: $X"
kill -TERM $H; [ -n "$X" ] && kill -TERM $X
for i in $(seq 1 25); do pgrep -f "^bash .*/v5/colab/hero.sh$" > /dev/null || break; sleep 2; done
echo "== sesi"; colab sessions 2>&1 | grep -vi http | cut -c1-160
echo "== saldo"; colab usage 2>&1 | grep -vi http | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<akun>/g' | cut -c1-200
