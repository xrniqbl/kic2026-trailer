#!/usr/bin/env bash
# Root: daftar mesin dan saldo, dengan DNS sendiri (hanya untuk proses ini). Hanya membaca.
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && exit 9
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 60 colab "$@" < /dev/null 2>&1; }
for i in 1 2 3 4; do O=$(c sessions); if echo "$O" | grep -qE "^\[|No active"; then echo "$O" | cut -c1-140; break; fi; echo "belum terjawab $i: $(echo "$O" | tail -1 | cut -c1-120)"; sleep 5; done
c usage | grep -iE "balance|rate|assignments"
