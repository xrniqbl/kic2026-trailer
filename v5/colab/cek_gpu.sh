#!/usr/bin/env bash
# Hanya membaca: pilihan GPU, saldo, dan mesin yang sedang hidup.
export PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin HOME=/home/iqbal
colab new --help 2>&1 | head -45
echo "-----"; timeout 60 colab usage 2>&1
echo "-----"; timeout 60 colab sessions 2>&1
