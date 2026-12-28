#!/usr/bin/env bash
pgrep -af kirim.sh | cut -c1-120
grep -E "assign|TooMany|denylist|412|precondition|Outcome|outcome" ~/.config/colab-cli/colab.log | grep -v "Request Headers" | cut -c1-260 | tail -14
