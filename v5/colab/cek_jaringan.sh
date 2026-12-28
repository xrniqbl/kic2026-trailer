#!/usr/bin/env bash
# Root: baca keadaan DNS dan jaringan WSL, proses kendali, lalu daftar mesin (diulang sampai server menjawab).
echo "proses: $(pgrep -af 'final_kendali|final_root|final_akhir' | grep -v pgrep | cut -c1-90 | tr '\n' ';')"
echo "resolv: $(grep nameserver /etc/resolv.conf | tr '\n' ' ')"; ls -la /etc/resolv.conf | cut -c1-120; grep -A3 network /etc/wsl.conf 2>/dev/null
for i in 1 2 3 4 5 6; do printf "%s dns %s | " "$(date +%S)" "$(getent hosts colab.research.google.com > /dev/null && echo ok || echo GAGAL)"; curl -s -o /dev/null -m 15 -w "http %{http_code} %{time_total}s\n" https://colab.research.google.com/; sleep 2; done
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 60 colab "$@" < /dev/null 2>&1; }
for i in $(seq 1 8); do O=$(c sessions); if echo "$O" | grep -qE "^\[|No active"; then echo "$O" | grep -E "^\[" | cut -c1-140; break; else echo "server tidak terjawab ($i)"; sleep 6; fi; done
c usage | grep -iE "balance|rate|assignments"
