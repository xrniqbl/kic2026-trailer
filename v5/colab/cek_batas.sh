#!/usr/bin/env bash
export PATH=$HOME/.local/bin:$PATH
colab exec --help 2>&1 | grep -i -A3 timeout
P=$(find $HOME/.local $HOME/.local/share/pipx -type d -path "*site-packages/colab*" -not -name "*.dist-info" 2>/dev/null | sort -u | head -3)
echo "$P"
grep -rn "timeout" $P --include=*.py | grep -v test | cut -c1-230 | head -45
