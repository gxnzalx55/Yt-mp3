# YouTube Downloader (MP3 / MP4)

Aplicación web con Flask y yt-dlp que descarga vídeos de YouTube como MP3 (audio) o MP4 (vídeo), sin límite de duración.

## Instalación

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abre http://localhost:5000, pega la URL del video, elige **MP3** o **MP4** y pulsa **Descargar**.

FFmpeg se detecta automáticamente (el del sistema o el incluido en `imageio-ffmpeg`).

## Cómo funciona

La descarga se procesa en segundo plano y la página muestra el progreso, así que los vídeos largos no chocan con los timeouts HTTP. Al terminar, el navegador descarga el archivo y el temporal se borra del servidor.

- MP4: prioriza H.264 + AAC (máxima compatibilidad, normalmente hasta 1080p).
- Los directos en curso no se pueden descargar.
- Variables de entorno opcionales: `MAX_CONCURRENT_DOWNLOADS` (por defecto 2) y `JOB_TTL` en segundos (por defecto 7200), que es el tiempo tras el que se borran las descargas no recogidas.
- En producción debe ejecutarse con **un solo worker** de gunicorn (con varios hilos), porque el estado de las descargas está en memoria: ver `render.yaml`.
