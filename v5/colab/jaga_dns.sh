#!/usr/bin/env bash
# Dijalankan sebagai root di Ubuntu: pasang lagi DNS bila hilang, berhenti sendiri saat hero.sh sudah tidak berjalan.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
exec > $D/jaga_dns.log 2>&1 < /dev/null
echo "mulai $(date +%H:%M:%S)"; ls -la /etc/resolv.conf; cat /etc/resolv.conf
while pgrep -f "v5/colab/hero.sh$" > /dev/null; do
  grep -q '^nameserver 1.1.1.1' /etc/resolv.conf || { printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf; echo "DNS dipasang lagi $(date +%H:%M:%S)"; }
  sleep 5
done
echo "berhenti $(date +%H:%M:%S)"
