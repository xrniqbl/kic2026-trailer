#!/usr/bin/env bash
# Git Bash: render close-up kepala Garuda di sesi Colab terpisah (kicfin2), tidak mengganggu render film di kicfin.
D=/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- env SESI=kicfin2 BAGIAN= GPU="L4" \
  bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/v5l_root.sh tugas_sewa /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/uji/tugas/kepala.json \
  < /dev/null 2>&1 | tr -d '\r' | sed -E 's/[A-Za-z0-9._-]{70,}/<token>/g' | cut -c1-230 | tail -20
