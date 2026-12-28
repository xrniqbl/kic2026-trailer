#!/usr/bin/env bash
# Hanya membaca: apakah login masih berlaku. Tidak menampilkan isi token.
date +%H:%M:%S
ls -la ~/.config/colab-cli/ | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<akun>/g'
echo "== sesi"; timeout 40 colab sessions < /dev/null 2>&1 | grep -v -i "http" | cut -c1-200 | tail -6
echo "== catatan unduhan"; grep -v -i "http" /tmp/at.txt | cut -c1-200 | tail -12
echo "== log"; grep -iE "refresh|invalid_grant|expired|RefreshError|unauthor|reauth| 401|keyring" ~/.config/colab-cli/colab.log | grep -v "Request Headers" | sed -E 's/(ya29|1\/\/)[A-Za-z0-9._-]+/<token>/g' | cut -c1-220 | tail -12
