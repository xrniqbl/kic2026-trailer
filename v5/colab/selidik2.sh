#!/usr/bin/env bash
# Hanya membaca: catatan CLI di sekitar hilangnya mesin, lama tiap kiriman, dan cara CLI mengunggah.
G=/home/iqbal/.config/colab-cli/colab.log
echo "== sekitar 22:22"; grep -nE "2026-12-25 22:2[1-4]" $G | grep -viE "traceback" | tail -25 | cut -c1-260
echo "== sekitar 22:48"; grep -nE "2026-12-25 22:(48|49|50)" $G | tail -30 | cut -c1-260
P=$(ls -d /home/iqbal/.local/share/pipx/venvs/google-colab-cli/lib/python3*/site-packages/colab_cli)
echo "== unggah"; sed -n 1,140p $P/contents.py
grep -nE "def (upload|_upload)" -A45 $P/commands/*.py | cut -c1-170 | head -80
