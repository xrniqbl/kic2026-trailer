#!/usr/bin/env bash
# Root WSL, hanya membaca: apa yang sedang dikirim ke mesin, dan apakah mesin menjawab lewat jalur berkas.
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && exit 9
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 40 colab "$@" < /dev/null 2>&1; }
for d in kotak tangkap kenangan0 kenangan1; do echo "$d: $(c ls -s kicfin /content/final/$d | grep -c jpg)"; done
echo "unduh:"; c ls -s kicfin /content/unduh | tail -5 | cut -c1-120
c download -s kicfin /content/kerja.log /tmp/kerja_lihat.log > /dev/null; tail -8 /tmp/kerja_lihat.log | cut -c1-200
c download -s kicfin /content/final_kotak.log /tmp/kotak_lihat.log > /dev/null; echo "--- log kotak"; grep -E "rror|Saved|DONE|Traceback" /tmp/kotak_lihat.log | tail -6 | cut -c1-220
