#!/usr/bin/env python3
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import subprocess, os, glob, signal, json, shutil

app = Flask(__name__)
CORS(app)

# ── Rutas base ──────────────────────────────────────────
BASE    = "/home/streamadmin/ProyecStreaming"
SRC     = f"{BASE}/source"
DASH    = f"{BASE}/dash"
PUB     = f"{BASE}/nginx"
LOGS    = f"{BASE}/logs"
REC     = f"{BASE}/recordings"
SCRIPTS = f"{BASE}/scripts"
FFMPEG  = "/opt/ffmpeg-4.4.6/bin/ffmpeg"
FFMPEG_SYS = "/usr/bin/ffmpeg"

# PIDs
PID_LIVE_FILE   = "/tmp/sfp_live_file.pid"
PID_LIVE_CAM    = "/tmp/sfp_live_cam.pid"

# ── Helpers ─────────────────────────────────────────────
def get_pid(pid_file):
    try:
        with open(pid_file) as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
        return pid
    except:
        return None

def kill_pid(pid_file):
    pid = get_pid(pid_file)
    if pid:
        try:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
        except:
            pass
        # Matar ffmpeg y shaka huérfanos explícitamente
        subprocess.run(["pkill", "-f", "sfp_live_camera.sh"], capture_output=True)
        subprocess.run(["pkill", "-f", "shaka-packager"], capture_output=True)
        subprocess.run(["pkill", "-9", "-f", "ffmpeg.*v4l2"], capture_output=True)
        try:
            os.remove(pid_file)
        except:
            pass

def save_pid(pid_file, pid):
    with open(pid_file, "w") as f:
        f.write(str(pid))

def update_catalog():
    items = []
    # VOD publicados
    for mpd in sorted(glob.glob(f"{PUB}/*/stream.mpd")):
        run = os.path.basename(os.path.dirname(mpd))
        if run in ("live", "camera"):
            continue
        items.append({
            "id": run,
            "title": run.replace("_", " ").title(),
            "mpd": f"/{run}/stream.mpd",
            "type": "vod"
        })
    # Live archivo
    if os.path.exists(f"{PUB}/live/live.mpd"):
        items.append({
            "id": "live",
            "title": "Live Stream",
            "mpd": "/live/live.mpd",
            "type": "live"
        })
    # Live cámara
    if os.path.exists(f"{PUB}/camera/camera.mpd"):
        items.append({
            "id": "camera",
            "title": "Live Cámara",
            "mpd": "/camera/camera.mpd",
            "type": "camera"
        })
    catalog = {"items": items}
    with open(f"{PUB}/catalog.json", "w") as f:
        json.dump(catalog, f, indent=2)

# ── Estado general ───────────────────────────────────────
@app.route("/api/status")
def status():
    videos = [os.path.basename(f)
              for f in glob.glob(f"{SRC}/real/**/*.mp4", recursive=True)]
    live_videos = [os.path.basename(f)
                   for f in glob.glob(f"{SRC}/live/*.mp4")]
    vods = []
    for mpd in sorted(glob.glob(f"{PUB}/*/stream.mpd")):
        run = os.path.basename(os.path.dirname(mpd))
        if run not in ("live", "camera"):
            vods.append(run)
    return jsonify({
        "live_file":   { "active": get_pid(PID_LIVE_FILE) is not None },
        "live_camera": { "active": get_pid(PID_LIVE_CAM)  is not None },
        "videos":      videos,
        "live_videos": live_videos,
        "vods":        vods
    })

# ── Subir archivo MP4 ────────────────────────────────────
@app.route("/api/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"ok": False, "msg": "No se envió archivo"}), 400
    f = request.files["file"]
    if not f.filename.endswith(".mp4"):
        return jsonify({"ok": False, "msg": "Solo se aceptan archivos MP4"}), 400
    dest_dir = f"{SRC}/real"
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, f.filename)
    f.save(dest)
    return jsonify({"ok": True, "msg": f"Archivo guardado: {f.filename}", "path": dest})

