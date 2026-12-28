#!/usr/bin/env bash
# Root: satu kali minta A100 lewat CLI. Sesi lain di akun tidak dilepas; bila ditolak karena masih ada sesi aktif, hanya dilaporkan.
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && exit 9
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 60 colab "$@" < /dev/null 2>&1; }
runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 330 colab new -s kicfin --gpu A100 < /dev/null 2>&1 | tail -4 | cut -c1-300
c sessions
