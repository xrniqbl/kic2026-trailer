#!/usr/bin/env bash
# Hanya membaca daftar mesin yang hidup.
export PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin HOME=/home/iqbal
timeout 60 colab sessions < /dev/null 2>&1 | tail -5
