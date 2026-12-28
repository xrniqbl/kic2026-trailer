#!/usr/bin/env bash
# Root WSL, hanya membaca: apa yang sedang dikirim ke mesin, dan apakah mesin menjawab lewat jalur berkas.
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && exit 9
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 40 colab "$@" < /dev/null 2>&1; }
echo "PERINTAH: $(head -c 300 /tmp/uji_kicfin.py | tr '\n' ' ')"
c --help | grep -iE "^│ +(ls|files|status|restart|interrupt|logs|exec|upload|download|stop|sessions)" | cut -c1-110
echo "--- berkas di mesin"; c ls -s kicfin /content | cut -c1-140 | head -30
echo "--- hasil"; c ls -s kicfin /content/uji2 | cut -c1-140 | head -14
echo "--- log"; c ls -s kicfin /content/log | cut -c1-140 | head -14
