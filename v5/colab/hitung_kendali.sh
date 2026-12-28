#!/usr/bin/env bash
# Hanya membaca: jumlah proses kendali render atau penggabung yang hidup di WSL.
echo "KENDALI $(( $(pgrep -fc 'python3 .*[f]inal_kendali.py') + $(pgrep -fc 'python3 .*[f]inal_akhir.py') ))"
