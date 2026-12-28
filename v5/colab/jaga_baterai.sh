# Git Bash: bila baterai laptop hampir habis dan tidak mengisi, hentikan kendali render dengan rapi (SIGINT), sehingga mesin Colab dimatikan olehnya.
# Gambar yang sudah terunduh aman; yang belum terunduh dirender lagi nanti.
B=${1:-6}
while true; do
  read P S <<< $(powershell -NoProfile -Command '$b = Get-CimInstance Win32_Battery; "$($b.EstimatedChargeRemaining) $($b.BatteryStatus)"' | tr -d '\r')
  A=$(MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- pgrep -f "python3 .*final_kendali.py" < /dev/null | tr -d '\r' | tail -1)
  [ -z "$A" ] && { echo "RENDER SUDAH BERAKHIR, baterai $P%"; exit 0; }
  if [ "$S" = 1 ] && [ "${P:-100}" -le "$B" ]; then
    echo "$(date +%T) baterai $P%, mesin dimatikan"
    MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- kill -INT $A < /dev/null
    sleep 100
    MSYS_NO_PATHCONV=1 wsl -d Ubuntu -u root -- bash /mnt/c/Users/Iqbal/Documents/kic2026-trailer/v5/colab/cek_dns.sh < /dev/null 2>&1 | tr -d '\r' | cut -c1-140
    exit 0
  fi
  sleep 45
done
