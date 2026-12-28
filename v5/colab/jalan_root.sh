#!/usr/bin/env bash
# Root di Ubuntu: jalankan skrip kendali dengan daftar DNS sendiri. Berlaku hanya untuk proses ini (mount namespace); pengaturan WSL tidak diubah.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && { echo "resolv.conf bukan tautan, ikatan folder dibatalkan" >> $D/final.log; exit 9; }
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1
nameserver 8.8.8.8
options timeout:3 attempts:4
' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin PYTHONUNBUFFERED=1 SESI="${SESI:-kicfin}" BAGIAN="$BAGIAN" GPU="${GPU:-A100 G4 L4 T4+ T4}" python3 $D/${SKRIP:-siapkan_saja.py} "$@" 2>&1 | tee -a $D/final.log; exit ${PIPESTATUS[0]}
