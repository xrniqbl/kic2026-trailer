#!/usr/bin/env bash
P=$(find ~/.local/share/pipx/venvs/google-colab-cli -type d -name "colab_cli" | head -1); echo "$P"; ls "$P"
grep -rn -iE "keyring|token\.json|token_path|fallback" "$P" --include=*.py | cut -c1-220 | head -50
