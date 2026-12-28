#!/usr/bin/env bash
# Jalankan perintah di Ubuntu (WSL) dengan DNS yang berfungsi. Pengaturan ini hilang sendiri saat Ubuntu dimatikan.
# Pakai dari Windows: wsl -d Ubuntu -u root -- bash <path>/ubuntu.sh <skrip> [argumen]
printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf
exec runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin bash "$@"
