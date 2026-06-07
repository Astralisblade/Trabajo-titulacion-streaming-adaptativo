#!/usr/bin/env bash
set -euo pipefail
source /home/streamadmin/ProyecStreaming/scripts/sfp_env.sh

INPUT="${SRC_DIR}/live/re4remake.mp4"
OUT_DASH="${DASH_DIR}/live"
OUT_PUB="${PUB_DIR}/live"

[[ -f "${INPUT}" ]] || { echo "ERROR: No existe ${INPUT}"; exit 1; }
[[ -x "${FFMPEG}" ]] || { echo "ERROR: FFmpeg no encontrado en ${FFMPEG}"; exit 1; }

mkdir -p "${OUT_DASH}" "${OUT_PUB}"

# Ladder de calidades (misma que VOD multi)
FILTER='[0:v]split=4[v1][v2][v3][v4];[v1]scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1[v1080];[v2]scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1[v720];[v3]scale=960:540:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=960:540:(ow-iw)/2:(oh-ih)/2,setsar=1[v540];[v4]scale=640:360:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=640:360:(ow-iw)/2:(oh-ih)/2,setsar=1[v360]'

"${FFMPEG}" -hide_banner -y \
  -stream_loop -1 -re -i "${INPUT}" \
  -filter_complex "${FILTER}" \
  \
  -map "[v1080]" -c:v:0 libx264 -profile:v:0 main -preset:v:0 veryfast -b:v:0 5000k -maxrate:v:0 5000k -bufsize:v:0 2M \
  -map "[v720]"  -c:v:1 libx264 -profile:v:1 main -preset:v:1 veryfast -b:v:1 3000k -maxrate:v:1 3000k -bufsize:v:1 2M \
  -map "[v540]"  -c:v:2 libx264 -profile:v:2 main -preset:v:2 veryfast -b:v:2 1800k -maxrate:v:2 1800k -bufsize:v:2 1500k \
  -map "[v360]"  -c:v:3 libx264 -profile:v:3 main -preset:v:3 veryfast -b:v:3 800k  -maxrate:v:3 800k  -bufsize:v:3 1M \
  \
  -map 0:a:0? -c:a aac -b:a 128k -ac 2 \
  \
  -g 48 -keyint_min 48 -sc_threshold 0 \
  -pix_fmt yuv420p \
  \
  -f dash \
  -seg_duration 4 \
  -use_template 1 -use_timeline 0 \
  -window_size 6 \
  -extra_window_size 3 \
  -min_playback_rate 1 \
  -remove_at_exit 1 \
  -adaptation_sets "id=0,streams=0,1,2,3 id=1,streams=4" \
  -init_seg_name "init-\$RepresentationID\$.mp4" \
  -media_seg_name "chunk-\$RepresentationID\$-\$Number%05d\$.m4s" \
  "${OUT_DASH}/live.mpd"
