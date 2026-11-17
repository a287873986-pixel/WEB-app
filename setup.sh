#!/bin/bash
# Build step: fetch the gateway binary if it is not already present.
set -e
cd "$(dirname "$0")"
if [ ! -x ./xray ]; then
  echo "downloading gateway binary..."
  curl -L -o xray.zip https://github.com/XTLS/Xray-core/releases/latest/download/Xray-linux-64.zip
  if command -v unzip >/dev/null 2>&1; then
    unzip -o xray.zip xray geoip.dat geosite.dat
  else
    python3 -c "import zipfile; zipfile.ZipFile('xray.zip').extractall('.')"
  fi
  chmod +x ./xray
  rm -f xray.zip
fi
echo "build done"
