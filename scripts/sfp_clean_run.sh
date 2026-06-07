#!/usr/bin/env bash
set -euo pipefail
source /home/streamadmin/ProyecStreaming/scripts/sfp_env.sh

if [[ $# -lt 1 ]]; then
  echo "Uso: $0 <run_name>"
  exit 1
fi

RUN="$1"

rm -rf "${DASH_DIR:?}/${RUN}"
rm -rf "${PUB_DIR:?}/${RUN}"

echo "OK: run ${RUN} limpiado."
