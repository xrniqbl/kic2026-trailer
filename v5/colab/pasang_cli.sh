#!/usr/bin/env bash
# Pasang alat resmi Google Colab di Ubuntu (WSL).
export PATH="$HOME/.local/bin:$PATH"
curl -sS -m 20 -o /dev/null -w "pypi %{http_code}\n" https://pypi.org/simple/google-colab-cli/
curl -sS -m 20 -o /dev/null -w "colab %{http_code}\n" https://colab.research.google.com/
pipx install google-colab-cli 2>&1 | tail -4
colab version
for c in new upload download exec ssh usage run; do echo "=== $c"; colab $c --help 2>&1 | head -45; done
