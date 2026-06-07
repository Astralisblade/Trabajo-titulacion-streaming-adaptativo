#!/usr/bin/env bash
set -euo pipefail
source /home/streamadmin/ProyecStreaming/scripts/sfp_env.sh

if [[ $# -lt 2 ]]; then
  echo "Uso: $0 <run_name> <input_mp4_relativo_a_source>"
  echo "Ejemplo: $0 run01 baseline/video.mp4"
  exit 1
fi

RUN="$1"
INPUT_REL="$2"

INPUT="${SRC_DIR}/${INPUT_REL}"
OUT_DASH="${DASH_DIR}/${RUN}"
OUT_PUB="${PUB_DIR}/${RUN}"

# Validaciones
[[ -f "${INPUT}" ]] || { echo "ERROR: No existe el archivo: ${INPUT}"; exit 1; }
[[ -x "${FFMPEG}" ]] || { echo "ERROR: FFmpeg no encontrado en ${FFMPEG}"; exit 1; }

# Preparar carpetas (no sobrescribir accidentalmente)
mkdir -p "${OUT_DASH}"
mkdir -p "${OUT_PUB}"

# Para repetibilidad: cada run se genera en su propia carpeta
MPD_NAME="stream.mpd"

# Codificación H.264 + DASH VOD
# - No live, todo preprocesado
# - segment_duration fija para repetibilidad
# - use_template/use_timeline para dash.js
"${FFMPEG}" -hide_banner -y \
  -i "${INPUT}" \
  -map 0:v:0 -map 0:a:0? \
  -c:v libx264 -profile:v main -preset veryfast -crf 20 \
  -g 240 -keyint_min 240 -sc_threshold 0 \
  -force_key_frames "expr:gte(t,n_forced*4)" \
  -c:a aac -b:a 128k -ac 2 \
  -f dash \
  -seg_duration 4 \
  -use_template 1 -use_timeline 1 \
  -init_seg_name "init-\$RepresentationID\$.mp4" \
  -media_seg_name "chunk-\$RepresentationID\$-\$Number%05d\$.m4s" \
  "${OUT_DASH}/${MPD_NAME}"

# Publicar a Nginx (copia limpia)
rm -rf "${OUT_PUB:?}/"*
cp -a "${OUT_DASH}/." "${OUT_PUB}/"

# Permisos para Nginx
chown -R www-data:www-data "${OUT_PUB}"
chmod -R 755 "${OUT_PUB}"

echo "OK: DASH generado y publicado."
echo "MPD: ${OUT_PUB}/${MPD_NAME}"
echo "URL (desde el servidor): http://localhost/${RUN}/${MPD_NAME}"
