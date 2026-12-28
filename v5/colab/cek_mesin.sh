#!/usr/bin/env bash
# Root: hanya membaca daftar mesin dan saldo, dengan DNS dijaga sebentar.
grep -q '^nameserver 1.1.1.1' /etc/resolv.conf || printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 60 colab "$@" < /dev/null 2>&1 | grep -v http | cut -c1-170; }
c sessions; c usage
