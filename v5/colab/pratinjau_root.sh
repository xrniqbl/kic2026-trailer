#!/usr/bin/env bash
# Root di Ubuntu: jaga DNS selama render berjalan, lalu jalankan pratinjau.sh sebagai pengguna iqbal.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
( while :; do grep -q '^nameserver 1.1.1.1' /etc/resolv.conf || printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf; sleep 5; done ) &
DNS=$!
trap "kill $DNS" EXIT
sleep 1
runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin LEBAR=${1:-1280} SAMPEL=${2:-16} bash $D/pratinjau.sh
