#!/usr/bin/env bash
# Root WSL: render ulang adegan film yang berubah. A100 dulu, L4 bila tidak ada. Mesin dimatikan sendiri setelah selesai.
export SESI=kicfin GPU="A100 L4" BAGIAN="kotak+tangkap+kenangan0+kenangan1+kenangan2+dinding+arena"
exec bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/final_root.sh 5
