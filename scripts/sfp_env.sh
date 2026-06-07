#!/usr/bin/env bash
set -euo pipefail

LAB_ROOT="/home/streamadmin/ProyecStreaming"

SRC_DIR="${LAB_ROOT}/source"
DASH_DIR="${LAB_ROOT}/dash"
PUB_DIR="${LAB_ROOT}/nginx"
LOG_DIR="${LAB_ROOT}/logs"

# ffmpeg 4.4.6 (instalado en /opt según la fase anterior)
FFMPEG="/opt/ffmpeg-4.4.6/bin/ffmpeg"
FFPROBE="/opt/ffmpeg-4.4.6/bin/ffprobe"
