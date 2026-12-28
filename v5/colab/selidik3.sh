#!/usr/bin/env bash
# Hanya membaca: perintah CLI yang tersedia, dan apakah sesi yang dibuka dari browser bisa dipakai. Token tidak dibaca atau ditampilkan.
c() { runuser -u iqbal -- env HOME=/home/iqbal PATH=/home/iqbal/.local/bin:/usr/local/bin:/usr/bin:/bin timeout 60 colab "$@" < /dev/null 2>&1; }
c --help | cut -c1-130 | head -50
P=$(ls -d /home/iqbal/.local/share/pipx/venvs/google-colab-cli/lib/python3*/site-packages/colab_cli)
grep -niE "attach|adopt|connect|existing|orphan|untracked|prune" $P/commands/session.py $P/state.py $P/common.py $P/SKILL.md | sed "s#$P/##" | cut -c1-170 | head -50
