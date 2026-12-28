#!/usr/bin/env bash
# Root: hentikan hanya kendali sesi kicfin2 (dikenali dari variabel SESI pada prosesnya). Kendali kicfin dibiarkan.
for p in $(pgrep -f 'final_kendali.py|final_root.sh|colab new -s kicfin2'); do
  if tr '\0' '\n' < /proc/$p/environ 2>/dev/null | grep -qx 'SESI=kicfin2'; then echo "henti $p $(tr '\0' ' ' < /proc/$p/cmdline | cut -c1-80)"; kill $p; fi
done
sleep 3
for p in $(pgrep -f 'final_kendali.py|colab'); do echo "tersisa $p $(tr '\0' '\n' < /proc/$p/environ 2>/dev/null | grep '^SESI=') $(tr '\0' ' ' < /proc/$p/cmdline | cut -c1-90)"; done
