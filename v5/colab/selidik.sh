#!/usr/bin/env bash
# Hanya membaca: proses colab yang hidup, catatan CLI, dan cara CLI menjaga sesi tetap hidup.
echo "== proses"; ps -eo pid,ppid,lstart,etimes,args | grep -iE "colab|final_" | grep -vE "grep|selidik" | cut -c1-170
P=$(ls -d /home/iqbal/.local/share/pipx/venvs/google-colab-cli/lib/python3*/site-packages/colab_cli)
echo "== berkas"; ls $P | tr '\n' ' '; echo; ls -la --time-style=full-iso /home/iqbal/.config/colab* /home/iqbal/.colab* /home/iqbal/.cache/colab* 2>/dev/null | cut -c1-140 | head -40
echo "== jaga hidup"; grep -rniE "keep.?alive|idle|heartbeat|Popen|start_new_session" $P --include=*.py | cut -c1-210 | head -50
echo "== log"; find /home/iqbal -path '*pipx*' -prune -o \( -name '*.log' -o -name '*.jsonl' \) -mmin -200 -print 2>/dev/null | head -20
