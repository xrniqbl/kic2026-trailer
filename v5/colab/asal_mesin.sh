#!/usr/bin/env bash
# Root, hanya membaca: endpoint mesin yang pernah dibuat CLI sesi kicfin hari ini. Token tidak ditampilkan.
grep -h '"session_created"\|session_terminated' /home/iqbal/.config/colab-cli/history/kicfin.jsonl | tail -6 | grep -oE '"(timestamp|ts|time)": *"[^"]*"|gpu-[a-z0-9-]+|session_(created|terminated)|"reason": *"[^"]*"' | tr '\n' ' '; echo
echo "proses: $(pgrep -af 'uji_jalan|final_kendali|colab new' | grep -v pgrep | cut -c1-90)"
