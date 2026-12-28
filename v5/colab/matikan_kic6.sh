#!/usr/bin/env bash
# Root di Ubuntu: jaga DNS sebentar, matikan mesin kic6 milik pratinjau, lalu buktikan lewat daftar sesi. Sesi lain tidak disentuh.
S=kic6
( while :; do grep -q '^nameserver 1.1.1.1' /etc/resolv.conf || printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf; sleep 3; done ) &
DNS=$!
trap "kill $DNS" EXIT
sleep 2
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 90 colab "$@" < /dev/null 2>&1; }
for i in 1 2 3 4 5; do
  L=$(c sessions)
  echo "== percobaan $i $(date +%H:%M:%S)"; echo "$L" | cut -c1-160
  if echo "$L" | grep -qiE "error|resolve"; then sleep 5; continue; fi
  if ! echo "$L" | grep -q "\[$S\]"; then echo "TERBUKTI MATI $S"; break; fi
  c stop -s $S | cut -c1-200
  sleep 4
done
echo "== saldo"; c usage | grep -iE "balance|rate|assignments"