# ── Convertir VOD a DASH ─────────────────────────────────
@app.route("/api/vod/build", methods=["POST"])
def vod_build():
    data     = request.json or {}
    filename = data.get("filename")
    run_name = data.get("run_name")
    if not filename or not run_name:
        return jsonify({"ok": False, "msg": "Faltan filename y run_name"}), 400
    src = f"{SRC}/real/{filename}"
    if not os.path.isfile(src):
        return jsonify({"ok": False, "msg": f"No existe: {src}"}), 404
    log = open(f"{LOGS}/vod_{run_name}.log", "w")
    proc = subprocess.Popen(
        ["bash", f"{SCRIPTS}/sfp_dash_build_multi.sh", run_name, f"real/{filename}"],
        stdout=log, stderr=log, start_new_session=True
    )
    proc.wait()
    log.close()
    update_catalog()
    if proc.returncode == 0:
        return jsonify({"ok": True, "msg": f"VOD '{run_name}' generado correctamente"})
    return jsonify({"ok": False, "msg": "Error al generar VOD, revisa los logs"}), 500

# ── Eliminar VOD ─────────────────────────────────────────
@app.route("/api/vod/delete", methods=["POST"])
def vod_delete():
    data     = request.json or {}
    run_name = data.get("run_name")
    if not run_name:
        return jsonify({"ok": False, "msg": "Falta run_name"}), 400
    for d in [f"{DASH}/{run_name}", f"{PUB}/{run_name}"]:
        if os.path.exists(d):
            shutil.rmtree(d)
    update_catalog()
    return jsonify({"ok": True, "msg": f"VOD '{run_name}' eliminado"})

# ── Live archivo: iniciar ────────────────────────────────
@app.route("/api/live/file/start", methods=["POST"])
def live_file_start():
    if get_pid(PID_LIVE_FILE):
        return jsonify({"ok": False, "msg": "Live archivo ya está activo"})
    data  = request.json or {}
    video = data.get("video", "re4remake.mp4")
    src   = f"{SRC}/live/{video}"
    if not os.path.isfile(src):
        return jsonify({"ok": False, "msg": f"Video no encontrado: {video}"}), 404
    env = os.environ.copy()
    env["SFP_LIVE_VIDEO"] = video
    log = open(f"{LOGS}/live_file.log", "a")
    proc = subprocess.Popen(
        ["bash", f"{SCRIPTS}/sfp_live_stream.sh"],
        stdout=log, stderr=log, env=env, start_new_session=True
    )
    save_pid(PID_LIVE_FILE, proc.pid)
    return jsonify({"ok": True, "pid": proc.pid, "video": video})

# ── Live archivo: detener ────────────────────────────────
@app.route("/api/live/file/stop", methods=["POST"])
def live_file_stop():
    if not get_pid(PID_LIVE_FILE):
        return jsonify({"ok": False, "msg": "No hay live archivo activo"})
    kill_pid(PID_LIVE_FILE)
    return jsonify({"ok": True, "msg": "Live archivo detenido"})

# ── Live cámara: iniciar ─────────────────────────────────
@app.route("/api/live/camera/start", methods=["POST"])
def live_camera_start():
    if get_pid(PID_LIVE_CAM):
        return jsonify({"ok": False, "msg": "Live cámara ya está activo"})
    out_dash = f"{DASH}/camera"
    out_pub  = f"{PUB}/camera"
    os.makedirs(out_dash, exist_ok=True)
    os.makedirs(out_pub,  exist_ok=True)
    # Limpiar segmentos del run anterior
    for f in glob.glob(f"{out_dash}/*.m4s") + glob.glob(f"{out_dash}/*.mp4"):
        try:
            os.remove(f)
        except:
            pass
    log  = open(f"{LOGS}/live_camera.log", "a")
    proc = subprocess.Popen(
        ["bash", f"{SCRIPTS}/sfp_live_camera.sh"],
        stdout=log, stderr=log, start_new_session=True
    )
    save_pid(PID_LIVE_CAM, proc.pid)
    update_catalog()
    return jsonify({"ok": True, "pid": proc.pid})

# ── Live cámara: detener ─────────────────────────────────
@app.route("/api/live/camera/stop", methods=["POST"])
def live_camera_stop():
    if not get_pid(PID_LIVE_CAM):
        return jsonify({"ok": False, "msg": "No hay live cámara activo"})
    kill_pid(PID_LIVE_CAM)
    update_catalog()
    return jsonify({"ok": True, "msg": "Live cámara detenido"})

# ── Catálogo ─────────────────────────────────────────────
@app.route("/api/catalog")
def catalog():
    update_catalog()
    try:
        with open(f"{PUB}/catalog.json") as f:
            return jsonify(json.load(f))
    except:
        return jsonify({"items": []})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
