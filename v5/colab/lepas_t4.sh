#!/usr/bin/env bash
# Root: hentikan kendali kicfin, unduh semua gambar yang sudah jadi, lalu lepas mesinnya. Mesin hanya dilepas bila unduhan utuh.
if [ -z "$DNS_SENDIRI" ]; then exec env DNS_SENDIRI=1 unshare -m --propagation private bash "$0" "$@"; fi
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
M="$(dirname "$(readlink -f /etc/resolv.conf)")"; Q=$(mktemp -d /tmp/dns_kic.XXXX); chmod 755 $Q
[ "$M" = /etc ] && exit 9
for n in resolv.conf stub-resolv.conf; do printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\noptions timeout:3 attempts:4\n' > $Q/$n; chmod 644 $Q/$n; done
mount --bind $Q "$M"
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 200 colab "$@" < /dev/null 2>&1; }
pkill -f "kic2026-trailer/v5/colab/final_kendali.py"; sleep 1; pkill -f "kic2026-trailer/v5/colab/final_root.sh"; sleep 2
for i in 1 2 3; do
  O=$(c exec -s kicfin --timeout 120 -f $D/bungkus_sisa.py); echo "$O" | grep SISA
  B=$(echo "$O" | sed -n 's/^SISA [0-9]* \([0-9]*\).*/\1/p' | tail -1)
  c download -s kicfin /content/sisa.zip $D/sisa.zip | tail -1 | cut -c1-150
  [ -n "$B" ] && [ "$(stat -c %s $D/sisa.zip 2>/dev/null)" = "$B" ] && OK=1 && break
  sleep 5
done
[ "$OK" = 1 ] || { echo "UNDUHAN TIDAK UTUH, mesin dibiarkan"; exit 1; }
for i in 1 2 3 4 5; do
  L=$(c sessions); echo "$L" | grep -q "No active" && { echo "TERBUKTI LEPAS"; break; }
  c stop -s kicfin | tail -1 | cut -c1-150; sleep 5
done
c usage | grep -iE "balance|assignments"
