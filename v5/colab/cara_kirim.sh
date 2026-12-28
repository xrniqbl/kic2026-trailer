#!/usr/bin/env bash
P=$(find ~/.local/share/pipx/venvs/google-colab-cli -type d -name colab_cli | head -1)
grep -n -iE "def |chunk|base64|timeout|size" $P/contents.py | head -50
