#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x ./xray ]; then
  bash setup.sh
fi
UUID_VAL="${UUID:-}"
if [ -z "$UUID_VAL" ]; then
  UUID_VAL=$(cat /proc/sys/kernel/random/uuid)
  echo "UUID env not set; generated for this run: $UUID_VAL"
fi
sed "s/__UUID__/${UUID_VAL}/g" xray-config.template.json > xray-config.json
./xray run -c xray-config.json &
exec node server.js
