#!/usr/bin/env bash
# Uji: apakah berkas bisa dikirim ke kic5 selagi render berjalan.
D=/mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab
timeout 60 colab upload -s kic5 $D/pinus.py /content/coba_kirim.txt; echo "kode $?"
