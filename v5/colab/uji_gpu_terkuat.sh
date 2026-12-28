#!/usr/bin/env bash
# Root di Ubuntu: coba sewa GPU dari yang terkuat di sesi kicuji. Yang berhasil hanya dibaca datanya lalu langsung dimatikan.
S=kicuji; D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
( while :; do grep -q '^nameserver 1.1.1.1' /etc/resolv.conf || printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf; sleep 3; done ) &
DNS=$!
c() { T=$1; shift; runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout $T colab "$@" < /dev/null 2>&1; }
hidup() { c 60 sessions | grep -q "\[$S\]"; }
akhir() {
  for i in 1 2 3 4; do hidup && c 90 stop -s $S > /dev/null; sleep 3; done
  echo "== sesi akhir"; c 60 sessions | cut -c1-160; c 60 usage | grep -iE "balance|rate|assignments"; kill $DNS
}
trap akhir EXIT
sleep 2
for g in H100 A100 G4 L4; do
  for n in 1 2; do
    echo "== $g percobaan $n $(date +%H:%M:%S)"
    O=$(c 280 new -s $S --gpu $g)
    if hidup; then
      echo "DAPAT $g"; c 150 exec -s $S -f $D/baca_gpu.py | tail -4; c 60 usage | grep -iE "rate"; c 90 stop -s $S | tail -1; break
    fi
    echo "TIDAK DAPAT $g: $(echo "$O" | tr '\n' ' ' | sed 's/  */ /g' | cut -c1-330)"
    sleep 8
  done
done
