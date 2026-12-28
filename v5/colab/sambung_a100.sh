#!/usr/bin/env bash
# Root: daftar mesin dan saldo, dengan DNS sendiri (hanya untuk proses ini). Hanya membaca.
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && exit 9
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 60 colab "$@" < /dev/null 2>&1; }
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/bin:/bin timeout 60 /home/iqbal/.local/share/pipx/venvs/google-colab-cli/bin/python $D/sambung_a100.py < /dev/null 2>&1 | tail -3
c sessions
c exec -s kicfin --timeout 60 -f $D/cek_a100.py
