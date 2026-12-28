#!/usr/bin/env bash
timeout 25 colab usage < /dev/null 2>&1 | cut -c1-400 | head -30
ls -la ~/.config/colab-cli 2>/dev/null
