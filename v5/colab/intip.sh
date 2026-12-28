#!/usr/bin/env bash
# Hanya membaca keadaan mesin kic5 dan proses kiriman di laptop.
pgrep -af "kirim_uji|colab (upload|exec|download)" | cut -c1-150
colab status -s kic5 < /dev/null; colab ls -s kic5 /content < /dev/null; colab usage < /dev/null
tail -5 ~/.config/colab-cli/colab.log | cut -c1-200
