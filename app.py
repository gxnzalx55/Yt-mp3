import os
import shutil
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import yt_dlp
from flask import Flask, abort, render_template, request, send_file
from werkzeug.utils import secure_filename

app = Flask(__name__)

YOUTUBE_HOSTS = {
    "youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com",
    "youtu.be", "www.youtu.be",
}

FORMATS = {
    "mp3": {
        "format": "bestaudio/best",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    },
    "mp4": {
        # H.264 + AAC para máxima compatibilidad; si no existe, lo mejor disponible
        "format": (
            "bestvideo[vcodec^=avc1]+bestaudio[ext=m4a]"
            "/bestvideo[ext=mp4]+bestaudio[ext=m4a]"
            "/bestvideo+bestaudio/best"
        ),
        "merge_output_format": "mp4",
        "postprocessors": [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}],
    },
}

# Descargas simultáneas máximas; el resto espera en cola
MAX_CONCURRENT = int(os.environ.get("MAX_CONCURRENT_DOWNLOADS", 2))
# Los trabajos no descargados se borran pasado este tiempo (segundos)
JOB_TTL = int(os.environ.get("JOB_TTL", 2 * 60 * 60))

executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT)
jobs = {}
jobs_lock = threading.Lock()


def get_ffmpeg():
    """Usa el ffmpeg del sistema; si no existe, el binario de imageio-ffmpeg."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def is_youtube_url(url):
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and (parsed.hostname or "").lower() in YOUTUBE_HOSTS


def update_job(job_id, **fields):
    with jobs_lock:
        if job_id in jobs:
            jobs[job_id].update(fields)


def remove_job(job_id):
    with jobs_lock:
        job = jobs.pop(job_id, None)
    if job:
        shutil.rmtree(job["workdir"], ignore_errors=True)


def purge_old_jobs():
    now = time.time()
    with jobs_lock:
        expired = [
            jid for jid, j in jobs.items()
            if j["status"] in ("done", "error") and now - j["updated"] > JOB_TTL
        ]
    for jid in expired:
        remove_job(jid)


def run_job(job_id, url, fmt):
    with jobs_lock:
        workdir = jobs[job_id]["workdir"]

    def progress_hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            pct = round(d["downloaded_bytes"] * 100 / total, 1) if total else None
            update_job(job_id, status="downloading", progress=pct, updated=time.time())
        elif d["status"] == "finished":
            update_job(job_id, status="processing", progress=None, updated=time.time())

    def pp_hook(d):
        if d["status"] == "started":
            update_job(job_id, status="processing", progress=None, updated=time.time())

    ydl_opts = {
        **FORMATS[fmt],
        "outtmpl": os.path.join(workdir, "media.%(ext)s"),
        "ffmpeg_location": get_ffmpeg(),
        "noplaylist": True,
        "quiet": True,
        "noprogress": True,
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [pp_hook],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info.get("is_live"):
                raise ValueError("live")
            update_job(job_id, title=info.get("title"), status="downloading", updated=time.time())
            ydl.process_ie_result(info, download=True)

        path = os.path.join(workdir, f"media.{fmt}")
        if not os.path.exists(path):
            raise FileNotFoundError(path)

        name = secure_filename(info.get("title") or "") or "video"
        update_job(job_id, status="done", progress=100, path=path,
                   filename=f"{name}.{fmt}", updated=time.time())

    except ValueError:
        update_job(job_id, status="error", updated=time.time(),
                   error="No se pueden descargar directos en curso.")
    except Exception:
        app.logger.exception("Error al descargar %s", url)
        update_job(job_id, status="error", updated=time.time(),
                   error="No se pudo descargar. Revisa la URL e inténtalo de nuevo.")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/start", methods=["POST"])
def start():
    purge_old_jobs()

    url = (request.form.get("url") or "").strip()
    fmt = request.form.get("format", "mp3")

    if not is_youtube_url(url):
        return {"error": "Introduce una URL válida de YouTube."}, 400
    if fmt not in FORMATS:
        return {"error": "Formato no válido."}, 400

    job_id = uuid.uuid4().hex
    with jobs_lock:
        jobs[job_id] = {
            "status": "queued",
            "progress": None,
            "title": None,
            "error": None,
            "workdir": tempfile.mkdtemp(prefix="ytdl_"),
            "updated": time.time(),
        }
    executor.submit(run_job, job_id, url, fmt)
    return {"id": job_id}, 202


@app.route("/status/<job_id>")
def status(job_id):
    with jobs_lock:
        job = jobs.get(job_id)
        if not job:
            return {"error": "Descarga no encontrada o caducada."}, 404
        return {k: job[k] for k in ("status", "progress", "title", "error")}


@app.route("/download/<job_id>")
def download(job_id):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job or job["status"] != "done":
        abort(404)

    response = send_file(job["path"], as_attachment=True, download_name=job["filename"])
    # Sin passthrough, Werkzeug llama a close() al terminar el envío y se ejecuta la limpieza
    response.direct_passthrough = False
    response.call_on_close(lambda: remove_job(job_id))
    return response


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, threaded=True)
