#!/usr/bin/env bash
# Pipeline dos etapas: FFmpeg (un proceso) → 5 named pipes → Shaka Packager
set -euo pipefail
source /home/streamadmin/ProyecStreaming/scripts/sfp_env.sh

OUT_DASH="${DASH_DIR}/camera"
PIPE_DIR="/tmp/sfp_cam_pipes"
FFMPEG=/usr/bin/ffmpeg

cleanup() {
    echo "[camera] Limpiando procesos y pipes..."
    jobs -p | xargs -r kill 2>/dev/null || true
    sleep 1
    rm -rf "${PIPE_DIR}"
}
trap cleanup EXIT INT TERM

mkdir -p "${OUT_DASH}" "${PIPE_DIR}"
rm -f "${PIPE_DIR}"/*.pipe

mkfifo "${PIPE_DIR}/v720.pipe"
mkfifo "${PIPE_DIR}/v480.pipe"
mkfifo "${PIPE_DIR}/v360.pipe"
mkfifo "${PIPE_DIR}/v240.pipe"
mkfifo "${PIPE_DIR}/audio.pipe"

echo "[camera] Pipes creados"

# ── Etapa A: un solo FFmpeg, 4 video + 1 audio → pipes MPEGTS ───
${FFMPEG} -hide_banner -y \
  -f v4l2 -thread_queue_size 4096 -input_format mjpeg -framerate 30 -video_size 1280x720 -i /dev/video0 \
  -f alsa -thread_queue_size 4096 -use_wallclock_as_timestamps 1 -i hw:1,0 \
  \
  -filter_complex \
    "[0:v]setsar=1,setpts=PTS-STARTPTS,split=4[v1][v2][v3][v4]; \
     [v1]scale=1280:720:force_divisible_by=2,setsar=1[v720]; \
     [v2]scale=854:480:force_divisible_by=2,setsar=1[v480]; \
     [v3]scale=640:360:force_divisible_by=2,setsar=1[v360]; \
     [v4]scale=426:240:force_divisible_by=2,setsar=1[v240]; \
     [1:a]aresample=48000,asetpts=PTS-STARTPTS[aout]" \
  \
  -map "[v720]"  -c:v libx264 -preset ultrafast -tune zerolatency \
                 -profile:v baseline -level 3.1 \
                 -b:v 2000k -maxrate 2000k -bufsize 1000k \
                 -g 30 -keyint_min 30 -sc_threshold 0 -pix_fmt yuv420p \
                 -f mpegts "${PIPE_DIR}/v720.pipe" \
  -map "[v480]"  -c:v libx264 -preset ultrafast -tune zerolatency \
                 -profile:v baseline -level 3.1 \
                 -b:v 1000k -maxrate 1000k -bufsize 500k \
                 -g 30 -keyint_min 30 -sc_threshold 0 -pix_fmt yuv420p \
                 -f mpegts "${PIPE_DIR}/v480.pipe" \
  -map "[v360]"  -c:v libx264 -preset ultrafast -tune zerolatency \
                 -profile:v baseline -level 3.0 \
                 -b:v 500k -maxrate 500k -bufsize 250k \
                 -g 30 -keyint_min 30 -sc_threshold 0 -pix_fmt yuv420p \
                 -f mpegts "${PIPE_DIR}/v360.pipe" \
  -map "[v240]"  -c:v libx264 -preset ultrafast -tune zerolatency \
                 -profile:v baseline -level 2.1 \
                 -b:v 250k -maxrate 250k -bufsize 125k \
                 -g 30 -keyint_min 30 -sc_threshold 0 -pix_fmt yuv420p \
                 -f mpegts "${PIPE_DIR}/v240.pipe" \
  -map "[aout]"  -c:a aac -b:a 128k -ac 2 -ar 48000 \
                 -f mpegts "${PIPE_DIR}/audio.pipe" \
  &

FFMPEG_PID=$!
echo "[camera] FFmpeg PID: ${FFMPEG_PID}"
sleep 3

# ── Etapa B: Shaka Packager ──────────────────────────────
shaka-packager \
  "input=${PIPE_DIR}/v720.pipe,stream=video,bandwidth=2000000,output=${OUT_DASH}/v720_init.mp4,segment_template=${OUT_DASH}/v720_\$Number%05d\$.m4s" \
  "input=${PIPE_DIR}/v480.pipe,stream=video,bandwidth=1000000,output=${OUT_DASH}/v480_init.mp4,segment_template=${OUT_DASH}/v480_\$Number%05d\$.m4s" \
  "input=${PIPE_DIR}/v360.pipe,stream=video,bandwidth=500000,output=${OUT_DASH}/v360_init.mp4,segment_template=${OUT_DASH}/v360_\$Number%05d\$.m4s" \
  "input=${PIPE_DIR}/v240.pipe,stream=video,bandwidth=250000,output=${OUT_DASH}/v240_init.mp4,segment_template=${OUT_DASH}/v240_\$Number%05d\$.m4s" \
  "input=${PIPE_DIR}/audio.pipe,stream=audio,bandwidth=128000,output=${OUT_DASH}/audio_init.mp4,segment_template=${OUT_DASH}/audio_\$Number%05d\$.m4s" \
  --segment_duration 1 \
  --fragment_duration 1 \
  --time_shift_buffer_depth 30 \
  --suggested_presentation_delay 2 \
  --minimum_update_period 1 \
  --mpd_output "${OUT_DASH}/camera.mpd" \
  &

SHAKA_PID=$!
echo "[camera] Shaka PID: ${SHAKA_PID}"

wait -n ${FFMPEG_PID} ${SHAKA_PID}
echo "[camera] Pipeline terminado."
